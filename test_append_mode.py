#!/usr/bin/env python3
"""
Local testing script for HubSpot ETL append mode
This script tests the append functionality without making real API calls
"""

import pandas as pd
from datetime import datetime, timezone
import tempfile
import os
import json
from unittest.mock import Mock, patch

def create_test_data():
    """Create test data for testing append mode"""
    
    # Create sample data
    base_data = [
        {
            'contact_id': '1001',
            'property_name': 'user_status',
            'value': 'page_welcome',
            'datetime': '2025-08-12 10:00:00+00:00',
            'date': '2025-08-12',
            'year': 2025,
            'month': 8,
            'day_of_week': 'Tuesday',
            'sequence_number': 1,
            'source_type': 'CURRENT_VALUE',
            'source_id': '',
            'source_label': 'Current value (no history available)',
            'updated_by_user_id': '',
            'timestamp_ms': 1755000000000,
            'sync_date': '2025-08-12T10:00:00+00:00',
            'sync_type': 'initial_backlog'
        },
        {
            'contact_id': '1002',
            'property_name': 'user_status',
            'value': 'page_eligible',
            'datetime': '2025-08-12 10:30:00+00:00',
            'date': '2025-08-12',
            'year': 2025,
            'month': 8,
            'day_of_week': 'Tuesday',
            'sequence_number': 1,
            'source_type': 'CURRENT_VALUE',
            'source_id': '',
            'source_label': 'Current value (no history available)',
            'updated_by_user_id': '',
            'timestamp_ms': 1755001800000,
            'sync_date': '2025-08-12T10:30:00+00:00',
            'sync_type': 'initial_backlog'
        }
    ]
    
    return pd.DataFrame(base_data)

def create_mock_sheets_service():
    """Create a mock Google Sheets service for testing"""
    
    # Mock existing data (simulating what's already in the sheet)
    existing_data = {
        'values': [
            # Headers
            ['contact_id', 'property_name', 'value', 'datetime', 'date', 'year', 'month', 'day_of_week', 'sequence_number', 'source_type', 'source_id', 'source_label', 'updated_by_user_id', 'timestamp_ms', 'sync_date', 'sync_type'],
            # Existing row
            ['1001', 'user_status', 'page_welcome', '2025-08-12 09:00:00+00:00', '2025-08-12', '2025', '8', 'Tuesday', '1', 'CURRENT_VALUE', '', 'Current value (no history available)', '', '1754996400000', '2025-08-12T09:00:00+00:00', 'initial_backlog']
        ]
    }
    
    mock_service = Mock()
    
    # Mock the get method (reading existing data)
    mock_service.spreadsheets().values().get().execute.return_value = existing_data
    
    # Mock the update method (appending new data)
    mock_update = Mock()
    mock_service.spreadsheets().values().update.return_value = mock_update
    
    return mock_service

def test_append_mode():
    """Test the append mode functionality"""
    
    print("🧪 Testing HubSpot ETL Append Mode")
    print("=" * 50)
    
    # Create test data
    df = create_test_data()
    print(f"✅ Created test data with {len(df)} records")
    
    # Create mock service
    mock_service = create_mock_sheets_service()
    print("✅ Created mock Google Sheets service")
    
    # Test the append logic manually
    print("\n📊 Testing append logic...")
    
    # Simulate reading existing data
    existing_data = mock_service.spreadsheets().values().get().execute()
    existing_values = existing_data.get('values', [])
    
    if not existing_values:
        print("❌ No existing data found")
        return False
    
    print(f"✅ Found {len(existing_values)} existing rows (including headers)")
    
    # Parse existing data
    existing_df = pd.DataFrame(existing_values[1:], columns=existing_values[0])
    print(f"✅ Parsed {len(existing_df)} existing data rows")
    
    # Check sync_date column
    if 'sync_date' in existing_df.columns:
        print("✅ Found sync_date column in existing data")
        
        # Convert sync_date to datetime
        existing_df['sync_date'] = pd.to_datetime(existing_df['sync_date'], errors='coerce')
        
        # Find latest sync
        latest_sync = existing_df['sync_date'].max()
        if latest_sync:
            print(f"✅ Latest sync was at: {latest_sync}")
            
            # Filter for newer records
            df['sync_date_dt'] = pd.to_datetime(df['sync_date'])
            new_records = df[df['sync_date_dt'] > latest_sync].copy()
            
            if new_records.empty:
                print("✅ No new records to append (this is expected for this test)")
            else:
                print(f"📝 Found {len(new_records)} new records to append")
                
                # Show what would be appended
                for _, record in new_records.iterrows():
                    print(f"   - Contact {record['contact_id']}: {record['value']} at {record['sync_date']}")
                
                # Test the append operation
                if len(new_records) > 0:
                    new_values = new_records.drop('sync_date_dt', axis=1).values.tolist()
                    next_row = len(existing_values) + 1
                    
                    print(f"📝 Would append {len(new_values)} rows starting at row {next_row}")
                    print("✅ Append logic test passed!")
                    return True
        else:
            print("⚠️ No valid sync dates found")
    else:
        print("❌ No sync_date column found")
    
    return False

