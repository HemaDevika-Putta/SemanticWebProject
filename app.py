"""
Tolkien Gateway Knowledge Graph Builder
A comprehensive Semantic Web project that extracts data from Tolkien Gateway wiki
and creates a Knowledge Graph with SPARQL endpoint and Linked Data interface.
"""

import os
import json
from pathlib import Path
from typing import List, Dict
from datetime import datetime
from scrapers.wiki_client import TolkienGatewayClient
from scrapers.infobox_parser import InfoboxParser
from transformers.rdf_generator import RDFGenerator

class TolkienKGBuilder:
    """Main class for building the Tolkien Knowledge Graph"""
    
    def __init__(self, output_dir: str = "data"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.wiki_client = TolkienGatewayClient()
        self.parser = InfoboxParser()
        self.rdf_generator = RDFGenerator()
        
        self.processed_pages = 0
        self.failed_pages = 0
        self.total_infoboxes = 0
    
    def extract_sample_data(self, limit: int = 20):
        """Extract data from a limited number of important pages"""
        print(f"Extracting data from {limit} pages...")
        
        important_pages = [
            "Elrond", "Gandalf", "Aragorn", "Legolas", "Gimli", 
            "Frodo", "Sam", "Merry", "Pippin", "Boromir",
            "Arwen", "Galadriel", "Saruman", "Sauron", "Bilbo",
            "Thorin", "Dain", "Balin", "Gloin", "Oin"
        ]
        
        for i, page_title in enumerate(important_pages[:limit]):
            print(f"Processing ({i+1}/{limit}): {page_title}")
            self._process_page(page_title)
        
        self._save_results()
        print(f"Extraction complete! Processed {self.processed_pages} pages")
    
    def extract_third_age_characters(self, limit: int = None):
        """Extract all Third Age characters from the category"""
        print("Extracting Third Age characters...")
        
        # Get category members using MediaWiki API
        category_members = self._get_category_members("Third Age characters", limit)
        
        print(f"Found {len(category_members)} Third Age characters")
        
        for i, page_title in enumerate(category_members):
            print(f"Processing Third Age character ({i+1}/{len(category_members)}): {page_title}")
            self._process_page(page_title)
        
        self._save_results("third_age_characters.ttl")
        print(f"Third Age extraction complete! Processed {self.processed_pages} pages")
    
    def extract_all_pages(self, limit: int = None):
        """Extract all pages from the wiki using list=allpages"""
        print("Starting full wiki extraction...")
        
        page_count = 0
        for page_info in self.wiki_client.list_all_pages():
            if limit and page_count >= limit:
                break
                
            page_title = page_info.get('title', '')
            if not page_title:
                continue
                
            print(f"Processing page ({page_count+1}): {page_title}")
            
            # Add page/entity distinction (DBpedia style)
            self._add_page_entity_distinction(page_title)
            
            # Process the page content
            self._process_page(page_title)
            
            page_count += 1
            
            # Progress update every 50 pages
            if page_count % 50 == 0:
                print(f"Progress: {page_count} pages processed, {len(self.rdf_generator.graph)} triples generated")
        
        self._save_results("complete_tolkien_kg.ttl")
        print(f"Full extraction complete! Processed {self.processed_pages} pages, {self.failed_pages} failed")
    
    def _get_category_members(self, category_name: str, limit: int = None) -> list:
        """Get all members of a category using MediaWiki API"""
        members = []
        
        params = {
            'action': 'query',
            'list': 'categorymembers',
            'cmtitle': f'Category:{category_name}',
            'cmlimit': 500,
            'cmtype': 'page'
        }
        
        while True:
            try:
                data = self.wiki_client._make_request(params)
                
                if 'query' in data and 'categorymembers' in data['query']:
                    for member in data['query']['categorymembers']:
                        members.append(member['title'])
                        if limit and len(members) >= limit:
                            return members
                
                if 'continue' in data:
                    params.update(data['continue'])
                else:
                    break
                    
            except Exception as e:
                print(f"Error getting category members: {e}")
                break
        
        return members
    
    def _add_page_entity_distinction(self, page_title: str):
        """Add DBpedia-style page/entity distinction"""
        from rdflib.namespace import RDF, RDFS
        from utils.namespaces import SCHEMA
        
        entity_uri = self.rdf_generator.create_entity_uri(page_title)
        page_uri = self.rdf_generator.create_page_uri(page_title)
        
        # Add the distinction triples
        self.rdf_generator.graph.add((page_uri, SCHEMA.about, entity_uri))
        self.rdf_generator.graph.add((entity_uri, SCHEMA.mainEntityOfPage, page_uri))
    
    def _process_page(self, page_title: str):
        """Process a single wiki page"""
        try:
            # Get page content with additional properties
            content = self.wiki_client.get_page_content_extended(page_title)
            if not content or 'wikitext' not in content:
                print(f"  No content found for: {page_title}")
                self.failed_pages += 1
                return
            
            # Parse infoboxes
            infoboxes = self.parser.parse_wikitext(content['wikitext'], page_title)
            
            if infoboxes:
                print(f"  Found {len(infoboxes)} infobox(es)")
                for infobox in infoboxes:
                    self.rdf_generator.add_infobox_triples(infobox)
                    self.total_infoboxes += 1
            
            # Add page metadata with categories and links if available
            categories = content.get('categories', [])
            links = content.get('links', [])
            external_links = content.get('externallinks', [])
            
            # Process categories - handle dict format
            category_names = []
            for cat in categories:
                if isinstance(cat, dict):
                    cat_name = cat.get('*', '')
                    if cat_name:
                        category_names.append(cat_name)
                elif isinstance(cat, str):
                    category_names.append(cat)
            
            # Process links - handle dict format  
            link_names = []
            for link in links:
                if isinstance(link, dict):
                    link_name = link.get('*', '')
                    if link_name:
                        link_names.append(link_name)
                elif isinstance(link, str):
                    link_names.append(link)
            
            self.rdf_generator.add_page_metadata(page_title, category_names, link_names)
            
            # Process external links for Wikipedia alignments
            self._process_external_links(page_title, external_links)
            
            self.processed_pages += 1
            
        except Exception as e:
            print(f"  Error processing {page_title}: {e}")
            self.failed_pages += 1
    
    def _process_external_links(self, page_title: str, external_links: list):
        """Process external links to find Wikipedia alignments"""
        from rdflib import URIRef
        from rdflib.namespace import OWL
        from utils.namespaces import get_namespace_bindings
        
        entity_uri = self.rdf_generator.create_entity_uri(page_title)
        
        # Get FOAF namespace
        namespaces = get_namespace_bindings()
        FOAF = namespaces.get('foaf')
        
        if not external_links:
            return
        
        for link_item in external_links:
            # Handle different formats of external links
            if isinstance(link_item, dict):
                link = link_item.get('*', '')
            elif isinstance(link_item, str):
                link = link_item
            else:
                continue
            
            if not link or not isinstance(link, str):
                continue
                
            if 'wikipedia.org/wiki/' in link:
                try:
                    # Extract Wikipedia page name
                    wiki_page = link.split('/wiki/')[-1]
                    dbpedia_uri = f"http://dbpedia.org/resource/{wiki_page}"
                    
                    # Add owl:sameAs alignment
                    self.rdf_generator.graph.add((entity_uri, OWL.sameAs, URIRef(dbpedia_uri)))
                    
                    # Add foaf:isPrimaryTopicOf
                    if FOAF:
                        self.rdf_generator.graph.add((entity_uri, FOAF.isPrimaryTopicOf, URIRef(link)))
                        
                except Exception as e:
                    print(f"    Warning: Could not process Wikipedia link {link}: {e}")
    
    def extract_comprehensive_data(self, target_triples: int = 100000):
        """Extract comprehensive data to reach target triple count"""
        print(f"EXTRACTING COMPREHENSIVE DATA - TARGET: {target_triples:,} TRIPLES")
        print("=" * 70)
        
        # Use the enhanced RDF generator
        output_file = self.rdf_generator.generate_comprehensive_kg(target_triples)
        
        final_stats = {
            'target_triples': target_triples,
            'actual_triples': len(self.rdf_generator.graph),
            'processed_pages': self.processed_pages,
            'failed_pages': self.failed_pages,
            'total_infoboxes': self.total_infoboxes,
            'completion_time': datetime.now().isoformat()
        }
        
        # Save comprehensive stats
        stats_file = self.output_dir / "comprehensive_extraction_stats.json"
        with open(stats_file, 'w') as f:
            json.dump(final_stats, f, indent=2)
        
        print(f"\nFINAL STATISTICS:")
        print(f"   Target triples: {target_triples:,}")
        print(f"   Actual triples: {final_stats['actual_triples']:,}")
        print(f"   Success rate: {(final_stats['actual_triples']/target_triples)*100:.1f}%")
        print(f"   Output file: {output_file}")
        print(f"   Stats file: {stats_file}")
        
    def update_ontology_to_tolkien(self):
        """Update existing data to use Tolkien ontology"""
        print("UPDATING TO TOLKIEN ONTOLOGY")
        print("=" * 40)
        
        # Use the RDF generator's update method
        result = self.rdf_generator.update_existing_ontology()
        
        if result:
            print("Successfully updated ontology!")
            print("All schema:Thing entities now use tkg-onto:Entity")
            print("Links will no longer redirect to schema.org")
        else:
            print("Failed to update ontology")
        
        return result
    
    def _save_results(self, filename: str = "tolkien_kg.ttl"):
        """Save the RDF graph to file"""
        output_file = self.output_dir / filename
        self.rdf_generator.save_to_file(str(output_file))
        
        stats = {
            'processed_pages': self.processed_pages,
            'failed_pages': self.failed_pages,
            'total_infoboxes': self.total_infoboxes,
            'total_triples': len(self.rdf_generator.graph)
        }
        
        stats_file = self.output_dir / f"stats_{filename.replace('.ttl', '.json')}"
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)
        
        print(f"Saved {len(self.rdf_generator.graph)} triples to {output_file}")
        print(f"Statistics: {stats}")

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Build Tolkien Gateway Knowledge Graph')
    parser.add_argument('--mode', choices=['sample', 'characters', 'all', 'comprehensive', 'update-ontology'], 
                       default='comprehensive', help='Extraction mode')
    parser.add_argument('--limit', type=int, default=20, help='Number of pages to extract (for sample mode)')
    parser.add_argument('--target', type=int, default=100000, help='Target number of triples (for comprehensive mode)')
    parser.add_argument('--output', default='data', help='Output directory')
    
    args = parser.parse_args()
    
    builder = TolkienKGBuilder(args.output)
    
    if args.mode == 'sample':
        builder.extract_sample_data(args.limit)
    elif args.mode == 'characters':
        builder.extract_third_age_characters(args.limit)
    elif args.mode == 'all':
        builder.extract_all_pages(args.limit)
    elif args.mode == 'comprehensive':
        builder.extract_comprehensive_data(args.target)
    elif args.mode == 'update-ontology':
        builder.update_ontology_to_tolkien()

if __name__ == '__main__':
    main()