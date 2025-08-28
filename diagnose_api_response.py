#!/usr/bin/env python3
"""
Diagnostic script to examine HubSpot API response format for user_status history
"""

import requests
import json
import os
from pprint import pprint

def diagnose_api_response(access_token: str):
    """Examine the raw API response for user_status history"""
    
    base_url = "https://api.hubapi.com"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Get a sample contact
    print("🔍 Getting sample contacts...")
    url = f"{base_url}/crm/v3/objects/contacts"
    params = {
        'limit': 5,
        'properties': 'user_status,email,createdate'
    }
    
    response = requests.get(url, headers=headers, params=params)
    if response.status_code != 200:
        print(f"❌ Error getting contacts: {response.status_code}")
        return
        
    data = response.json()
    contacts = data.get('results', [])
    
    if not contacts:
        print("❌ No contacts found")
        return
    
    print(f"✅ Found {len(contacts)} contacts")
    
    # Test each contact for history
    for i, contact in enumerate(contacts):
        contact_id = contact['id']
        email = contact.get('properties', {}).get('email', 'N/A')
        user_status = contact.get('properties', {}).get('user_status', 'N/A')
        
        print(f"\n--- Contact {i+1}: {contact_id} ---")
        print(f"Email: {email}")
        print(f"Current user_status: {user_status}")
        
        # Get detailed history
        detail_url = f"{base_url}/crm/v3/objects/contacts/{contact_id}"
        detail_params = {
            'properties': 'user_status',
            'propertiesWithHistory': 'user_status'
        }
        
        detail_response = requests.get(detail_url, headers=headers, params=detail_params)
        if detail_response.status_code == 200:
            detail_data = detail_response.json()
            
            # Check if propertiesWithHistory exists
            if 'propertiesWithHistory' in detail_data:
                history = detail_data['propertiesWithHistory'].get('user_status', [])
                print(f"History entries: {len(history)}")
                
                if history:
                    print("Raw history data:")
                    pprint(history[:2])  # Show first 2 entries
                else:
                    print("No history data found")
                    
                # Check the structure
                if history:
                    first_entry = history[0]
                    print(f"\nHistory entry structure:")
                    for key, value in first_entry.items():
                        print(f"  {key}: {type(value).__name__} = {value}")
            else:
                print("❌ propertiesWithHistory not found in response")
                print("Available keys:", list(detail_data.keys()))
        else:
            print(f"❌ Error getting detail: {detail_response.status_code}")
        
        # Only test first 3 contacts to avoid overwhelming the API
        if i >= 2:
            break

def main():
    """Main function"""
    access_token = os.getenv('HUBSPOT_ACCESS_TOKEN')
    if not access_token:
        print("❌ Please set HUBSPOT_ACCESS_TOKEN environment variable")
        print("   export HUBSPOT_ACCESS_TOKEN='your_token_here'")
        return
    
    diagnose_api_response(access_token)

if __name__ == "__main__":
    main() 