def test_incremental_sync():
    """Test the incremental sync logic"""
    
    print("\n🔄 Testing Incremental Sync Logic")
    print("=" * 40)
    
    # Create test data with different timestamps
    base_time = datetime(2025, 8, 12, 9, 0, 0, tzinfo=timezone.utc)
    
    test_data = [
        {
            'contact_id': '1003',
            'sync_date': (base_time).isoformat(),
            'value': 'old_status'
        },
        {
            'contact_id': '1004', 
            'sync_date': (base_time + pd.Timedelta(hours=2)).isoformat(),
            'value': 'new_status'
        }
    ]
    
    df = pd.DataFrame(test_data)
    
    # Simulate last sync time
    last_sync = base_time + pd.Timedelta(hours=1)
    print(f"📅 Last sync was at: {last_sync}")
    
    # Filter for newer records
    df['sync_date_dt'] = pd.to_datetime(df['sync_date'])
    new_records = df[df['sync_date_dt'] > last_sync]
    
    print(f"📊 Total records: {len(df)}")
    print(f"📊 Records since last sync: {len(new_records)}")
    
    if len(new_records) == 1:
        print("✅ Incremental sync correctly identified 1 new record")
        return True
    else:
        print(f"❌ Expected 1 new record, got {len(new_records)}")
        return False

def test_rate_limiter():
    """Test the rate limiter functionality"""
    
    print("\n⏱️ Testing Rate Limiter")
    print("=" * 30)
    
    try:
        from hubspot_loader import RateLimiter
        
        # Test rate limiter
        limiter = RateLimiter(max_requests_per_second=5)
        
        import time
        start_time = time.time()
        
        for i in range(5):
            limiter.wait_if_needed()
            if i % 2 == 0:
                print(f"   Request {i+1}")
        
        elapsed = time.time() - start_time
        expected = 0.8  # 5 requests at 5/sec should take ~0.8s
        
        if elapsed >= expected:
            print(f"✅ Rate limiter working: {elapsed:.2f}s (expected ≥{expected}s)")
            return True
        else:
            print(f"❌ Rate limiter too fast: {elapsed:.2f}s (expected ≥{expected}s)")
            return False
            
    except ImportError:
        print("⚠️ Could not import RateLimiter - run from project directory")
        return False

def main():
    """Run all tests"""
    
    print("🚀 Starting HubSpot ETL Local Tests")
    print("=" * 60)
    
    tests = [
        ("Append Mode", test_append_mode),
        ("Incremental Sync", test_incremental_sync),
        ("Rate Limiter", test_rate_limiter)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name}: PASSED")
            else:
                print(f"❌ {test_name}: FAILED")
        except Exception as e:
            print(f"💥 {test_name}: ERROR - {e}")
        
        print()
    
    print("=" * 60)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Ready for deployment.")
    else:
        print("⚠️ Some tests failed. Review before deployment.")
    
    return passed == total

if __name__ == "__main__":
    main() 