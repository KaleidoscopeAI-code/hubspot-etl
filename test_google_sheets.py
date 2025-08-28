#!/usr/bin/env python3
"""
Test Google Sheets connection and permissions
"""

import os
import sys
import pandas as pd
from googleapiclient.discovery import build
from google.oauth2 import service_account

def test_google_sheets_connection(service_account_file: str, spreadsheet_id: str):
    """Test connection to Google Sheets"""
    
    try:
        # Authenticate
        print(f"🔐 Authenticating with service account: {service_account_file}")
        credentials = service_account.Credentials.from_service_account_file(
            service_account_file,
            scopes=['https://www.googleapis.com/auth/spreadsheets']
        )
        
        # Build service
        service = build('sheets', 'v4', credentials=credentials)
        
        # Test reading the sheet
        print(f"📊 Testing access to spreadsheet: {spreadsheet_id}")
        result = service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range='A1:Z1'  # Just get first row (headers)
        ).execute()
        
        values = result.get('values', [])
        
        if values:
            print("✅ Successfully connected to Google Sheets!")
            print(f"📋 Found {len(values[0])} columns in first row")
            print(f"📝 Headers: {', '.join(values[0][:5])}...")
        else:
            print("⚠️ Sheet appears to be empty")
        
        # Test writing (small test)
        print("\n✍️ Testing write permissions...")
        test_range = 'A1'
        test_data = [['HubSpot ETL Test - ' + str(pd.Timestamp.now())]]
        
        result = service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=test_range,
            valueInputOption='RAW',
            body={'values': test_data}
        ).execute()
        
        print(f"✅ Successfully wrote test data to {test_range}")
        print(f"📊 Updated {result.get('updatedCells')} cells")
        
        # Clean up test data
        print("\n🧹 Cleaning up test data...")
        service.spreadsheets().values().clear(
            spreadsheetId=spreadsheet_id,
            range=test_range
        ).execute()
        print("✅ Test data cleaned up")
        
        return True
        
    except FileNotFoundError:
        print(f"❌ Service account file not found: {service_account_file}")
        return False
    except Exception as e:
        print(f"❌ Error connecting to Google Sheets: {e}")
        return False

def main():
    """Main function"""
    
    # Check command line arguments
    if len(sys.argv) != 3:
        print("Usage: python test_google_sheets.py <service_account.json> <spreadsheet_id>")
        print("\nExample:")
        print("python test_google_sheets.py service_account.json 1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms")
        return
    
    service_account_file = sys.argv[1]
    spreadsheet_id = sys.argv[2]
    
    print("🧪 Testing Google Sheets Connection")
    print("=" * 40)
    
    # Test connection
    success = test_google_sheets_connection(service_account_file, spreadsheet_id)
    
    if success:
        print("\n🎉 Google Sheets connection successful!")
        print("✅ Your service account has the right permissions")
        print("✅ Ready to use with HubSpot ETL")
    else:
        print("\n❌ Google Sheets connection failed")
        print("📋 Check:")
        print("   - Service account JSON file exists")
        print("   - Spreadsheet ID is correct")
        print("   - Service account has Editor access to the sheet")
        print("   - Google Sheets API is enabled")

if __name__ == "__main__":
    main() 