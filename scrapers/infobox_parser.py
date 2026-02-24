"""
Enhanced infobox parser for Tolkien Gateway wiki pages
Supports multiple infobox types and extracts structured data from MediaWiki templates
"""

import mwparserfromhell
import re
from typing import List, Dict, Any
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from infobox_types import MultipleInfoboxParser
except ImportError:
    from .infobox_types import MultipleInfoboxParser

class InfoboxParser:
    """Parser for extracting infobox data from wikitext"""
    
    def __init__(self):
        self.multiple_parser = MultipleInfoboxParser()
    
    def parse_wikitext(self, wikitext: str, page_title: str) -> List[Dict]:
        """
        Parse wikitext and extract all infoboxes
        
        Args:
            wikitext: Raw wikitext content
            page_title: Title of the wiki page
            
        Returns:
            List of parsed infobox dictionaries
        """
        try:
            parsed = mwparserfromhell.parse(wikitext)
            infoboxes = []
            
            for template in parsed.filter_templates():
                template_name = str(template.name).strip().lower()
                
                if 'infobox' in template_name or self._is_known_infobox(template_name):
                    infobox_data = self._extract_template_data(template)
                    
                    infobox_type = self.multiple_parser.identify_infobox_type(template_name)
                    
                    parsed_infobox = self.multiple_parser.parse_infobox_by_type(
                        infobox_data, infobox_type, page_title
                    )
                    
                    if parsed_infobox:
                        infoboxes.append(parsed_infobox)
            
            return infoboxes
            
        except Exception as e:
            print(f"Error parsing wikitext for {page_title}: {e}")
            return []
    
    def _is_known_infobox(self, template_name: str) -> bool:
        """Check if template name matches known infobox patterns"""
        known_patterns = [
            # Core infobox types
            'character', 'location', 'item', 'weapon', 'book', 'battle',
            'adaptation', 'film', 'language', 'person', 'place',
            
            # Race-specific templates
            'elves', 'dwarves', 'men', 'edain', 'gondorian', 'rohirrim',
            'northmen', 'numenorean', 'easterling', 'arnorian', 'noldor',
            'sindar', 'vanyar', 'valar', 'maiar', 'ent', 'eagle', 'dragon',
            'avar', 'nandor', 'druadan', 'half-elf',
            
            # Location types
            'mountain', 'amonhen', 'mallorn', 'kingdom',
            
            # Media and publications
            'album', 'audiobook', 'episode', 'song', 'poem', 'journal',
            'letter', 'video game', 'board game', 'puzzle',
            
            # Objects and collectibles
            'object', 'plant', 'collectible', 'collectible card',
            
            # Organizations and events
            'organization', 'company', 'band', 'noble house', 'convention',
            'campaign', 'scene', 'chapter', 'events', 'war',
            
            # People (real world)
            'modernpeople', 'actor', 'artist', 'author', 'director',
            
            # Special categories
            'race', 'people', 'website', 'other', 'evil', 'seven',
            'vtbox', 'user', 'beyondbree', 'mythlore', 'infoboxes'
        ]
        
        for pattern in known_patterns:
            if pattern in template_name:
                return True
        
        return False
    
    def _extract_template_data(self, template) -> Dict:
        """Extract parameters from a MediaWiki template"""
        data = {
            'template': str(template.name).strip(),
            'parameters': {}
        }
        
        for param in template.params:
            param_name = str(param.name).strip()
            param_value = str(param.value).strip()
            
            if param_name and param_value:
                data['parameters'][param_name] = param_value
        
        return data
    
    def get_infobox_statistics(self, infoboxes: List[Dict]) -> Dict:
        """Get statistics about parsed infoboxes"""
        return self.multiple_parser.get_type_statistics(infoboxes)

def main():
    """Test the infobox parser"""
    parser = InfoboxParser()
    
    sample_wikitext = """
    {{infobox character
    |name=Aragorn
    |race=Man
    |gender=Male
    |birth=TA 2931
    |death=FO 120
    |spouse=Arwen
    }}
    
    {{infobox location
    |name=Rivendell
    |type=Hidden Valley
    |realm=Eriador
    |ruler=Elrond
    }}
    """
    
    results = parser.parse_wikitext(sample_wikitext, "Test Page")
    
    print(f"Found {len(results)} infoboxes:")
    for i, infobox in enumerate(results):
        print(f"\nInfobox {i+1}:")
        print(f"  Type: {infobox['infobox_type']}")
        print(f"  Entity: {infobox['entity_type']}")
        print(f"  Properties: {len(infobox['properties'])}")
    
    stats = parser.get_infobox_statistics(results)
    print(f"\nStatistics: {stats}")

if __name__ == '__main__':
    main()