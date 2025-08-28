import requests
import json
from datetime import datetime
import pandas as pd
from collections import Counter

class HubSpotStatusExplorer:
    def __init__(self, access_token):
        """
        Initialize the HubSpot API client for status exploration
        
        Args:
            access_token (str): Your HubSpot private app access token
        """
        self.access_token = access_token
        self.base_url = "https://api.hubapi.com"
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
    
    def find_status_properties(self):
        """
        Find all properties that might contain user status information
        
        Returns:
            list: List of potential status properties
        """
        url = f"{self.base_url}/crm/v3/properties/contacts"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            properties_data = response.json()
            
            status_properties = []
            status_keywords = [
                'status', 'stage', 'state', 'lifecycle', 'phase', 'level',
                'tier', 'category', 'classification', 'type', 'segment',
                'engagement', 'activity', 'behavior', 'journey', 'funnel'
            ]
            
            for prop in properties_data.get('results', []):
                prop_name = prop['name'].lower()
                prop_label = prop['label'].lower()
                
                # Check if property name or label contains status-related keywords
                if any(keyword in prop_name or keyword in prop_label for keyword in status_keywords):
                    status_properties.append({
                        'name': prop['name'],
                        'label': prop['label'],
                        'type': prop['type'],
                        'fieldType': prop.get('fieldType', 'N/A'),
                        'description': prop.get('description', ''),
                        'hubspotDefined': prop.get('hubspotDefined', False),
                        'options': prop.get('options', [])
                    })
            
            return status_properties
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching properties: {e}")
            return []
    
    def get_contact_status_examples(self, status_properties, sample_size=50):
        """
        Get actual contact data showing status field values
        
        Args:
            status_properties (list): List of status properties to examine
            sample_size (int): Number of contacts to sample
            
        Returns:
            dict: Contact data with status examples
        """
        if not status_properties:
            return {}
        
        # Extract property names for API call
        property_names = [prop['name'] for prop in status_properties]
        # Always include basic identifiers and timestamps
        property_names.extend(['hs_object_id', 'createdate', 'lastmodifieddate', 'email'])
        
        url = f"{self.base_url}/crm/v3/objects/contacts"
        params = {
            'limit': sample_size,
            'properties': ','.join(property_names)
        }
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching contact data: {e}")
            return {}
    
    def analyze_status_values(self, contacts_data, status_properties):
        """
        Analyze the actual values found in status fields
        
        Args:
            contacts_data (dict): Raw contact data from HubSpot
            status_properties (list): List of status properties
            
        Returns:
            dict: Analysis of status values
        """
        analysis = {}
        
        if not contacts_data.get('results'):
            return analysis
        
        for prop in status_properties:
            prop_name = prop['name']
            values = []
            populated_count = 0
            
            # Collect all values for this property
            for contact in contacts_data['results']:
                value = contact.get('properties', {}).get(prop_name)
                if value is not None and value != '':
                    values.append(value)
                    populated_count += 1
            
            # Analyze the collected values
            value_counts = Counter(values)
            unique_values = list(set(values))
            
            analysis[prop_name] = {
                'property_info': prop,
                'total_contacts_checked': len(contacts_data['results']),
                'contacts_with_value': populated_count,
                'population_rate': f"{(populated_count / len(contacts_data['results']) * 100):.1f}%",
                'unique_values': unique_values,
                'value_distribution': dict(value_counts),
                'sample_values': values[:10]  # First 10 values as examples
            }
        
        return analysis
    
    def display_status_examples(self, analysis):
        """
        Display the status field analysis in a readable format
        
        Args:
            analysis (dict): Analysis results from analyze_status_values
        """
        print("=" * 100)
        print("HUBSPOT USER STATUS FIELD EXAMPLES")
        print("=" * 100)
        
        if not analysis:
            print("❌ No status-related properties found or no data available.")
            return
        
        for prop_name, data in analysis.items():
            prop_info = data['property_info']
            
            print(f"\n🏷️  PROPERTY: {prop_name}")
            print(f"    Label: {prop_info['label']}")
            print(f"    Type: {prop_info['type']} ({prop_info['fieldType']})")
            print(f"    HubSpot Defined: {prop_info['hubspotDefined']}")
            if prop_info['description']:
                print(f"    Description: {prop_info['description']}")
            
            print(f"\n📊 DATA ANALYSIS:")
            print(f"    Contacts Checked: {data['total_contacts_checked']}")
            print(f"    Contacts with Value: {data['contacts_with_value']}")
            print(f"    Population Rate: {data['population_rate']}")
            print(f"    Unique Values Count: {len(data['unique_values'])}")
            
            if data['unique_values']:
                print(f"\n✨ UNIQUE VALUES FOUND:")
                for value in sorted(data['unique_values'])[:20]:  # Show up to 20 unique values
                    count = data['value_distribution'].get(value, 0)
                    percentage = (count / data['contacts_with_value'] * 100) if data['contacts_with_value'] > 0 else 0
                    print(f"      • '{value}' (appears {count} times, {percentage:.1f}%)")
                
                if len(data['unique_values']) > 20:
                    print(f"      ... and {len(data['unique_values']) - 20} more values")
            
            # Show predefined options if available
            if prop_info.get('options'):
                print(f"\n⚙️  PREDEFINED OPTIONS:")
                for option in prop_info['options']:
                    print(f"      • {option.get('label', 'N/A')} (value: {option.get('value', 'N/A')})")
            
            print(f"\n📝 SAMPLE VALUES:")
            if data['sample_values']:
                for i, value in enumerate(data['sample_values'][:5], 1):
                    print(f"      {i}. '{value}'")
            else:
                print("      No values found in sample data")
            
            print("\n" + "-" * 80)
    
    def get_detailed_contact_examples(self, analysis, top_properties=3):
        """
        Get detailed examples showing complete contact records with status values
        
        Args:
            analysis (dict): Analysis results
            top_properties (int): Number of top properties to show detailed examples for
        """
        # Sort properties by population rate to focus on most useful ones
        sorted_props = sorted(analysis.items(), 
                            key=lambda x: x[1]['contacts_with_value'], 
                            reverse=True)
        
        print(f"\n🔍 DETAILED CONTACT EXAMPLES")
        print("=" * 60)
        
        for prop_name, data in sorted_props[:top_properties]:
            print(f"\n📋 Examples for: {prop_name} ({data['property_info']['label']})")
            print("-" * 50)
            
            # Get some contacts with this property populated
            url = f"{self.base_url}/crm/v3/objects/contacts"
            params = {
                'limit': 10,
                'properties': f"hs_object_id,email,{prop_name},createdate,lastmodifieddate"
            }
            
            try:
                response = requests.get(url, headers=self.headers, params=params)
                response.raise_for_status()
                contacts_data = response.json()
                
                examples_shown = 0
                for contact in contacts_data.get('results', []):
                    props = contact.get('properties', {})
                    status_value = props.get(prop_name)
                    
                    if status_value and examples_shown < 5:
                        examples_shown += 1
                        print(f"\nContact {examples_shown}:")
                        print(f"  ID: {props.get('hs_object_id', 'N/A')}")
                        print(f"  Email: {props.get('email', 'No email')[:30]}{'...' if len(props.get('email', '')) > 30 else ''}")
                        print(f"  {prop_name}: '{status_value}'")
                        print(f"  Created: {props.get('createdate', 'N/A')}")
                        print(f"  Modified: {props.get('lastmodifieddate', 'N/A')}")
                
                if examples_shown == 0:
                    print("  No contacts found with this property populated.")
                    
            except requests.exceptions.RequestException as e:
                print(f"  Error fetching detailed examples: {e}")
    
    def export_status_analysis(self, analysis, filename=None):
        """
        Export the status analysis to CSV
        
        Args:
            analysis (dict): Analysis results
            filename (str): Optional filename
        """
        if not filename:
            filename = f"hubspot_status_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        export_data = []
        for prop_name, data in analysis.items():
            prop_info = data['property_info']
            
            # Create a row for each unique value
            for value, count in data['value_distribution'].items():
                export_data.append({
                    'property_name': prop_name,
                    'property_label': prop_info['label'],
                    'property_type': prop_info['type'],
                    'hubspot_defined': prop_info['hubspotDefined'],
                    'status_value': value,
                    'count': count,
                    'percentage': (count / data['contacts_with_value'] * 100) if data['contacts_with_value'] > 0 else 0,
                    'total_contacts_checked': data['total_contacts_checked'],
                    'population_rate': data['population_rate']
                })
        
        if export_data:
            df = pd.DataFrame(export_data)
            df.to_csv(filename, index=False)
            print(f"\n💾 Status analysis exported to: {filename}")
            return filename
        else:
            print("❌ No data to export")
            return None

