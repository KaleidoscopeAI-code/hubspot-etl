import requests
import json
from datetime import datetime
import pandas as pd

class HubSpotFieldsExplorer:
    def __init__(self, access_token):
        """
        Initialize the HubSpot API client
        
        Args:
            access_token (str): Your HubSpot private app access token
        """
        self.access_token = access_token
        self.base_url = "https://api.hubapi.com"
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
    
    def get_contact_properties(self):
        """
        Retrieve all contact properties from HubSpot
        
        Returns:
            dict: Response containing all contact properties
        """
        url = f"{self.base_url}/crm/v3/properties/contacts"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching contact properties: {e}")
            return None
    
    def filter_custom_properties(self, properties_data):
        """
        Filter and categorize properties to find custom user status fields
        
        Args:
            properties_data (dict): Raw properties data from HubSpot
            
        Returns:
            dict: Categorized properties
        """
        if not properties_data or 'results' not in properties_data:
            return {}
        
        categorized = {
            'custom_properties': [],
            'status_related': [],
            'datetime_properties': [],
            'id_properties': [],
            'all_properties': []
        }
        
        for prop in properties_data['results']:
            prop_info = {
                'name': prop['name'],
                'label': prop['label'],
                'type': prop['type'],
                'fieldType': prop.get('fieldType', 'N/A'),
                'description': prop.get('description', ''),
                'createdAt': prop.get('createdAt', ''),
                'modifiedAt': prop.get('modifiedAt', ''),
                'hubspotDefined': prop.get('hubspotDefined', False)
            }
            
            categorized['all_properties'].append(prop_info)
            
            # Custom properties (not HubSpot defined)
            if not prop.get('hubspotDefined', True):
                categorized['custom_properties'].append(prop_info)
            
            # Properties that might be status-related
            if any(keyword in prop['name'].lower() for keyword in ['status', 'stage', 'state', 'lifecycle']):
                categorized['status_related'].append(prop_info)
            
            # DateTime properties for tracking when status changed
            if prop['type'] in ['datetime', 'date']:
                categorized['datetime_properties'].append(prop_info)
            
            # ID-related properties
            if any(keyword in prop['name'].lower() for keyword in ['id', 'userid', 'user_id', 'contact_id']):
                categorized['id_properties'].append(prop_info)
        
        return categorized
    
    def get_sample_contact_data(self, properties=None, limit=5):
        """
        Get sample contact data to understand field values
        
        Args:
            properties (list): List of property names to retrieve
            limit (int): Number of contacts to retrieve
            
        Returns:
            dict: Sample contact data
        """
        url = f"{self.base_url}/crm/v3/objects/contacts"
        
        params = {
            'limit': limit
        }
        
        if properties:
            params['properties'] = ','.join(properties)
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching sample contact data: {e}")
            return None
    
    def display_findings(self, categorized_props):
        """
        Display the findings in a readable format
        
        Args:
            categorized_props (dict): Categorized properties data
        """
        print("=" * 80)
        print("HUBSPOT CONTACT FIELDS ANALYSIS")
        print("=" * 80)
        
        print(f"\n📊 SUMMARY:")
        print(f"   Total Properties: {len(categorized_props['all_properties'])}")
        print(f"   Custom Properties: {len(categorized_props['custom_properties'])}")
        print(f"   Status-Related Properties: {len(categorized_props['status_related'])}")
        print(f"   DateTime Properties: {len(categorized_props['datetime_properties'])}")
        print(f"   ID Properties: {len(categorized_props['id_properties'])}")
        
        # Custom Properties
        if categorized_props['custom_properties']:
            print(f"\n🔧 CUSTOM PROPERTIES ({len(categorized_props['custom_properties'])}):")
            for prop in categorized_props['custom_properties']:
                print(f"   • {prop['name']} ({prop['type']})")
                print(f"     Label: {prop['label']}")
                if prop['description']:
                    print(f"     Description: {prop['description']}")
                print()
        
        # Status-Related Properties
        if categorized_props['status_related']:
            print(f"\n📈 STATUS-RELATED PROPERTIES ({len(categorized_props['status_related'])}):")
            for prop in categorized_props['status_related']:
                print(f"   • {prop['name']} ({prop['type']})")
                print(f"     Label: {prop['label']}")
                print(f"     HubSpot Defined: {prop['hubspotDefined']}")
                print()
        
        # DateTime Properties
        if categorized_props['datetime_properties']:
            print(f"\n📅 DATETIME PROPERTIES ({len(categorized_props['datetime_properties'])}):")
            for prop in categorized_props['datetime_properties']:
                print(f"   • {prop['name']} ({prop['type']})")
                print(f"     Label: {prop['label']}")
                print(f"     HubSpot Defined: {prop['hubspotDefined']}")
                print()
        
        # ID Properties
        if categorized_props['id_properties']:
            print(f"\n🆔 ID PROPERTIES ({len(categorized_props['id_properties'])}):")
            for prop in categorized_props['id_properties']:
                print(f"   • {prop['name']} ({prop['type']})")
                print(f"     Label: {prop['label']}")
                print()
    
    def export_to_csv(self, categorized_props, filename=None):
        """
        Export findings to CSV for further analysis
        
        Args:
            categorized_props (dict): Categorized properties data
            filename (str): Optional filename for the CSV
        """
        if not filename:
            filename = f"hubspot_contact_properties_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        # Flatten all properties for CSV export
        all_props = []
        for prop in categorized_props['all_properties']:
            prop_data = prop.copy()
            prop_data['is_custom'] = not prop['hubspotDefined']
            prop_data['is_status_related'] = any(keyword in prop['name'].lower() 
                                               for keyword in ['status', 'stage', 'state', 'lifecycle'])
            prop_data['is_datetime'] = prop['type'] in ['datetime', 'date']
            prop_data['is_id_field'] = any(keyword in prop['name'].lower() 
                                         for keyword in ['id', 'userid', 'user_id', 'contact_id'])
            all_props.append(prop_data)
        
        df = pd.DataFrame(all_props)
        df.to_csv(filename, index=False)
        print(f"\n💾 Properties exported to: {filename}")
        return filename
    
    def suggest_pipeline_fields(self, categorized_props):
        """
        Suggest fields that might be useful for the Looker Studio pipeline
        
        Args:
            categorized_props (dict): Categorized properties data
        """
        print(f"\n🎯 SUGGESTED FIELDS FOR LOOKER STUDIO PIPELINE:")
        print("   Based on your requirements (user status, user ID, timestamp):\n")
        
        print("   For User ID:")
        if categorized_props['id_properties']:
            for prop in categorized_props['id_properties'][:3]:  # Show top 3
                print(f"   • {prop['name']} - {prop['label']}")
        else:
            print("   • hs_object_id (HubSpot's internal contact ID)")
            print("   • Consider creating a custom user_id property if needed")
        
        print(f"\n   For User Status:")
        status_candidates = categorized_props['status_related'] + categorized_props['custom_properties']
        if status_candidates:
            for prop in status_candidates[:5]:  # Show top 5
                print(f"   • {prop['name']} - {prop['label']} ({prop['type']})")
        else:
            print("   • No obvious status fields found - check custom properties")
        
        print(f"\n   For Timestamps:")
        if categorized_props['datetime_properties']:
            for prop in categorized_props['datetime_properties'][:5]:  # Show top 5
                print(f"   • {prop['name']} - {prop['label']}")
        else:
            print("   • createdate (when contact was created)")
            print("   • lastmodifieddate (when contact was last modified)")

