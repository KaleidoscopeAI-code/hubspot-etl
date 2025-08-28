#!/usr/bin/env python3
"""
Simple test script to check if user_status history exists in HubSpot
"""

import requests
import json
import os
from datetime import datetime

def test_user_status_history(access_token: str, contact_id: str = None):
    """Test if user_status history exists for a contact"""
    
    base_url = "https://api.hubapi.com"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # If no contact_id provided, get a sample contact first
    if not contact_id:
        print("🔍 Getting sample contacts...")
        url = f"{base_url}/crm/v3/objects/contacts"
        params = {
            'limit': 1,
            'properties': 'user_status'
        }
        
        response = requests.get(url, headers=headers, params=params)
        if response.status_code != 200:
            print(f"❌ Error getting contacts: {response.status_code}")
            return
            
        data = response.json()
        if not data.get('results'):
            print("❌ No contacts found")
            return
            
        contact_id = data['results'][0]['id']
        print(f"✅ Using sample contact: {contact_id}")
    
    # Get the contact with history
    print(f"🔍 Getting user_status history for contact {contact_id}...")
    url = f"{base_url}/crm/v3/objects/contacts/{contact_id}"
    params = {
        'properties': 'user_status',
        'propertiesWithHistory': 'user_status'
    }
    
    response = requests.get(url, headers=headers, params=params)
    if response.status_code != 200:
        print(f"❌ Error getting contact: {response.status_code}")
        return
        
    data = response.json()
    properties = data.get('properties', {})
    history = data.get('propertiesWithHistory', {}).get('user_status', [])
    
    print(f"📊 Current user_status: {properties.get('user_status', 'N/A')}")
    print(f"📈 History entries found: {len(history)}")
    
    if history:
        print("\n📋 History details:")
        for i, entry in enumerate(history):
            timestamp = entry.get('timestamp', 'N/A')
            value = entry.get('value', 'N/A')
            source = entry.get('sourceType', 'N/A')
            print(f"  {i+1}. Value: {value}, Source: {source}, Timestamp: {timestamp}")
    else:
        print("❌ No history found - this could mean:")
        print("   - The property was never changed")
        print("   - History tracking is disabled for this property")
        print("   - The contact is too new to have history")
        print("   - API permissions don't include history access")

def main():
    """Main function"""
    access_token = os.getenv('HUBSPOT_ACCESS_TOKEN')
    if not access_token:
        print("❌ Please set HUBSPOT_ACCESS_TOKEN environment variable")
        print("   export HUBSPOT_ACCESS_TOKEN='your_token_here'")
        return
    
    # Test with a sample contact
    test_user_status_history(access_token)
    
    # You can also test with a specific contact ID
    # test_user_status_history(access_token, "123456789")

if __name__ == "__main__":
    main() 