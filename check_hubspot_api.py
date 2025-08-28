#!/usr/bin/env python3
"""
Comprehensive HubSpot API diagnostic script
"""

import requests
import json
import os
from pprint import pprint

def check_api_access(access_token: str):
    """Check basic API access and permissions"""
    print("🔍 Checking HubSpot API access...")
    
    base_url = "https://api.hubapi.com"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Test 1: Check if we can access the API
    print("\n1️⃣ Testing basic API access...")
    try:
        response = requests.get(f"{base_url}/crm/v3/objects/contacts", headers=headers, params={'limit': 1})
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print("   ✅ API access successful")
        elif response.status_code == 401:
            print("   ❌ Unauthorized - check your access token")
            return False
        elif response.status_code == 403:
            print("   ❌ Forbidden - check your API permissions")
            return False
        else:
            print(f"   ❌ Unexpected status: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Connection error: {e}")
        return False
    
    return True

def check_user_status_property(access_token: str):
    """Check the user_status property configuration"""
    print("\n2️⃣ Checking user_status property configuration...")
    
    base_url = "https://api.hubapi.com"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    url = f"{base_url}/crm/v3/properties/contacts/user_status"
    
    try:
        response = requests.get(url, headers=headers)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("   ✅ Property found")
            print(f"   Name: {data.get('name')}")
            print(f"   Label: {data.get('label')}")
            print(f"   Type: {data.get('type')}")
            print(f"   Field Type: {data.get('fieldType')}")
            print(f"   Group Name: {data.get('groupName')}")
            
            # Check if history tracking is enabled
            if 'historyTracking' in data:
                print(f"   History Tracking: {data.get('historyTracking')}")
            else:
                print("   History Tracking: Not specified (may be disabled)")
                
        elif response.status_code == 404:
            print("   ❌ Property not found")
        else:
            print(f"   ❌ Unexpected status: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error: {e}")

def check_contact_with_history(access_token: str):
    """Check a specific contact for user_status history"""
    print("\n3️⃣ Checking contact for user_status history...")
    
    base_url = "https://api.hubapi.com"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # First, get a contact that has user_status
    print("   Getting contacts with user_status...")
    url = f"{base_url}/crm/v3/objects/contacts"
    params = {
        'limit': 10,
        'properties': 'user_status,email,createdate'
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        if response.status_code != 200:
            print(f"   ❌ Error getting contacts: {response.status_code}")
            return
            
        data = response.json()
        contacts = data.get('results', [])
        
        if not contacts:
            print("   ❌ No contacts found")
            return
        
        print(f"   ✅ Found {len(contacts)} contacts")
        
        # Find contacts with user_status values
        contacts_with_status = [c for c in contacts if c.get('properties', {}).get('user_status')]
        
        if not contacts_with_status:
            print("   ❌ No contacts with user_status found")
            return
        
        print(f"   ✅ Found {len(contacts_with_status)} contacts with user_status")
        
        # Test the first contact with user_status
        test_contact = contacts_with_status[0]
        contact_id = test_contact['id']
        email = test_contact.get('properties', {}).get('email', 'N/A')
        user_status = test_contact.get('properties', {}).get('user_status', 'N/A')
        
        print(f"   Testing contact: {contact_id} ({email})")
        print(f"   Current user_status: {user_status}")
        
        # Now get the detailed history
        detail_url = f"{base_url}/crm/v3/objects/contacts/{contact_id}"
        detail_params = {
            'properties': 'user_status',
            'propertiesWithHistory': 'user_status'
        }
        
        detail_response = requests.get(detail_url, headers=headers, params=detail_params)
        print(f"   Detail request status: {detail_response.status_code}")
        
        if detail_response.status_code == 200:
            detail_data = detail_response.json()
            
            # Check what keys are available
            print(f"   Available keys in response: {list(detail_data.keys())}")
            
            # Check if propertiesWithHistory exists
            if 'propertiesWithHistory' in detail_data:
                history = detail_data['propertiesWithHistory'].get('user_status', [])
                print(f"   History entries found: {len(history)}")
                
                if history:
                    print("   ✅ History data found!")
                    print("   First history entry:")
                    pprint(history[0])
                else:
                    print("   ❌ No history entries (empty array)")
            else:
                print("   ❌ propertiesWithHistory key not found")
                
                # Check if there are other history-related keys
                history_keys = [k for k in detail_data.keys() if 'history' in k.lower()]
                if history_keys:
                    print(f"   Found history-related keys: {history_keys}")
                    
        else:
            print(f"   ❌ Error getting detail: {detail_response.status_code}")
            if detail_response.text:
                print(f"   Response text: {detail_response.text[:200]}...")
                
    except Exception as e:
        print(f"   ❌ Error: {e}")

def check_api_permissions(access_token: str):
    """Check what API scopes we have access to"""
    print("\n4️⃣ Checking API permissions...")
    
    base_url = "https://api.hubapi.com"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Try to get different types of data to see what we can access
    endpoints_to_test = [
        ("Contacts (basic)", "/crm/v3/objects/contacts", {'limit': 1}),
        ("Contact properties", "/crm/v3/properties/contacts", {'limit': 1}),
        ("Deals", "/crm/v3/objects/deals", {'limit': 1}),
        ("Companies", "/crm/v3/objects/companies", {'limit': 1}),
    ]
    
    for name, endpoint, params in endpoints_to_test:
        try:
            response = requests.get(f"{base_url}{endpoint}", headers=headers, params=params)
            status = "✅" if response.status_code == 200 else f"❌ ({response.status_code})"
            print(f"   {name}: {status}")
        except Exception as e:
            print(f"   {name}: ❌ Error: {e}")

def main():
    """Main function"""
    access_token = os.getenv('HUBSPOT_ACCESS_TOKEN')
    if not access_token:
        print("❌ Please set HUBSPOT_ACCESS_TOKEN environment variable")
        print("   export HUBSPOT_ACCESS_TOKEN='your_token_here'")
        return
    
    print("🚀 Starting HubSpot API diagnostic...")
    print(f"Token preview: {access_token[:10]}...{access_token[-10:]}")
    
    # Run all checks
    if check_api_access(access_token):
        check_user_status_property(access_token)
        check_contact_with_history(access_token)
        check_api_permissions(access_token)
    
    print("\n🎯 Diagnostic complete!")
    print("\nNext steps:")
    print("1. Check if history tracking is enabled for user_status property")
    print("2. Verify your API token has the right scopes")
    print("3. Check if the property has been modified recently")

if __name__ == "__main__":
    main() 