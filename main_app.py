import requests
from parsel import Selector
import json
import re
import time

def fetch_contact_info(listing_id):
    """
    Fetch contact information for a listing using the API
    
    Args:
        listing_id: ID of the listing
    
    Returns:
        Dictionary containing contact information
    """
    if not listing_id:
        return {}
    
    url = f"https://www.dubizzle.com.om/api/listing/{listing_id}/contactInfo/"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        print(f"Fetching contact information for AD id {listing_id}")
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            response_json_data: dict = response.json()
            return {
                "contact_name": response_json_data.get("name", "n/a"),
                "contact_mobile": response_json_data.get("mobile", "n/a"),
                "contact_whatsapp": response_json_data.get("whatsapp", "n/a")
            }
        else:
            print(f"Failed to get contact info for listing {listing_id}: Status code {response.status_code}")
            return {}
    except Exception as e:
        print(f"Error fetching contact info for listing {listing_id}: {str(e)}")
        return {}

def scrape_dubizzle_property_listings(html_content):
    """
    Extract property listings from HTML content using parsel.
    
    Args:
        html_content: HTML content as a string
    
    Returns:
        List of dictionaries containing property details
    """
    # Parse the HTML content
    selector = Selector(text=html_content)
    
    # Find all property listings
    listings = selector.css('li[aria-label="Listing"]')
    print(f"Found {len(listings)} property listings")
    
    properties = []
    for listing in listings:
        # Helper function to safely extract text
        def extract_text(css_selector, default=""):
            result = listing.css(css_selector).get()
            return result.strip() if result else default
        
        # Get the property URL first to extract the ID
        property_url = extract_text('a::attr(href)')
        
        # Extract ID using regex pattern ID followed by numbers
        listing_id = ""
        if property_url:
            id_match = re.search(r'ID(\d+)\.html', property_url)
            if id_match:
                listing_id = id_match.group(1)
        
        property_data = {
            # Add listing ID
            'id': listing_id,
            
            # Basic information
            'price': extract_text('div[aria-label="Price"] span.ddc1b288::text'),
            'title': extract_text('h2._562a2db2::text'),
            'description': extract_text('div[aria-label="Description"] span._8206696c::text'),
            
            # Property details
            'bedrooms': extract_text('span[aria-label="Beds"] span._3e1113f0::text'),
            'bathrooms': extract_text('span[aria-label="Bathrooms"] span._3e1113f0::text'),
            'area': extract_text('span[aria-label="Area"] span._3e1113f0::text'),
            
            # Location and timing
            'location': extract_text('span[aria-label="Location"]::text').split('•')[0].strip() if '•' in extract_text('span[aria-label="Location"]::text') else extract_text('span[aria-label="Location"]::text'),
            'date_posted': extract_text('span[aria-label="Creation date"]::text'),
            
            # Media and links
            'image_url': extract_text('picture._5a8a8551 img::attr(src)'),
            'property_url': property_url,
            
            # Agency information from HTML
            'agency_name': extract_text('div._948d9e0a.e814c74d span._8206696c::text'),
            'agency_member_since': extract_text('div._948d9e0a.e814c74d span._1fcb6673::text'),
            'agency_verified': bool(listing.css('span._5f143d36 img._92240b2b').get()),
        }
        
        # Update property data with Contact information from API
        # Fetch contact information using the listing ID
        contact_info = {}
        if listing_id:
            contact_info = fetch_contact_info(listing_id)
            # Add a small delay to avoid overwhelming the server
            time.sleep(0.5)
            
        property_data.update(contact_info)

        properties.append(property_data)
    
    return properties

def fetch_html_from_url(url):
    """Fetch HTML content from a URL"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    response = requests.get(url, headers=headers)
    return response.text

def main():
    # You can either use a URL to fetch the HTML
    # url = "https://example.com/properties-for-rent-in-oman"
    html_content = fetch_html_from_url("https://www.dubizzle.com.om/en/properties/properties-for-rent/?page=2")
    
    # Or use a sample HTML string for testing
    # This is just a small snippet, you would use the full HTML in practice
    # html_content = """
    # <li class="" aria-label="Listing"><article class="_63a946ba e25f1844">
    # <!-- Your HTML content here -->
    # </article></li>
    # """
    
    # Parse the listings
    properties = scrape_dubizzle_property_listings(html_content)
    
    # Print the results
    print(f"Successfully scraped {len(properties)} properties")
    print(json.dumps(properties[0], indent=2) if properties else "No properties found")
    
    # Save to a JSON file
    with open('./scraped_json_data/dubizzle_oman_properties.json', 'w', encoding='utf-8') as f:
        json.dump(properties, f, ensure_ascii=False, indent=4)
    
    print(f"Saved property data to oman_properties.json")

if __name__ == "__main__":
    main()