def main():
    """
    Main function to run the HubSpot status exploration
    """
    print("HubSpot User Status Examples Extractor")
    print("=" * 50)
    
    # Option 1: Hardcode your access token here (replace YOUR_TOKEN_HERE)
    access_token = "YOUR_HUBSPOT_ACCESS_TOKEN_HERE"  # Replace with your actual token
    
    # Option 2: Get access token from user input (comment out the line above and uncomment below)
    # access_token = input("Enter your HubSpot private app access token: ").strip()
    
    if not access_token or access_token == "YOUR_HUBSPOT_ACCESS_TOKEN_HERE":
        access_token = input("Enter your HubSpot private app access token: ").strip()
    
    if not access_token:
        print("❌ Access token is required.")
        return
    
    # Initialize explorer
    explorer = HubSpotStatusExplorer(access_token)
    
    # Find status-related properties
    print("\n🔍 Finding status-related properties...")
    status_properties = explorer.find_status_properties()
    
    if not status_properties:
        print("❌ No status-related properties found.")
        return
    
    print(f"✅ Found {len(status_properties)} potential status properties")
    
    # Get sample size from user
    try:
        sample_size = int(input(f"\nHow many contacts to analyze? (default: 100): ") or "100")
    except ValueError:
        sample_size = 100
    
    # Get contact examples
    print(f"\n📊 Analyzing {sample_size} contacts for status examples...")
    contacts_data = explorer.get_contact_status_examples(status_properties, sample_size)
    
    if not contacts_data:
        print("❌ Failed to fetch contact data.")
        return
    
    # Analyze status values
    print("🔬 Analyzing status field values...")
    analysis = explorer.analyze_status_values(contacts_data, status_properties)
    
    # Display results
    explorer.display_status_examples(analysis)
    
    # Show detailed examples
    show_detailed = input(f"\n🔍 Show detailed contact examples? (y/n): ").strip().lower()
    if show_detailed == 'y':
        explorer.get_detailed_contact_examples(analysis)
    
    # Export option
    export_choice = input(f"\n💾 Export analysis to CSV? (y/n): ").strip().lower()
    if export_choice == 'y':
        explorer.export_status_analysis(analysis)
    
    print(f"\n✅ Analysis complete! Found examples from {len(analysis)} status-related properties.")

if __name__ == "__main__":
    main()