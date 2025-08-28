import requests
import pandas as pd
import json
import time
import logging
from datetime import datetime, timezone
from typing import List, Dict, Optional, Tuple
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
from io import BytesIO
import argparse
from tqdm import tqdm
import csv
from threading import Lock

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('hubspot_loader.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RateLimiter:
    """Rate limiter to respect HubSpot's 15 requests per second limit"""
    
    def __init__(self, max_requests_per_second: int = 15):
        self.max_requests_per_second = max_requests_per_second
        self.min_interval = 1.0 / max_requests_per_second
        self.last_request_time = 0
        self.lock = Lock()
    
    def wait_if_needed(self):
        """Wait if necessary to respect rate limits"""
        with self.lock:
            current_time = time.time()
            time_since_last = current_time - self.last_request_time
            
            if time_since_last < self.min_interval:
                sleep_time = self.min_interval - time_since_last
                if sleep_time > 0.1:  # Only log if waiting more than 100ms
                    logger.debug(f"Rate limiting: waiting {sleep_time:.3f}s")
                time.sleep(sleep_time)
            
            self.last_request_time = time.time()

class HubSpotBacklogLoader:
    """Optimized HubSpot data loader for initial backlog processing"""
    
    def __init__(self, access_token: str, property_name: str = "user_status"):
        """
        Initialize the HubSpot loader
        
        Args:
            access_token: HubSpot private app access token
            property_name: Property to extract history for
        """
        self.access_token = access_token
        self.property_name = property_name
        self.base_url = "https://api.hubapi.com"
        
        # Optimized session with connection pooling and compression
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
            'Accept-Encoding': 'gzip, deflate',
            'User-Agent': 'HubSpot-Backlog-Loader/1.0'
        })
        
        # Configuration
        self.config = {
            'batch_size': 100,              # Contacts per API call
            'max_workers': 2,               # Parallel processing threads (reduced for rate limiting)
            'rate_limit_delay': 0.0,        # Will be handled by RateLimiter
            'chunk_size': 1000,             # Contacts to process in memory at once
            'retry_attempts': 3,            # Retry failed requests
            'history_start_date': '2025-07-01T00:00:00.000Z',
            'exclude_lifecycle_stages': ['lead'],
            'exclude_email_domains': ['@tealhealth.co']
        }
        
        # Initialize rate limiter
        self.rate_limiter = RateLimiter(max_requests_per_second=15)
        
        # Statistics
        self.stats = {
            'contacts_fetched': 0,
            'contacts_filtered': 0,
            'contacts_processed': 0,
            'api_calls_made': 0,
            'history_records': 0,
            'errors': 0,
            'start_time': None,
            'end_time': None
        }
    
    def verify_property_exists(self) -> bool:
        """Verify the property exists in HubSpot"""
        url = f"{self.base_url}/crm/v3/properties/contacts/{self.property_name}"
        
        try:
            response = self.session.get(url)
            if response.status_code == 200:
                logger.info(f"✅ Property '{self.property_name}' found in HubSpot")
                return True
            else:
                logger.error(f"❌ Property '{self.property_name}' not found: {response.status_code}")
                return False
        except requests.RequestException as e:
            logger.error(f"Error verifying property: {e}")
            return False
    
    def get_all_contacts_paginated(self) -> List[Dict]:
        """Get all contacts with pagination and filtering"""
        all_contacts = []
        after = None
        page = 1
        
        logger.info("📋 Fetching all contacts from HubSpot...")
        
        # Properties to fetch (minimal set for efficiency)
        properties = [
            'hs_object_id', 'email', 'createdate', 'lastmodifieddate',
            'lifecyclestage', self.property_name
        ]
        
        while True:
            try:
                url = f"{self.base_url}/crm/v3/objects/contacts"
                params = {
                    'limit': self.config['batch_size'],
                    'properties': ','.join(properties)
                }
                
                if after:
                    params['after'] = after
                
                response = self.session.get(url, params=params)
                self.stats['api_calls_made'] += 1
                
                if response.status_code != 200:
                    logger.error(f"Error fetching contacts page {page}: {response.status_code}")
                    break
                
                data = response.json()
                contacts = data.get('results', [])
                
                # Apply filtering immediately to save memory
                filtered_contacts = self._filter_contacts(contacts)
                all_contacts.extend(filtered_contacts)
                
                logger.info(f"Page {page}: Fetched {len(contacts)} contacts, "
                          f"{len(filtered_contacts)} after filtering (Total: {len(all_contacts)})")
                
                # Check for next page
                paging = data.get('paging', {})
                after = paging.get('next', {}).get('after')
                
                if not after:
                    break
                
                page += 1
                
                # Rate limiting
                self.rate_limiter.wait_if_needed()
                    
            except requests.RequestException as e:
                logger.error(f"Error fetching contacts page {page}: {e}")
                break
        
        self.stats['contacts_fetched'] = len(all_contacts)
        logger.info(f"✅ Total contacts after filtering: {len(all_contacts)}")
        return all_contacts
    
    def _filter_contacts(self, contacts: List[Dict]) -> List[Dict]:
        """Filter contacts based on lifecycle stage and email domain"""
        filtered = []
        
        for contact in contacts:
            properties = contact.get('properties', {})
            
            # Check if contact has the property we're interested in
            if not properties.get(self.property_name):
                continue
                
            # Filter by lifecycle stage
            lifecycle = (properties.get('lifecyclestage', '')).lower()
            if lifecycle in self.config['exclude_lifecycle_stages']:
                continue
            
            # Filter by email domain
            email = properties.get('email', '').lower()
            if any(email.endswith(domain.lower()) for domain in self.config['exclude_email_domains']):
                continue
            
            filtered.append(contact)
        
        return filtered
    
    def _parse_timestamp_to_ms(self, timestamp) -> int:
        """Parse timestamp to milliseconds, handling various formats"""
        if not timestamp:
            return 0
            
        try:
            if isinstance(timestamp, (int, float)):
                return int(timestamp)
            elif isinstance(timestamp, str):
                if timestamp.endswith('Z'):
                    timestamp = timestamp.replace('Z', '+00:00')
                return int(datetime.fromisoformat(timestamp).timestamp() * 1000)
            else:
                return 0
        except (ValueError, TypeError) as e:
            logger.warning(f"Could not parse timestamp: {timestamp} - {e}")
            return 0
    
    def get_property_history_batch(self, contact_ids: List[str]) -> Dict[str, List[Dict]]:
        """Get property history for a batch of contacts using parallel requests"""
        history_results = {}
        
        def fetch_single_history(contact_id: str) -> Tuple[str, List[Dict]]:
            """Fetch history for a single contact"""
            max_retries = 3
            retry_delay = 1.0
            
            for attempt in range(max_retries):
                try:
                    # Rate limiting
                    self.rate_limiter.wait_if_needed()
                    
                    url = f"{self.base_url}/crm/v3/objects/contacts/{contact_id}"
                    params = {
                        'properties': self.property_name,
                        'propertiesWithHistory': self.property_name
                    }
                    
                    response = self.session.get(url, params=params)
                    self.stats['api_calls_made'] += 1
                    
                    if response.status_code == 429:  # Rate limited
                        if attempt < max_retries - 1:
                            wait_time = retry_delay * (2 ** attempt)  # Exponential backoff
                            logger.debug(f"Rate limited for contact {contact_id}, waiting {wait_time}s")
                            time.sleep(wait_time)
                            continue
                        else:
                            logger.warning(f"Rate limited for contact {contact_id} after {max_retries} attempts")
                            return contact_id, []
                    
                    if response.status_code != 200:
                        logger.warning(f"Failed to get history for contact {contact_id}: {response.status_code}")
                        return contact_id, []
                    
                    data = response.json()
                    property_history = data.get('propertiesWithHistory', {}).get(self.property_name, [])
                    
                    # Apply date filtering
                    filtered_history = self._filter_history_by_date(property_history)
                    
                    # Format history
                    formatted_history = []
                    for entry in filtered_history:
                        formatted_history.append({
                            'contact_id': contact_id,
                            'property_name': self.property_name,
                            'value': entry.get('value', ''),
                            'timestamp': entry.get('timestamp'),
                            'source_type': entry.get('sourceType', ''),
                            'source_id': entry.get('sourceId', ''),
                            'source_label': entry.get('sourceLabel', ''),
                            'updated_by_user_id': entry.get('updatedByUserId', '')
                        })
                    
                    return contact_id, formatted_history
                    
                except Exception as e:
                    if attempt < max_retries - 1:
                        logger.debug(f"Error fetching history for contact {contact_id} (attempt {attempt + 1}): {e}")
                        time.sleep(retry_delay)
                        continue
                    else:
                        logger.error(f"Error fetching history for contact {contact_id}: {e}")
                        self.stats['errors'] += 1
                        return contact_id, []
            
            return contact_id, []
        
        # Use ThreadPoolExecutor for parallel API calls
        with ThreadPoolExecutor(max_workers=self.config['max_workers']) as executor:
            # Submit all requests
            future_to_contact = {
                executor.submit(fetch_single_history, contact_id): contact_id 
                for contact_id in contact_ids
            }
            
            # Collect results with progress bar
            for future in tqdm(as_completed(future_to_contact), 
                             total=len(contact_ids), 
                             desc="Fetching property history"):
                contact_id, history = future.result()
                history_results[contact_id] = history
                
                # Rate limiting is handled by RateLimiter in fetch_single_history
                
                # Log progress every 100 contacts
                if len(history_results) % 100 == 0:
                    logger.info(f"📊 Progress: {len(history_results)}/{len(contact_ids)} contacts processed")
        
        return history_results
    
    def _filter_history_by_date(self, history_entries: List[Dict]) -> List[Dict]:
        """Filter history entries by date"""
        if not history_entries:
            return []
        
        start_date_ms = int(datetime.fromisoformat(
            self.config['history_start_date'].replace('Z', '+00:00')
        ).timestamp() * 1000)
        
        filtered = []
        for entry in history_entries:
            timestamp = entry.get('timestamp')
            if not timestamp:
                continue
                
            try:
                # Handle different timestamp formats
                if isinstance(timestamp, str):
                    if timestamp.endswith('Z'):
                        timestamp = timestamp.replace('Z', '+00:00')
                    timestamp_ms = int(datetime.fromisoformat(timestamp).timestamp() * 1000)
                elif isinstance(timestamp, (int, float)):
                    timestamp_ms = int(timestamp)
                else:
                    continue
                    
                if timestamp_ms >= start_date_ms:
                    filtered.append(entry)
            except (ValueError, TypeError) as e:
                logger.warning(f"Invalid timestamp format: {timestamp} - {e}")
                continue
        
        return filtered
    
    def process_contacts_in_chunks(self, contacts: List[Dict]) -> List[Dict]:
        """Process contacts in chunks to manage memory usage"""
        all_history = []
        chunk_size = self.config['chunk_size']
        
        logger.info(f"📊 Processing {len(contacts)} contacts in chunks of {chunk_size}")
        
        for i in range(0, len(contacts), chunk_size):
            chunk = contacts[i:i + chunk_size]
            chunk_end = min(i + chunk_size, len(contacts))
            
            logger.info(f"Processing chunk {i//chunk_size + 1}: contacts {i+1} to {chunk_end}")
            
            # Extract contact IDs for batch processing
            contact_ids = [contact['id'] for contact in chunk]
            
            # Get property history for this chunk
            history_results = self.get_property_history_batch(contact_ids)
            
            # Process results
            for contact in chunk:
                contact_id = contact['id']
                contact_history = history_results.get(contact_id, [])
                
                if contact_history:
                    all_history.extend(contact_history)
                else:
                    # Create record from current value if no history and recent enough
                    current_record = self._create_current_value_record(contact)
                    if current_record:
                        all_history.append(current_record)
                
                self.stats['contacts_processed'] += 1
            
            # Update statistics
            chunk_records = sum(len(history_results[cid]) for cid in contact_ids)
            self.stats['history_records'] += chunk_records
            
            logger.info(f"Chunk completed: {chunk_records} history records extracted")
            
            # Brief pause between chunks
            time.sleep(1)
        
        logger.info(f"✅ Processing complete: {len(all_history)} total history records")
        return all_history
    
    def _create_current_value_record(self, contact: Dict) -> Optional[Dict]:
        """Create a record from current value if no history available"""
        properties = contact.get('properties', {})
        current_value = properties.get(self.property_name)
        
        if not current_value:
            return None
        
        # Check if recent enough
        timestamp = properties.get('lastmodifieddate') or properties.get('createdate')
        if not timestamp:
            return None
        
        timestamp_ms = int(datetime.fromisoformat(timestamp.replace('Z', '+00:00')).timestamp() * 1000)
        start_date_ms = int(datetime.fromisoformat(
            self.config['history_start_date'].replace('Z', '+00:00')
        ).timestamp() * 1000)
        
        if timestamp_ms < start_date_ms:
            return None
        
        return {
            'contact_id': contact['id'],
            'property_name': self.property_name,
            'value': current_value,
            'timestamp': timestamp,
            'source_type': 'CURRENT_VALUE',
            'source_id': '',
            'source_label': 'Current value (no history available)',
            'updated_by_user_id': ''
        }
    
    def format_data_for_output(self, history_data: List[Dict]) -> pd.DataFrame:
        """Format history data into a pandas DataFrame"""
        if not history_data:
            return pd.DataFrame()
        
        logger.info(f"📊 Formatting {len(history_data)} records for output")
        
        # Convert to DataFrame
        df = pd.DataFrame(history_data)
        
        # Add time-based columns
        df['timestamp_ms'] = df['timestamp'].apply(
            lambda x: self._parse_timestamp_to_ms(x)
        )
        
        df['datetime'] = pd.to_datetime(df['timestamp_ms'], unit='ms', utc=True)
        df['date'] = df['datetime'].dt.date
        df['year'] = df['datetime'].dt.year
        df['month'] = df['datetime'].dt.month
        df['day_of_week'] = df['datetime'].dt.day_name()
        
        # Add sequence numbers per contact
        df = df.sort_values(['contact_id', 'timestamp_ms'])
        df['sequence_number'] = df.groupby('contact_id').cumcount() + 1
        
        # Add sync metadata
        df['sync_date'] = datetime.now(timezone.utc).isoformat()
        df['sync_type'] = 'initial_backlog'
        
        # Reorder columns for clarity
        column_order = [
            'contact_id', 'property_name', 'value', 'datetime', 'date',
            'year', 'month', 'day_of_week', 'sequence_number',
            'source_type', 'source_id', 'source_label', 'updated_by_user_id',
            'timestamp_ms', 'sync_date', 'sync_type'
        ]
        
        df = df[column_order]
        
        logger.info(f"✅ Data formatted: {len(df)} records ready for export")
        return df
    
    def export_to_csv(self, df: pd.DataFrame, filename: Optional[str] = None) -> str:
        """Export DataFrame to CSV"""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"hubspot_{self.property_name}_backlog_{timestamp}.csv"
        
        df.to_csv(filename, index=False)
        logger.info(f"💾 Data exported to: {filename}")
        
        return filename
    
    def export_to_google_sheets(self, df: pd.DataFrame, spreadsheet_id: str, 
                               service_account_file: str, mode: str = 'overwrite') -> bool:
        """Export DataFrame to Google Sheets
        
        Args:
            df: DataFrame to export
            spreadsheet_id: Google Sheets ID
            service_account_file: Service account JSON file path
            mode: 'overwrite' (default) or 'append' - only adds new/changed records
        """
        try:
            from googleapiclient.discovery import build
            from google.oauth2 import service_account
            
            logger.info(f"🔐 Authenticating with Google Sheets...")
            
            # Authenticate
            credentials = service_account.Credentials.from_service_account_file(
                service_account_file,
                scopes=['https://www.googleapis.com/auth/spreadsheets']
            )
            
            logger.info(f"📊 Building Google Sheets service...")
            service = build('sheets', 'v4', credentials=credentials)
            
            # Test connection first
            logger.info(f"🧪 Testing connection to spreadsheet: {spreadsheet_id}")
            try:
                test_result = service.spreadsheets().get(
                    spreadsheetId=spreadsheet_id
                ).execute()
                logger.info(f"✅ Successfully connected to spreadsheet: {test_result.get('properties', {}).get('title', 'Unknown')}")
            except Exception as e:
                logger.error(f"❌ Cannot access spreadsheet {spreadsheet_id}: {e}")
                return False
            
            if mode == 'append':
                logger.info(f"📝 Using append mode for Google Sheets export")
                return self._append_to_sheets(service, df, spreadsheet_id)
            else:
                logger.info(f"🔄 Using overwrite mode for Google Sheets export")
                return self._overwrite_sheets(service, df, spreadsheet_id)
                
        except ImportError as e:
            logger.error(f"❌ Missing Google API dependencies: {e}")
            logger.error("Install with: pip install google-api-python-client google-auth")
            return False
        except FileNotFoundError as e:
            logger.error(f"❌ Service account file not found: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Error exporting to Google Sheets: {e}")
            logger.error(f"Error type: {type(e).__name__}")
            return False
    
    def _overwrite_sheets(self, service, df: pd.DataFrame, spreadsheet_id: str) -> bool:
        """Overwrite entire sheet with new data"""
        try:
            # Prepare data for Google Sheets (convert to strings)
            df_clean = self._prepare_data_for_sheets(df)
            
            # Prepare data
            values = [df_clean.columns.tolist()] + df_clean.values.tolist()
            
            # Clear existing data and write new
            service.spreadsheets().values().clear(
                spreadsheetId=spreadsheet_id,
                range='A:Z'
            ).execute()
            
            # Write new data
            service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range='A1',
                valueInputOption='RAW',
                body={'values': values}
            ).execute()
            
            logger.info(f"✅ Data overwritten in Google Sheets: {spreadsheet_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error overwriting sheets: {e}")
            return False
    
    def _append_to_sheets(self, service, df: pd.DataFrame, spreadsheet_id: str) -> bool:
        """Append only new/changed records to sheet"""
        try:
            # Get existing data to check for duplicates
            existing_data = service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range='A:Z'
            ).execute()
            
            existing_values = existing_data.get('values', [])
            
            if not existing_values:
                # Sheet is empty, just write all data
                logger.info("📝 Sheet is empty, writing all data")
                return self._overwrite_sheets(service, df, spreadsheet_id)
            
            # Parse existing data
            existing_df = pd.DataFrame(existing_values[1:], columns=existing_values[0])
            
            # Convert sync_date to datetime for comparison
            if 'sync_date' in existing_df.columns:
                existing_df['sync_date'] = pd.to_datetime(existing_df['sync_date'], errors='coerce')
            
            # Find the latest sync timestamp
            latest_sync = existing_df['sync_date'].max() if 'sync_date' in existing_df.columns else None
            
            if latest_sync:
                logger.info(f"📅 Last sync was at: {latest_sync}")
                
                # Filter for records newer than last sync
                df['sync_date_dt'] = pd.to_datetime(df['sync_date'])
                new_records = df[df['sync_date_dt'] > latest_sync].copy()
                
                if new_records.empty:
                    logger.info("✅ No new records to append")
                    return True
                
                logger.info(f"📝 Appending {len(new_records)} new records")
                
                # Remove the temporary column
                new_records = new_records.drop('sync_date_dt', axis=1)
                
                # Convert all data to strings to avoid JSON serialization issues
                new_records = self._prepare_data_for_sheets(new_records)
                
                # Prepare new data (without headers)
                new_values = new_records.values.tolist()
                
                # Append to the end
                next_row = len(existing_values) + 1
                service.spreadsheets().values().update(
                    spreadsheetId=spreadsheet_id,
                    range=f'A{next_row}',
                    valueInputOption='RAW',
                    body={'values': new_values}
                ).execute()
                
                logger.info(f"✅ {len(new_records)} new records appended to Google Sheets")
                return True
            else:
                # No sync_date column, fall back to overwrite
                logger.warning("⚠️ No sync_date found in existing data, overwriting instead")
                return self._overwrite_sheets(service, df, spreadsheet_id)
                
        except Exception as e:
            logger.error(f"❌ Error appending to sheets: {e}")
            return False
    
    def _prepare_data_for_sheets(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare DataFrame for Google Sheets by converting all data to strings"""
        try:
            # Create a copy to avoid modifying original
            df_clean = df.copy()
            
            # Convert all columns to strings
            for col in df_clean.columns:
                if df_clean[col].dtype == 'datetime64[ns]':
                    # Convert datetime columns to ISO format strings
                    df_clean[col] = df_clean[col].dt.strftime('%Y-%m-%d %H:%M:%S%z')
                elif df_clean[col].dtype == 'object':
                    # Convert object columns (including Timestamp) to strings
                    df_clean[col] = df_clean[col].astype(str)
                else:
                    # Convert numeric columns to strings
                    df_clean[col] = df_clean[col].astype(str)
            
            logger.debug(f"✅ Data prepared for Google Sheets: {len(df_clean)} rows")
            return df_clean
            
        except Exception as e:
            logger.error(f"❌ Error preparing data for sheets: {e}")
            # Fallback: convert everything to string
            return df.astype(str)
    
    def get_last_sync_date_from_sheets(self, spreadsheet_id: str, service_account_file: str) -> Optional[str]:
        """Get the last sync date from Google Sheets to enable incremental sync"""
        try:
            from googleapiclient.discovery import build
            from google.oauth2 import service_account
            
            # Authenticate
            credentials = service_account.Credentials.from_service_account_file(
                service_account_file,
                scopes=['https://www.googleapis.com/auth/spreadsheets']
            )
            
            service = build('sheets', 'v4', credentials=credentials)
            
            # Get existing data
            existing_data = service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range='A:Z'
            ).execute()
            
            existing_values = existing_data.get('values', [])
            
            if len(existing_values) < 2:  # Need at least headers + 1 row
                logger.info("📝 No existing data found, will do full sync")
                return None
            
            # Parse existing data
            existing_df = pd.DataFrame(existing_values[1:], columns=existing_values[0])
            
            # Find the latest sync timestamp
            if 'sync_date' in existing_df.columns:
                latest_sync = existing_df['sync_date'].max()
                if latest_sync and latest_sync != 'nan':
                    logger.info(f"📅 Found last sync date: {latest_sync}")
                    return latest_sync
            
            logger.info("📝 No valid sync date found, will do full sync")
            return None
            
        except Exception as e:
            logger.warning(f"⚠️ Could not get last sync date: {e}")
            return None
    
    def update_start_date_from_sheets(self, spreadsheet_id: str, service_account_file: str):
        """Update the start date based on last sync in Google Sheets"""
        last_sync = self.get_last_sync_date_from_sheets(spreadsheet_id, service_account_file)
        
        if last_sync:
            try:
                # Parse the last sync date and add 1 second to avoid duplicates
                last_sync_dt = pd.to_datetime(last_sync)
                new_start = (last_sync_dt + pd.Timedelta(seconds=1)).isoformat()
                
                old_start = self.config['history_start_date']
                self.config['history_start_date'] = new_start
                
                logger.info(f"🔄 Updated start date from {old_start} to {new_start}")
                
            except Exception as e:
                logger.warning(f"⚠️ Could not update start date: {e}")
    
    def print_statistics(self):
        """Print processing statistics"""
        if self.stats['start_time'] and self.stats['end_time']:
            duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
            logger.info(f"⏱️  Total processing time: {duration:.1f} seconds")
        
        logger.info("📊 Processing Statistics:")
        logger.info(f"   Contacts fetched: {self.stats['contacts_fetched']:,}")
        logger.info(f"   Contacts processed: {self.stats['contacts_processed']:,}")
        logger.info(f"   History records: {self.stats['history_records']:,}")
        logger.info(f"   API calls made: {self.stats['api_calls_made']:,}")
        logger.info(f"   Errors encountered: {self.stats['errors']:,}")
        
        if self.stats['api_calls_made'] > 0 and self.stats['start_time']:
            duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
            rate = self.stats['api_calls_made'] / duration if duration > 0 else 0
            logger.info(f"   API call rate: {rate:.1f} calls/second")
    
    def estimate_processing_time(self, num_contacts: int) -> str:
        """Estimate processing time based on rate limits"""
        # Each contact requires 1 API call for history
        total_api_calls = num_contacts
        
        # Calculate time based on rate limit
        seconds_needed = total_api_calls / self.rate_limiter.max_requests_per_second
        
        if seconds_needed < 60:
            return f"{seconds_needed:.1f} seconds"
        elif seconds_needed < 3600:
            minutes = seconds_needed / 60
            return f"{minutes:.1f} minutes"
        else:
            hours = seconds_needed / 3600
            return f"{hours:.1f} hours"
    
    def run_backlog_extraction(self, spreadsheet_id: str = None, service_account_file: str = None, 
                              incremental: bool = False) -> pd.DataFrame:
        """Run the complete backlog extraction process
        
        Args:
            spreadsheet_id: Google Sheets ID for incremental sync
            service_account_file: Service account JSON file path
            incremental: If True, only sync data since last sync
        """
        self.stats['start_time'] = datetime.now()
        logger.info("🚀 Starting HubSpot backlog data extraction")
        
        try:
            # Verify property exists
            if not self.verify_property_exists():
                raise Exception(f"Property '{self.property_name}' not found in HubSpot")
            
            # Update start date if doing incremental sync
            if incremental and spreadsheet_id and service_account_file:
                self.update_start_date_from_sheets(spreadsheet_id, service_account_file)
            
            # Get all contacts
            contacts = self.get_all_contacts_paginated()
            
            if not contacts:
                logger.warning("No contacts found matching criteria")
                return pd.DataFrame()
            
            # Show estimated processing time
            estimated_time = self.estimate_processing_time(len(contacts))
            logger.info(f"⏰ Estimated processing time: {estimated_time}")
            
            # Process contacts and extract history
            history_data = self.process_contacts_in_chunks(contacts)
            
            if not history_data:
                logger.warning("No property history found")
                return pd.DataFrame()
            
            # Format data
            df = self.format_data_for_output(history_data)
            
            self.stats['end_time'] = datetime.now()
            self.print_statistics()
            
            logger.info("🎉 Backlog extraction completed successfully!")
            return df
            
        except Exception as e:
            logger.error(f"❌ Backlog extraction failed: {e}")
            self.stats['end_time'] = datetime.now()
            raise


def main():
    """Main function with command line interface"""
    parser = argparse.ArgumentParser(description='HubSpot Backlog Data Loader')
    parser.add_argument('--token', required=True, help='HubSpot access token')
    parser.add_argument('--property', default='user_status', help='Property name to extract')
    parser.add_argument('--output', help='Output CSV filename')
    parser.add_argument('--spreadsheet-id', help='Google Sheets ID for export')
    parser.add_argument('--service-account', help='Google service account JSON file')
    parser.add_argument('--batch-size', type=int, default=100, help='API batch size')
    parser.add_argument('--max-workers', type=int, default=2, help='Max parallel workers')
    parser.add_argument('--start-date', default='2025-07-01T00:00:00.000Z', help='History start date')
    parser.add_argument('--rate-limit', type=int, default=15, help='Max requests per second (default: 15)')
    parser.add_argument('--mode', choices=['overwrite', 'append'], default='overwrite', 
                       help='Google Sheets export mode: overwrite (default) or append')
    parser.add_argument('--incremental', action='store_true', 
                       help='Enable incremental sync (only get data since last sync)')
    
    args = parser.parse_args()
    
    # Initialize loader
    loader = HubSpotBacklogLoader(args.token, args.property)
    
    # Update configuration from command line args
    loader.config.update({
        'batch_size': args.batch_size,
        'max_workers': args.max_workers,
        'history_start_date': args.start_date
    })
    
    # Update rate limiter with command line argument
    loader.rate_limiter = RateLimiter(max_requests_per_second=args.rate_limit)
    
    try:
        # Run extraction
        df = loader.run_backlog_extraction(
            spreadsheet_id=args.spreadsheet_id,
            service_account_file=args.service_account,
            incremental=args.incremental
        )
        
        if df.empty:
            logger.warning("No data extracted")
            return
        
        # Export to CSV
        csv_filename = loader.export_to_csv(df, args.output)
        
        # Export to Google Sheets if requested
        if args.spreadsheet_id and args.service_account:
            success = loader.export_to_google_sheets(
                df, 
                args.spreadsheet_id, 
                args.service_account,
                mode=args.mode
            )
            if success:
                logger.info(f"✅ Google Sheets export successful using {args.mode} mode")
            else:
                logger.error("❌ Google Sheets export failed")
        
        logger.info(f"✅ All done! Data saved to: {csv_filename}")
        
    except Exception as e:
        logger.error(f"❌ Script failed: {e}")
        exit(1)


if __name__ == "__main__":
    main()