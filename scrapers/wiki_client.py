"""
MediaWiki API client for Tolkien Gateway
Handles API calls with proper rate limiting and bot identification
"""

import requests
import time
from typing import Dict, Optional, List

class TolkienGatewayClient:
    """Client for accessing Tolkien Gateway via MediaWiki API"""
    
    def __init__(self, base_url: str = "https://tolkiengateway.net/w/api.php"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'TolkienKG-Bot/1.0 (Educational Project)'
        })
        self.rate_limit_delay = 1.0  # Seconds between requests
        
    def _make_request(self, params: Dict) -> Dict:
        """Make API request with rate limiting"""
        time.sleep(self.rate_limit_delay)
        
        params.update({
            'format': 'json',
            'formatversion': '2'
        })
        
        response = self.session.get(self.base_url, params=params)
        response.raise_for_status()
        return response.json()
    
    def list_all_pages(self, limit: int = 500):
        """
        List all pages in the wiki with pagination support
        
        Args:
            limit: Number of pages per request (max 500)
            
        Yields:
            Page information dictionaries
        """
        params = {
            'action': 'query',
            'list': 'allpages',
            'aplimit': min(limit, 500)
        }
        
        while True:
            data = self._make_request(params)
            
            if 'query' in data and 'allpages' in data['query']:
                for page in data['query']['allpages']:
                    yield page
            
            if 'continue' in data:
                params.update(data['continue'])
            else:
                break
    
    def get_page_content(self, page_title: str) -> Optional[Dict]:
        """
        Get page content including wikitext
        
        Args:
            page_title: Title of the wiki page
            
        Returns:
            Dictionary with page content or None if page doesn't exist
        """
        params = {
            'action': 'parse',
            'page': page_title,
            'prop': 'wikitext',
            'disablelimitreport': True
        }
        
        try:
            data = self._make_request(params)
            if 'parse' in data:
                return data['parse']
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                return None
            raise
        
        return None
    
    def get_page_content_extended(self, page_title: str) -> Optional[Dict]:
        """
        Get extended page content including wikitext, categories, links, and external links
        
        Args:
            page_title: Title of the wiki page
            
        Returns:
            Dictionary with extended page content or None if page doesn't exist
        """
        params = {
            'action': 'parse',
            'page': page_title,
            'prop': 'wikitext|categories|links|externallinks|templates|images',
            'disablelimitreport': True
        }
        
        try:
            data = self._make_request(params)
            if 'parse' in data:
                return data['parse']
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                return None
            raise
        
        return None
    
    def get_category_members(self, category_name: str, limit: int = None) -> List[Dict]:
        """
        Get all members of a category
        
        Args:
            category_name: Name of the category (without 'Category:' prefix)
            limit: Maximum number of members to return
            
        Returns:
            List of category member dictionaries
        """
        members = []
        
        params = {
            'action': 'query',
            'list': 'categorymembers',
            'cmtitle': f'Category:{category_name}',
            'cmlimit': min(500, limit) if limit else 500,
            'cmtype': 'page'
        }
        
        while True:
            data = self._make_request(params)
            
            if 'query' in data and 'categorymembers' in data['query']:
                for member in data['query']['categorymembers']:
                    members.append(member)
                    if limit and len(members) >= limit:
                        return members
            
            if 'continue' in data:
                params.update(data['continue'])
            else:
                break
        
        return members
    
    def search_pages(self, query: str, limit: int = 50) -> List[Dict]:
        """Search for pages matching query"""
        params = {
            'action': 'query',
            'list': 'search',
            'srsearch': query,
            'srlimit': min(limit, 50),
            'srnamespace': 0
        }
        
        try:
            data = self._make_request(params)
            if 'query' in data and 'search' in data['query']:
                return data['query']['search']
        except Exception as e:
            print(f"Error searching for {query}: {e}")
        
        return []
    
    def get_random_pages(self, limit: int = 10) -> List[Dict]:
        """Get random pages from the wiki"""
        pages = []
        
        # Make multiple requests since random API has low limits
        batch_size = min(10, limit)
        while len(pages) < limit:
            params = {
                'action': 'query',
                'list': 'random',
                'rnlimit': batch_size,
                'rnnamespace': 0
            }
            
            try:
                data = self._make_request(params)
                if 'query' in data and 'random' in data['query']:
                    batch = data['query']['random']
                    pages.extend(batch)
                    
                    if len(batch) < batch_size:
                        break
            except Exception as e:
                print(f"Error getting random pages: {e}")
                break
        
        return pages[:limit]
    
    def get_all_pages_by_prefix(self, prefix: str, limit: int = 100) -> List[Dict]:
        """Get all pages starting with a prefix"""
        params = {
            'action': 'query',
            'list': 'allpages',
            'apprefix': prefix,
            'aplimit': min(limit, 500)
        }
        
        pages = []
        while len(pages) < limit:
            try:
                data = self._make_request(params)
                
                if 'query' in data and 'allpages' in data['query']:
                    batch = data['query']['allpages']
                    pages.extend(batch)
                    
                    if len(batch) < params['aplimit']:
                        break
                
                if 'continue' in data:
                    params.update(data['continue'])
                else:
                    break
                    
            except Exception as e:
                print(f"Error fetching pages with prefix {prefix}: {e}")
                break
        
        return pages[:limit]
    
    def get_comprehensive_page_data(self, page_title: str) -> Optional[Dict]:
        """Get comprehensive page data including all available properties"""
        params = {
            'action': 'query',
            'titles': page_title,
            'prop': 'info|pageprops|categories|links|templates|images|langlinks|iwlinks|extlinks',
            'inprop': 'url|length|touched|lastrevid',
            'cllimit': 'max',
            'pllimit': 'max',
            'tllimit': 'max',
            'imlimit': 'max'
        }
        
        try:
            data = self._make_request(params)
            if 'query' in data and 'pages' in data['query']:
                pages = data['query']['pages']
                # Handle both dict and list formats
                if isinstance(pages, dict):
                    # Old format: pages is a dict with page IDs as keys
                    if pages:
                        return list(pages.values())[0]
                elif isinstance(pages, list):
                    # New format: pages is a list
                    if pages:
                        return pages[0]
        except Exception as e:
            print(f"Error getting comprehensive data for {page_title}: {e}")
        
        return None

def main():
    """Example usage of the client"""
    client = TolkienGatewayClient()
    
    print("Testing with Elrond page:")
    elrond_content = client.get_page_content("Elrond")
    if elrond_content:
        print(f"Title: {elrond_content['title']}")
        print(f"Wikitext length: {len(elrond_content.get('wikitext', ''))}")
    else:
        print("Could not retrieve Elrond page")

if __name__ == "__main__":
    main()