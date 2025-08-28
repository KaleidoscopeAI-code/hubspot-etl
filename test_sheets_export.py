#!/usr/bin/env python3
"""
Test script to verify Google Sheets export works correctly
"""

import pandas as pd
from datetime import datetime, timezone
import os
import sys

def create_test_dataframe():
    """Create a test DataFrame with various data types that could cause JSON issues"""
    
    # Create test data with different types
    test_data = [
        {
            'contact_id': '1001',
            'property_name': 'user_status',
            'value': 'page_welcome',
            'datetime': pd.Timestamp('2025-08-12 10:00:00+00:00'),
            'date': pd.Timestamp('2025-08-12').date(),
            'year': 2025,
            'month': 8,
            'day_of_week': 'Tuesday',
            'sequence_number': 1,
            'source_type': 'CURRENT_VALUE',
            'source_id': '',
            'source_label': 'Current value (no history available)',
            'updated_by_user_id': '',
            'timestamp_ms': 1755000000000,
            'sync_date': pd.Timestamp('2025-08-12T10:00:00+00:00'),
            'sync_type': 'initial_backlog'
        },
        {
            'contact_id': '1002',
            'property_name': 'user_status',
            'value': 'page_eligible',
            'datetime': pd.Timestamp('2025-08-12 10:30:00+00:00'),
            'date': pd.Timestamp('2025-08-12').date(),
            'year': 2025,
            'month': 8,
            'day_of_week': 'Tuesday',
            'sequence_number': 1,
            'source_type': 'CURRENT_VALUE',
            'source_id': '',
            'source_label': 'Current value (no history available)',
            'updated_by_user_id': '',
            'timestamp_ms': 1755001800000,
            'sync_date': pd.Timestamp('2025-08-12T10:30:00+00:00'),
            'sync_type': 'initial_backlog'
        }
    ]
    
    df = pd.DataFrame(test_data)
    
    # Add some problematic columns that might cause issues
    df['created_at'] = pd.Timestamp.now()
    df['updated_at'] = pd.Timestamp.now()
    
    return df

def test_data_preparation():
    """Test the data preparation function"""
    
    print("🧪 Testing Data Preparation for Google Sheets")
    print("=" * 50)
    
    try:
        from hubspot_loader import HubSpotBacklogLoader
        
        # Create test data
        df = create_test_dataframe()
        print(f"✅ Created test DataFrame with {len(df)} rows")
        print(f"📊 Data types: {df.dtypes.to_dict()}")
        
        # Create loader instance
        loader = HubSpotBacklogLoader("dummy_token")
        
        # Test data preparation
        df_clean = loader._prepare_data_for_sheets(df)
        
        print(f"\n✅ Data preparation successful!")
        print(f"📊 Clean data types: {df_clean.dtypes.to_dict()}")
        
        # Check that all data is now string type
        all_strings = all(df_clean[col].dtype == 'object' for col in df_clean.columns)
        if all_strings:
            print("✅ All columns converted to strings successfully")
        else:
            print("⚠️ Some columns are not strings")
            for col in df_clean.columns:
                if df_clean[col].dtype != 'object':
                    print(f"   - {col}: {df_clean[col].dtype}")
        
        # Test JSON serialization
        print("\n🧪 Testing JSON serialization...")
        try:
            import json
            test_json = df_clean.to_dict('records')
            json.dumps(test_json)
            print("✅ JSON serialization successful")
        except Exception as e:
            print(f"❌ JSON serialization failed: {e}")
            return False
        
        return True
        
    except ImportError as e:
        print(f"❌ Could not import HubSpotBacklogLoader: {e}")
        print("Make sure you're running from the project directory")
        return False
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        return False

def test_google_sheets_connection():
    """Test basic Google Sheets connection"""
    
    print("\n🔐 Testing Google Sheets Connection")
    print("=" * 40)
    
    # Check if service account file exists
    service_account_file = "service_account.json"
    if not os.path.exists(service_account_file):
        print(f"❌ Service account file not found: {service_account_file}")
        return False
    
    # Check if we have the required dependencies
    try:
        from googleapiclient.discovery import build
        from google.oauth2 import service_account
        print("✅ Google API dependencies available")
    except ImportError as e:
        print(f"❌ Missing Google API dependencies: {e}")
        print("Install with: pip install google-api-python-client google-auth")
        return False
    
    # Test authentication
    try:
        credentials = service_account.Credentials.from_service_account_file(
            service_account_file,
            scopes=['https://www.googleapis.com/auth/spreadsheets']
        )
        print("✅ Service account authentication successful")
        return True
    except Exception as e:
        print(f"❌ Service account authentication failed: {e}")
        return False

def main():
    """Run all tests"""
    
    print("🚀 Starting Google Sheets Export Tests")
    print("=" * 60)
    
    tests = [
        ("Data Preparation", test_data_preparation),
        ("Google Sheets Connection", test_google_sheets_connection)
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
        print("🎉 All tests passed! Google Sheets export should work now.")
        print("\n📋 Next steps:")
        print("1. Run your HubSpot ETL script again")
        print("2. Check the logs for successful export")
        print("3. Verify data appears in your Google Sheet")
    else:
        print("⚠️ Some tests failed. Review the errors above.")
    
    return passed == total

if __name__ == "__main__":
    main() 