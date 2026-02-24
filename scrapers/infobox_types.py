"""
Support for multiple infobox types from Tolkien Gateway
Based on Category:Infobox_templates from the project instructions
"""

from typing import Dict, List, Any
import re

class MultipleInfoboxParser:
    """Parser for different types of infoboxes"""
    
    def __init__(self):
        # Define infobox type mappings and their key properties
        self.infobox_mappings = {
            # Character-related templates
            'character': {
                'template_names': ['infobox character', 'character'],
                'entity_type': 'Character',
                'key_properties': {
                    'name': 'schema:name',
                    'race': 'tkg-prop:race',
                    'gender': 'schema:gender',
                    'birth': 'schema:birthDate',
                    'death': 'schema:deathDate',
                    'spouse': 'schema:spouse',
                    'children': 'schema:children',
                    'parents': 'schema:parent',
                    'house': 'tkg-prop:house',
                    'culture': 'tkg-prop:culture',
                    'titles': 'tkg-prop:titles',
                    'weapon': 'tkg-prop:weapon',
                    'steed': 'tkg-prop:steed'
                }
            },
            
            # Race-specific character templates
            'elves': {
                'template_names': ['elves infobox', 'elves', 'noldor infobox', 'sindar infobox', 'vanyar infobox'],
                'entity_type': 'Character',
                'key_properties': {
                    'name': 'schema:name',
                    'race': 'tkg-prop:race',
                    'kindred': 'tkg-prop:kindred',
                    'realm': 'tkg-prop:realm',
                    'titles': 'tkg-prop:titles',
                    'birth': 'schema:birthDate',
                    'death': 'schema:deathDate'
                }
            },
            
            'dwarves': {
                'template_names': ['dwarves infobox', 'dwarves'],
                'entity_type': 'Character',
                'key_properties': {
                    'name': 'schema:name',
                    'race': 'tkg-prop:race',
                    'house': 'tkg-prop:house',
                    'birth': 'schema:birthDate',
                    'death': 'schema:deathDate',
                    'weapon': 'tkg-prop:weapon'
                }
            },
            
            'men': {
                'template_names': ['men infobox', 'men', 'edain infobox', 'gondorian infobox', 'rohirrim infobox', 
                                 'northmen infobox', 'numenorean infobox', 'easterling infobox', 'arnorian infobox'],
                'entity_type': 'Character',
                'key_properties': {
                    'name': 'schema:name',
                    'race': 'tkg-prop:race',
                    'culture': 'tkg-prop:culture',
                    'realm': 'tkg-prop:realm',
                    'birth': 'schema:birthDate',
                    'death': 'schema:deathDate',
                    'titles': 'tkg-prop:titles'
                }
            },
            
            'other_beings': {
                'template_names': ['valar infobox', 'maiar infobox', 'ent infobox', 'eagle infobox', 
                                 'dragon infobox', 'avar infobox', 'nandor infobox', 'druadan infobox',
                                 'half-elf infobox'],
                'entity_type': 'Character',
                'key_properties': {
                    'name': 'schema:name',
                    'race': 'tkg-prop:race',
                    'domain': 'tkg-prop:domain',
                    'realm': 'tkg-prop:realm',
                    'titles': 'tkg-prop:titles'
                }
            },
            
            # Location templates
            'location': {
                'template_names': ['location infobox', 'location', 'mountain', 'amonhen', 'mallorn'],
                'entity_type': 'Location',
                'key_properties': {
                    'name': 'schema:name',
                    'type': 'tkg-prop:locationType',
                    'region': 'schema:containedInPlace',
                    'realm': 'tkg-prop:realm',
                    'founded': 'tkg-prop:founded',
                    'destroyed': 'tkg-prop:destroyed',
                    'ruler': 'tkg-prop:ruler',
                    'population': 'schema:population',
                    'inhabitants': 'tkg-prop:inhabitants'
                }
            },
            
            'kingdom': {
                'template_names': ['kingdom'],
                'entity_type': 'Kingdom',
                'key_properties': {
                    'name': 'schema:name',
                    'founded': 'tkg-prop:founded',
                    'destroyed': 'tkg-prop:destroyed',
                    'ruler': 'tkg-prop:ruler',
                    'capital': 'tkg-prop:capital',
                    'language': 'schema:inLanguage'
                }
            },
            
            # Object templates
            'item': {
                'template_names': ['object infobox', 'item', 'plant infobox'],
                'entity_type': 'Item',
                'key_properties': {
                    'name': 'schema:name',
                    'type': 'tkg-prop:itemType',
                    'creator': 'schema:creator',
                    'owner': 'tkg-prop:owner',
                    'material': 'tkg-prop:material',
                    'origin': 'tkg-prop:origin',
                    'destruction': 'tkg-prop:destruction'
                }
            },
            
            # Media and publications
            'book': {
                'template_names': ['book', 'journal', 'letter infobox'],
                'entity_type': 'Book',
                'key_properties': {
                    'name': 'schema:name',
                    'author': 'schema:author',
                    'published': 'schema:datePublished',
                    'publisher': 'schema:publisher',
                    'isbn': 'schema:isbn',
                    'pages': 'schema:numberOfPages',
                    'genre': 'schema:genre'
                }
            },
            
            'audiobook': {
                'template_names': ['audiobook'],
                'entity_type': 'Audiobook',
                'key_properties': {
                    'name': 'schema:name',
                    'author': 'schema:author',
                    'narrator': 'tkg-prop:narrator',
                    'published': 'schema:datePublished',
                    'duration': 'schema:duration',
                    'publisher': 'schema:publisher'
                }
            },
            
            'film': {
                'template_names': ['film infobox', 'adaptation'],
                'entity_type': 'Film',
                'key_properties': {
                    'name': 'schema:name',
                    'director': 'schema:director',
                    'producer': 'schema:producer',
                    'released': 'schema:datePublished',
                    'runtime': 'schema:duration',
                    'cast': 'schema:actor',
                    'budget': 'tkg-prop:budget',
                    'studio': 'schema:productionCompany'
                }
            },
            
            'episode': {
                'template_names': ['episode infobox'],
                'entity_type': 'Episode',
                'key_properties': {
                    'name': 'schema:name',
                    'series': 'schema:partOfSeries',
                    'season': 'tkg-prop:season',
                    'episode': 'tkg-prop:episodeNumber',
                    'aired': 'schema:datePublished',
                    'director': 'schema:director'
                }
            },
            
            'music': {
                'template_names': ['album', 'song', 'poem'],
                'entity_type': 'MusicWork',
                'key_properties': {
                    'name': 'schema:name',
                    'artist': 'schema:byArtist',
                    'composer': 'schema:composer',
                    'released': 'schema:datePublished',
                    'duration': 'schema:duration',
                    'genre': 'schema:genre'
                }
            },
            
            # Games and collectibles
            'game': {
                'template_names': ['video game infobox', 'board game infobox', 'puzzle'],
                'entity_type': 'Game',
                'key_properties': {
                    'name': 'schema:name',
                    'developer': 'schema:creator',
                    'publisher': 'schema:publisher',
                    'released': 'schema:datePublished',
                    'platform': 'schema:gamePlatform',
                    'genre': 'schema:genre'
                }
            },
            
            'collectible': {
                'template_names': ['collectible', 'collectible card'],
                'entity_type': 'Collectible',
                'key_properties': {
                    'name': 'schema:name',
                    'manufacturer': 'schema:manufacturer',
                    'released': 'schema:datePublished',
                    'material': 'schema:material',
                    'scale': 'tkg-prop:scale',
                    'price': 'schema:price'
                }
            },
            
            # Events and battles
            'battle': {
                'template_names': ['battle', 'war'],
                'entity_type': 'Battle',
                'key_properties': {
                    'name': 'schema:name',
                    'date': 'tkg-prop:battleDate',
                    'location': 'schema:location',
                    'result': 'tkg-prop:result',
                    'combatants': 'tkg-prop:combatants',
                    'commanders': 'tkg-prop:commanders'
                }
            },
            
            'event': {
                'template_names': ['events', 'campaign', 'scene', 'chapter'],
                'entity_type': 'Event',
                'key_properties': {
                    'name': 'schema:name',
                    'date': 'schema:startDate',
                    'location': 'schema:location',
                    'participants': 'tkg-prop:participants',
                    'outcome': 'tkg-prop:outcome'
                }
            },
            
            # Organizations and groups
            'organization': {
                'template_names': ['organization infobox', 'company infobox', 'band', 'noble house infobox'],
                'entity_type': 'Organization',
                'key_properties': {
                    'name': 'schema:name',
                    'founded': 'schema:foundingDate',
                    'founder': 'schema:founder',
                    'headquarters': 'schema:location',
                    'members': 'schema:member',
                    'purpose': 'tkg-prop:purpose'
                }
            },
            
            # People (real world)
            'person': {
                'template_names': ['person infobox', 'modernpeople infobox', 'actor', 'artist infobox', 
                                 'author infobox', 'director'],
                'entity_type': 'Person',
                'key_properties': {
                    'name': 'schema:name',
                    'birth': 'schema:birthDate',
                    'death': 'schema:deathDate',
                    'nationality': 'schema:nationality',
                    'occupation': 'schema:hasOccupation',
                    'known_for': 'schema:knowsAbout'
                }
            },
            
            # Publications and media
            'convention': {
                'template_names': ['convention'],
                'entity_type': 'Event',
                'key_properties': {
                    'name': 'schema:name',
                    'date': 'schema:startDate',
                    'location': 'schema:location',
                    'organizer': 'schema:organizer',
                    'attendees': 'tkg-prop:attendees'
                }
            },
            
            'website': {
                'template_names': ['website'],
                'entity_type': 'Website',
                'key_properties': {
                    'name': 'schema:name',
                    'url': 'schema:url',
                    'launched': 'schema:dateCreated',
                    'owner': 'schema:creator',
                    'language': 'schema:inLanguage'
                }
            },
            
            # Special templates
            'race': {
                'template_names': ['race infobox', 'people infobox'],
                'entity_type': 'Race',
                'key_properties': {
                    'name': 'schema:name',
                    'origin': 'tkg-prop:origin',
                    'lifespan': 'tkg-prop:lifespan',
                    'height': 'tkg-prop:height',
                    'language': 'schema:inLanguage',
                    'homeland': 'tkg-prop:homeland'
                }
            },
            
            'other': {
                'template_names': ['other infobox', 'evil infobox', 'seven', 'vtbox', 'user infobox',
                                 'beyondbree', 'mythlore', 'infoboxes'],
                'entity_type': 'Thing',
                'key_properties': {
                    'name': 'schema:name',
                    'type': 'tkg-prop:type',
                    'description': 'schema:description'
                }
            }
        }
    
    def identify_infobox_type(self, template_name: str) -> str:
        """Identify the type of infobox from template name"""
        template_name = template_name.lower().strip()
        
        for infobox_type, config in self.infobox_mappings.items():
            for template in config['template_names']:
                if template in template_name:
                    return infobox_type
        
        return 'unknown'
    
    def parse_infobox_by_type(self, infobox_data: Dict, infobox_type: str, page_title: str) -> Dict:
        """Parse infobox data based on its type"""
        if infobox_type not in self.infobox_mappings:
            return self._parse_generic_infobox(infobox_data, page_title)
        
        config = self.infobox_mappings[infobox_type]
        
        parsed_data = {
            'page_title': page_title,
            'entity_type': config['entity_type'],
            'infobox_type': infobox_type,
            'properties': {}
        }
        
        # Map infobox parameters to RDF properties
        for param, value in infobox_data.get('parameters', {}).items():
            param_clean = param.lower().strip()
            
            # Find matching property mapping
            rdf_property = None
            for key, prop in config['key_properties'].items():
                if key in param_clean or param_clean in key:
                    rdf_property = prop
                    break
            
            if rdf_property:
                parsed_data['properties'][rdf_property] = self._clean_value(value)
            else:
                # Store unmapped properties with custom namespace
                parsed_data['properties'][f'tkg-prop:{param_clean}'] = self._clean_value(value)
        
        return parsed_data
    
    def _parse_generic_infobox(self, infobox_data: Dict, page_title: str) -> Dict:
        """Parse unknown infobox types generically"""
        parsed_data = {
            'page_title': page_title,
            'entity_type': 'Thing',  # Default to schema:Thing
            'infobox_type': 'generic',
            'properties': {}
        }
        
        for param, value in infobox_data.get('parameters', {}).items():
            param_clean = param.lower().strip().replace(' ', '_')
            parsed_data['properties'][f'tkg-prop:{param_clean}'] = self._clean_value(value)
        
        return parsed_data
    
    def _clean_value(self, value: str) -> str:
        """Clean and normalize infobox values"""
        if not value:
            return ""
        
        # Remove wiki markup
        value = re.sub(r'\[\[([^|\]]+)\|?[^\]]*\]\]', r'\1', value)  # [[link|text]] -> link
        value = re.sub(r'\{\{[^}]+\}\}', '', value)  # Remove templates
        value = re.sub(r'<[^>]+>', '', value)  # Remove HTML tags
        value = re.sub(r"'''?([^']+)'''?", r'\1', value)  # Remove bold/italic
        
        # Clean up whitespace
        value = ' '.join(value.split())
        
        return value.strip()
    
    def get_supported_types(self) -> List[str]:
        """Get list of supported infobox types"""
        return list(self.infobox_mappings.keys())
    
    def get_type_statistics(self, parsed_infoboxes: List[Dict]) -> Dict:
        """Get statistics about parsed infobox types"""
        stats = {}
        for infobox in parsed_infoboxes:
            infobox_type = infobox.get('infobox_type', 'unknown')
            stats[infobox_type] = stats.get(infobox_type, 0) + 1
        
        return stats

def main():
    """Test the multiple infobox parser"""
    parser = MultipleInfoboxParser()
    
    print("Supported infobox types:")
    for infobox_type in parser.get_supported_types():
        print(f"  - {infobox_type}")
    
    # Test character infobox
    test_character = {
        'template': 'infobox character',
        'parameters': {
            'name': 'Aragorn',
            'race': 'Man',
            'gender': 'Male',
            'birth': 'TA 2931',
            'death': 'FO 120'
        }
    }
    
    result = parser.parse_infobox_by_type(test_character, 'character', 'Aragorn')
    print(f"\nTest character parsing:")
    print(f"Entity type: {result['entity_type']}")
    print(f"Properties: {result['properties']}")

if __name__ == '__main__':
    main()