def main():
    """
    Main function to run the HubSpot fields exploration
    """
    print("HubSpot Contact Fields Explorer")
    print("=" * 40)
    
    # Get access token from user
    access_token = input("Enter your HubSpot private app access token: ").strip()
    
    if not access_token:
        print("❌ Access token is required. Please create a private app in HubSpot and get the access token.")
        return
    
    # Initialize explorer
    explorer = HubSpotFieldsExplorer(access_token)
    
    # Get all contact properties
    print("\n🔍 Fetching contact properties from HubSpot...")
    properties_data = explorer.get_contact_properties()
    
    if not properties_data:
        print("❌ Failed to fetch properties. Please check your access token and permissions.")
        return
    
    # Categorize properties
    print("📋 Analyzing and categorizing properties...")
    categorized_props = explorer.filter_custom_properties(properties_data)
    
    # Display findings
    explorer.display_findings(categorized_props)
    
    # Suggest pipeline fields
    explorer.suggest_pipeline_fields(categorized_props)
    
    # Option to export to CSV
    export_choice = input("\n💾 Export detailed results to CSV? (y/n): ").strip().lower()
    if export_choice == 'y':
        explorer.export_to_csv(categorized_props)
    
    # Option to get sample data
    sample_choice = input("\n📊 Get sample contact data to see field values? (y/n): ").strip().lower()
    if sample_choice == 'y':
        # Get suggested properties for sampling
        suggested_props = ['hs_object_id', 'createdate', 'lastmodifieddate']
        
        # Add some custom and status properties for sampling
        if categorized_props['custom_properties']:
            suggested_props.extend([prop['name'] for prop in categorized_props['custom_properties'][:3]])
        if categorized_props['status_related']:
            suggested_props.extend([prop['name'] for prop in categorized_props['status_related'][:3]])
        
        print(f"\n🔍 Fetching sample data for properties: {', '.join(suggested_props)}")
        sample_data = explorer.get_sample_contact_data(properties=suggested_props)
        
        if sample_data and 'results' in sample_data:
            print(f"\n📋 SAMPLE CONTACT DATA:")
            for i, contact in enumerate(sample_data['results'][:3], 1):
                print(f"\n   Contact {i}:")
                for prop, value in contact.get('properties', {}).items():
                    print(f"     {prop}: {value}")

if __name__ == "__main__":
    main()