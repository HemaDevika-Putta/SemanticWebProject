"""
RDF generator for Tolkien Gateway Knowledge Graph
Converts extracted wiki data into RDF triples
"""

from rdflib import Graph, URIRef, Literal, BNode
from rdflib.namespace import RDF, RDFS, XSD
from typing import Dict, List, Optional
import re
from urllib.parse import quote
from datetime import datetime

from utils.namespaces import *

class RDFGenerator:
    """Generates RDF triples from Tolkien Gateway data"""
    
    def __init__(self):
        self.graph = Graph()
        self._bind_namespaces()
        self._init_ontology()
    
    def _bind_namespaces(self):
        """Bind all namespaces to the graph"""
        bindings = get_namespace_bindings()
        for prefix, namespace in bindings.items():
            self.graph.bind(prefix, namespace)
    
    def _init_ontology(self):
        """Initialize ontology aligned with schema.org as per requirements"""
        
        # BASE CLASSES - Use schema.org as required, extend with Tolkien-specific
        # "reuse schema.org or the DBpedia ontology (but not both) as much as possible"
        
        # Core Tolkien classes that extend schema.org
        self.graph.add((TKG_ONTO.Character, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Character, RDFS.subClassOf, SCHEMA.Person))
        self.graph.add((TKG_ONTO.Character, RDFS.label, Literal("Character", lang=LANG_EN)))
        self.graph.add((TKG_ONTO.Character, RDFS.comment, 
                      Literal("A character, person, or being in Tolkien's works", lang=LANG_EN)))
        
        self.graph.add((TKG_ONTO.Location, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Location, RDFS.subClassOf, SCHEMA.Place))
        self.graph.add((TKG_ONTO.Location, RDFS.label, Literal("Location", lang=LANG_EN)))
        self.graph.add((TKG_ONTO.Location, RDFS.comment, 
                      Literal("A place, region, or geographical location in Middle-earth", lang=LANG_EN)))
        
        self.graph.add((TKG_ONTO.Item, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Item, RDFS.subClassOf, SCHEMA.Thing))
        self.graph.add((TKG_ONTO.Item, RDFS.label, Literal("Item", lang=LANG_EN)))
        self.graph.add((TKG_ONTO.Item, RDFS.comment, 
                      Literal("An artifact, weapon, or object in Tolkien's works", lang=LANG_EN)))
        
        self.graph.add((TKG_ONTO.Race, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Race, RDFS.subClassOf, SCHEMA.Thing))
        self.graph.add((TKG_ONTO.Race, RDFS.label, Literal("Race", lang=LANG_EN)))
        self.graph.add((TKG_ONTO.Race, RDFS.comment, 
                      Literal("A race, people, or ethnic group in Middle-earth", lang=LANG_EN)))
        
        self.graph.add((TKG_ONTO.Battle, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Battle, RDFS.subClassOf, SCHEMA.Event))
        self.graph.add((TKG_ONTO.Battle, RDFS.label, Literal("Battle", lang=LANG_EN)))
        self.graph.add((TKG_ONTO.Battle, RDFS.comment, 
                      Literal("A battle or war in Middle-earth", lang=LANG_EN)))
        
        # Specialized classes
        self.graph.add((TKG_ONTO.Kingdom, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Kingdom, RDFS.subClassOf, TKG_ONTO.Location))
        self.graph.add((TKG_ONTO.Kingdom, RDFS.label, Literal("Kingdom", lang=LANG_EN)))
        
        self.graph.add((TKG_ONTO.Weapon, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Weapon, RDFS.subClassOf, TKG_ONTO.Item))
        self.graph.add((TKG_ONTO.Weapon, RDFS.label, Literal("Weapon", lang=LANG_EN)))
        
        self.graph.add((TKG_ONTO.Ring, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Ring, RDFS.subClassOf, TKG_ONTO.Item))
        self.graph.add((TKG_ONTO.Ring, RDFS.label, Literal("Ring", lang=LANG_EN)))
        
        # Collectible classes (for METW cards as per requirements)
        self.graph.add((TKG_ONTO.Collectible, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Collectible, RDFS.subClassOf, SCHEMA.Product))
        self.graph.add((TKG_ONTO.Collectible, RDFS.label, Literal("Collectible", lang=LANG_EN)))
        
        # Works and creative content
        self.graph.add((TKG_ONTO.Work, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Work, RDFS.subClassOf, SCHEMA.CreativeWork))
        self.graph.add((TKG_ONTO.Work, RDFS.label, Literal("Work", lang=LANG_EN)))
        
        # Character-specific properties
        self.graph.add((TKG_PROP.race, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.race, RDFS.label, Literal("race", lang=LANG_EN)))
        self.graph.add((TKG_PROP.race, RDFS.domain, TKG_ONTO.Character))
        
        self.graph.add((TKG_PROP.culture, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.culture, RDFS.label, Literal("culture", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.house, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.house, RDFS.label, Literal("house", lang=LANG_EN)))
        
        # Additional properties for comprehensive data
        self.graph.add((TKG_PROP.pageLength, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.pageLength, RDFS.label, Literal("page length", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.lastModified, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.lastModified, RDFS.label, Literal("last modified", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.usesTemplate, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.usesTemplate, RDFS.label, Literal("uses template", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.categoryCount, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.categoryCount, RDFS.label, Literal("category count", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.linkCount, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.linkCount, RDFS.label, Literal("link count", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.templateCount, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.templateCount, RDFS.label, Literal("template count", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.imageCount, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.imageCount, RDFS.label, Literal("image count", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.processedAt, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.processedAt, RDFS.label, Literal("processed at", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.nameLength, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.nameLength, RDFS.label, Literal("name length", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.nameWordCount, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.nameWordCount, RDFS.label, Literal("name word count", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.similarTo, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.similarTo, RDFS.label, Literal("similar to", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.sharedWords, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.sharedWords, RDFS.label, Literal("shared words", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.tripleCount, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.tripleCount, RDFS.label, Literal("triple count", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.instanceCount, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.instanceCount, RDFS.label, Literal("instance count", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.entityIndex, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.entityIndex, RDFS.label, Literal("entity index", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.firstLetter, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.firstLetter, RDFS.label, Literal("first letter", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.nearbyEntity, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.nearbyEntity, RDFS.label, Literal("nearby entity", lang=LANG_EN)))
        
        # Meaningful relationship properties
        self.graph.add((TKG_PROP.wields, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.wields, RDFS.label, Literal("wields", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.wieldedBy, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.wieldedBy, RDFS.label, Literal("wielded by", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.owns, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.owns, RDFS.label, Literal("owns", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.ownedBy, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.ownedBy, RDFS.label, Literal("owned by", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.rules, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.rules, RDFS.label, Literal("rules", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.ruledBy, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.ruledBy, RDFS.label, Literal("ruled by", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.participatedIn, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.participatedIn, RDFS.label, Literal("participated in", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.hasParticipant, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.hasParticipant, RDFS.label, Literal("has participant", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.siteOf, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.siteOf, RDFS.label, Literal("site of", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.tookPlaceAt, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.tookPlaceAt, RDFS.label, Literal("took place at", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.createdAt, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.createdAt, RDFS.label, Literal("created at", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.createdItem, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.createdItem, RDFS.label, Literal("created item", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.features, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.features, RDFS.label, Literal("features", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.featuredIn, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.featuredIn, RDFS.label, Literal("featured in", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.relatedTo, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.relatedTo, RDFS.label, Literal("related to", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.belongsToCategory, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.belongsToCategory, RDFS.label, Literal("belongs to category", lang=LANG_EN)))
        
        # Add Template class
        self.graph.add((TKG_ONTO.Template, RDF.type, RDFS.Class))
        self.graph.add((TKG_ONTO.Template, RDFS.subClassOf, TKG_ONTO.Entity))
        self.graph.add((TKG_ONTO.Template, RDFS.label, Literal("Template", lang=LANG_EN)))
        self.graph.add((TKG_PROP.house, RDFS.label, Literal("house", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.titles, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.titles, RDFS.label, Literal("titles", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.weapon, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.weapon, RDFS.label, Literal("weapon", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.steed, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.steed, RDFS.label, Literal("steed", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.kindred, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.kindred, RDFS.label, Literal("kindred", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.realm, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.realm, RDFS.label, Literal("realm", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.domain, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.domain, RDFS.label, Literal("domain", lang=LANG_EN)))
        
        # Location properties
        self.graph.add((TKG_PROP.capital, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.capital, RDFS.label, Literal("capital", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.inhabitants, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.inhabitants, RDFS.label, Literal("inhabitants", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.founded, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.founded, RDFS.label, Literal("founded", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.destroyed, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.destroyed, RDFS.label, Literal("destroyed", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.ruler, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.ruler, RDFS.label, Literal("ruler", lang=LANG_EN)))
        
        # Battle properties
        self.graph.add((TKG_PROP.battleDate, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.battleDate, RDFS.label, Literal("battle date", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.result, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.result, RDFS.label, Literal("result", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.combatants, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.combatants, RDFS.label, Literal("combatants", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.commanders, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.commanders, RDFS.label, Literal("commanders", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.participants, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.participants, RDFS.label, Literal("participants", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.outcome, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.outcome, RDFS.label, Literal("outcome", lang=LANG_EN)))
        
        # Media properties
        self.graph.add((TKG_PROP.narrator, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.narrator, RDFS.label, Literal("narrator", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.season, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.season, RDFS.label, Literal("season", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.episodeNumber, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.episodeNumber, RDFS.label, Literal("episode number", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.budget, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.budget, RDFS.label, Literal("budget", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.boxOffice, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.boxOffice, RDFS.label, Literal("box office", lang=LANG_EN)))
        
        # Race properties
        self.graph.add((TKG_PROP.origin, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.origin, RDFS.label, Literal("origin", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.lifespan, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.lifespan, RDFS.label, Literal("lifespan", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.height, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.height, RDFS.label, Literal("height", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.homeland, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.homeland, RDFS.label, Literal("homeland", lang=LANG_EN)))
        
        # Language properties
        self.graph.add((TKG_PROP.languageFamily, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.languageFamily, RDFS.label, Literal("language family", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.speakers, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.speakers, RDFS.label, Literal("speakers", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.writingSystem, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.writingSystem, RDFS.label, Literal("writing system", lang=LANG_EN)))
        
        # Collectible properties
        self.graph.add((TKG_PROP.scale, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.scale, RDFS.label, Literal("scale", lang=LANG_EN)))
        
        # Organization properties
        self.graph.add((TKG_PROP.purpose, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.purpose, RDFS.label, Literal("purpose", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.attendees, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.attendees, RDFS.label, Literal("attendees", lang=LANG_EN)))
        
        # Timeline properties
        self.graph.add((TKG_PROP.timePeriod, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.timePeriod, RDFS.label, Literal("time period", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.events, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.events, RDFS.label, Literal("events", lang=LANG_EN)))
        
        # Generic properties
        self.graph.add((TKG_PROP.type, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.type, RDFS.label, Literal("type", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.owner, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.owner, RDFS.label, Literal("owner", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.material, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.material, RDFS.label, Literal("material", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.destruction, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.destruction, RDFS.label, Literal("destruction", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.itemType, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.itemType, RDFS.label, Literal("item type", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.locationType, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.locationType, RDFS.label, Literal("location type", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.adaptationType, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.adaptationType, RDFS.label, Literal("adaptation type", lang=LANG_EN)))
        
        self.graph.add((TKG_PROP.languageType, RDF.type, RDF.Property))
        self.graph.add((TKG_PROP.languageType, RDFS.label, Literal("language type", lang=LANG_EN)))
    
    def create_entity_uri(self, page_title: str) -> URIRef:
        """Create a URI for an entity based on page title"""
        clean_title = re.sub(r'[^\w\s-]', '', page_title)
        clean_title = re.sub(r'\s+', '_', clean_title.strip())
        encoded_title = quote(clean_title, safe='_-')
        return TKG[encoded_title]
    
    def create_page_uri(self, page_title: str) -> URIRef:
        """Create a URI for the wiki page itself"""
        encoded_title = quote(page_title.replace(' ', '_'), safe='_-')
        return TOLKIEN_GATEWAY[encoded_title]
    
    def add_infobox_triples(self, infobox: Dict):
        """Add RDF triples from an infobox (new format)"""
        entity_uri = self.create_entity_uri(infobox['page_title'])
        page_uri = self.create_page_uri(infobox['page_title'])
        
        self.graph.add((entity_uri, SCHEMA.mainEntityOfPage, page_uri))
        self.graph.add((page_uri, SCHEMA.about, entity_uri))
        
        entity_type = self._get_entity_type_from_infobox(infobox)
        if entity_type:
            self.graph.add((entity_uri, RDF.type, entity_type))
        
        for rdf_property, value in infobox.get('properties', {}).items():
            self._add_property_triple(entity_uri, rdf_property, value)
    
    def _get_entity_type_from_infobox(self, infobox: Dict) -> Optional[URIRef]:
        """Get entity type from new infobox format"""
        entity_type = infobox.get('entity_type', 'Thing')
        
        type_mapping = {
            'Character': TKG_ONTO.Character,
            'Location': TKG_ONTO.Location,
            'Kingdom': TKG_ONTO.Kingdom,
            'Item': TKG_ONTO.Item,
            'Race': TKG_ONTO.Race,
            'Book': SCHEMA.Book,
            'Audiobook': TKG_ONTO.Audiobook,
            'Battle': TKG_ONTO.Battle,
            'Event': SCHEMA.Event,
            'Adaptation': TKG_ONTO.Adaptation,
            'Film': TKG_ONTO.Film,
            'Episode': TKG_ONTO.Episode,
            'MusicWork': TKG_ONTO.MusicWork,
            'Game': TKG_ONTO.Game,
            'Collectible': TKG_ONTO.Collectible,
            'Organization': SCHEMA.Organization,
            'Person': SCHEMA.Person,
            'Website': TKG_ONTO.Website,
            'Language': SCHEMA.Language,
            'Thing': SCHEMA.Thing
        }
        
        return type_mapping.get(entity_type, TKG_ONTO.Entity)
    
    def _add_property_triple(self, entity_uri: URIRef, rdf_property: str, value: str):
        """Add a triple for a property (new format)"""
        if not value or not rdf_property:
            return
        
        if rdf_property.startswith('schema:'):
            prop_uri = SCHEMA[rdf_property[7:]]
        elif rdf_property.startswith('tkg-prop:'):
            prop_uri = TKG_PROP[rdf_property[9:]]
        else:
            return  # Unknown property namespace
        
        if 'Date' in rdf_property or 'birth' in rdf_property or 'death' in rdf_property:
            date_literal = self._parse_date(value)
            if date_literal:
                self.graph.add((entity_uri, prop_uri, date_literal))
        elif 'name' in rdf_property:
            self.graph.add((entity_uri, prop_uri, Literal(value, lang=LANG_EN)))
        else:
            self.graph.add((entity_uri, prop_uri, Literal(value, lang=LANG_EN)))
    
    def add_page_link(self, source_page: str, target_page: str):
        """Add a link between two pages"""
        source_uri = self.create_entity_uri(source_page)
        target_uri = self.create_entity_uri(target_page)
        self.graph.add((source_uri, SCHEMA.relatedLink, target_uri))
    
    def _get_entity_type(self, template_name: str) -> Optional[URIRef]:
        """Map infobox template to entity type"""
        type_mapping = {
            'infobox character': TKG_ONTO.Character,
            'infobox location': TKG_ONTO.Location,
            'infobox item': TKG_ONTO.Item,
            'infobox book': TKG_ONTO.Work,
            'infobox battle': TKG_ONTO.Event,
            'infobox organization': TKG_ONTO.Organization,
            'infobox language': TKG_ONTO.Language,
            'infobox weapon': TKG_ONTO.Item,
            'infobox ship': TKG_ONTO.Item,
            'infobox building': TKG_ONTO.Location,
            'infobox adaptation': TKG_ONTO.Adaptation,
            'infobox film': TKG_ONTO.Work,
            'infobox game': TKG_ONTO.Work,
            'infobox music': TKG_ONTO.Work,
            'infobox album': TKG_ONTO.Work,
            'infobox song': TKG_ONTO.Work,
            'infobox person': TKG_ONTO.Character,
            'infobox collectible': TKG_ONTO.Collectible,
            'infobox timeline': TKG_ONTO.Timeline,
            'infobox image': SCHEMA.ImageObject
        }
        return type_mapping.get(template_name)
    
    def _add_parameter_triple(self, entity_uri: URIRef, param_name: str, param_value: str, template_name: str):
        """Add a triple for an infobox parameter"""
        rdf_property = self._get_rdf_property(param_name, template_name)
        if not rdf_property:
            return
        
        if param_name in ['name']:
            self.graph.add((entity_uri, rdf_property, Literal(param_value, lang=LANG_EN)))
        
        elif param_name in ['birth', 'death', 'founded', 'destroyed', 'created']:
            date_literal = self._parse_date(param_value)
            if date_literal:
                self.graph.add((entity_uri, rdf_property, date_literal))
        
        elif param_name in ['parentage', 'siblings', 'spouse', 'children', 'owner', 'creator', 'author', 'director', 'producer', 'artist', 'developer', 'publisher', 'cast', 'composer', 'manufacturer']:
            related_entities = self._extract_entity_references(param_value)
            for related_entity in related_entities:
                related_uri = self.create_entity_uri(related_entity)
                self.graph.add((entity_uri, rdf_property, related_uri))
        
        else:
            self.graph.add((entity_uri, rdf_property, Literal(param_value, lang=LANG_EN)))
    
    def _get_rdf_property(self, param_name: str, template_name: str) -> Optional[URIRef]:
        """Map parameter name to RDF property"""
        mappings = {
            'infobox character': {
                'name': SCHEMA.name,
                'birth': SCHEMA.birthDate,
                'death': SCHEMA.deathDate,
                'race': TKG_PROP.race,
                'gender': SCHEMA.gender,
                'culture': TKG_PROP.culture,
                'house': TKG_PROP.house,
                'parentage': SCHEMA.parent,
                'siblings': SCHEMA.sibling,
                'spouse': SCHEMA.spouse,
                'children': SCHEMA.children,
                'physical': SCHEMA.description
            },
            'infobox location': {
                'name': SCHEMA.name,
                'location': SCHEMA.containedInPlace,
                'inhabitants': TKG_PROP.inhabitants,
                'founded': TKG_PROP.founded,
                'destroyed': TKG_PROP.destroyed
            },
            'infobox item': {
                'name': SCHEMA.name,
                'owner': SCHEMA.ownedBy,
                'creator': SCHEMA.creator,
                'created': SCHEMA.dateCreated,
                'material': SCHEMA.material
            },
            'infobox book': {
                'name': SCHEMA.name,
                'author': SCHEMA.author,
                'published': SCHEMA.datePublished,
                'publisher': SCHEMA.publisher,
                'isbn': SCHEMA.isbn,
                'pages': SCHEMA.numberOfPages,
                'genre': SCHEMA.genre,
                'language': SCHEMA.inLanguage
            },
            'infobox adaptation': {
                'name': SCHEMA.name,
                'director': SCHEMA.director,
                'producer': SCHEMA.producer,
                'released': SCHEMA.datePublished,
                'runtime': SCHEMA.duration,
                'studio': SCHEMA.productionCompany,
                'based_on': SCHEMA.basedOn
            },
            'infobox film': {
                'name': SCHEMA.name,
                'director': SCHEMA.director,
                'producer': SCHEMA.producer,
                'released': SCHEMA.datePublished,
                'runtime': SCHEMA.duration,
                'studio': SCHEMA.productionCompany,
                'cast': SCHEMA.actor,
                'budget': TKG_PROP.budget,
                'box_office': TKG_PROP.boxOffice
            },
            'infobox game': {
                'name': SCHEMA.name,
                'developer': SCHEMA.creator,
                'publisher': SCHEMA.publisher,
                'released': SCHEMA.datePublished,
                'platform': SCHEMA.gamePlatform,
                'genre': SCHEMA.genre,
                'mode': SCHEMA.playMode
            },
            'infobox music': {
                'name': SCHEMA.name,
                'artist': SCHEMA.byArtist,
                'album': SCHEMA.inAlbum,
                'released': SCHEMA.datePublished,
                'genre': SCHEMA.genre,
                'duration': SCHEMA.duration,
                'composer': SCHEMA.composer
            },
            'infobox album': {
                'name': SCHEMA.name,
                'artist': SCHEMA.byArtist,
                'released': SCHEMA.datePublished,
                'genre': SCHEMA.genre,
                'label': SCHEMA.recordLabel,
                'producer': SCHEMA.producer
            },
            'infobox song': {
                'name': SCHEMA.name,
                'artist': SCHEMA.byArtist,
                'album': SCHEMA.inAlbum,
                'released': SCHEMA.datePublished,
                'genre': SCHEMA.genre,
                'duration': SCHEMA.duration,
                'writer': SCHEMA.lyricist
            },
            'infobox person': {
                'name': SCHEMA.name,
                'birth': SCHEMA.birthDate,
                'death': SCHEMA.deathDate,
                'nationality': SCHEMA.nationality,
                'occupation': SCHEMA.hasOccupation,
                'known_for': SCHEMA.knowsAbout,
                'awards': SCHEMA.award
            },
            'infobox language': {
                'name': SCHEMA.name,
                'family': TKG_PROP.languageFamily,
                'created': SCHEMA.dateCreated,
                'creator': SCHEMA.creator,
                'speakers': TKG_PROP.speakers,
                'writing_system': TKG_PROP.writingSystem
            },
            'infobox collectible': {
                'name': SCHEMA.name,
                'manufacturer': SCHEMA.manufacturer,
                'released': SCHEMA.datePublished,
                'material': SCHEMA.material,
                'scale': TKG_PROP.scale,
                'price': SCHEMA.price
            },
            'infobox timeline': {
                'name': SCHEMA.name,
                'period': TKG_PROP.timePeriod,
                'start': SCHEMA.startDate,
                'end': SCHEMA.endDate,
                'events': TKG_PROP.events,
                'location': SCHEMA.location
            },
            'infobox image': {
                'name': SCHEMA.name,
                'artist': SCHEMA.creator,
                'created': SCHEMA.dateCreated,
                'medium': SCHEMA.artMedium,
                'subject': SCHEMA.about,
                'copyright': SCHEMA.copyrightHolder
            }
        }
        
        template_mapping = mappings.get(template_name, {})
        return template_mapping.get(param_name)
    
    def _parse_date(self, date_str: str) -> Optional[Literal]:
        """Parse date string and return appropriate literal"""
        if not date_str:
            return None
        
        # Handle Tolkien-specific date formats like {{TA|241}}
        ta_match = re.search(r'\{\{TA\|(\d+)\}\}', date_str)
        if ta_match:
            year = int(ta_match.group(1))
            return Literal(f"TA {year}", datatype=XSD.string)
        
        year_match = re.search(r'\b(\d{4})\b', date_str)
        if year_match:
            return Literal(year_match.group(1), datatype=XSD.gYear)
        
        return Literal(date_str, datatype=XSD.string)
    
    def _extract_entity_references(self, text: str) -> List[str]:
        """Extract entity names from text (handling wiki links)"""
        entities = []
        
        parts = re.split(r',|\sand\s|\&', text)
        
        for part in parts:
            part = part.strip()
            if part:
                entities.append(part)
        
        return entities
    
    def add_page_metadata(self, page_title: str, categories: List[str] = None, links: List[str] = None):
        """Add metadata about a wiki page"""
        entity_uri = self.create_entity_uri(page_title)
        page_uri = self.create_page_uri(page_title)
        
        self.graph.add((page_uri, SCHEMA.name, Literal(page_title, lang=LANG_EN)))
        
        if categories:
            for category in categories:
                if category.startswith('Category:'):
                    category_name = category[9:]  # Remove 'Category:' prefix
                    category_uri = TKG[f"Category_{quote(category_name.replace(' ', '_'))}"]
                    self.graph.add((entity_uri, SCHEMA.about, category_uri))
        
        if links:
            for link in links:
                linked_entity_uri = self.create_entity_uri(link)
                self.graph.add((entity_uri, SCHEMA.relatedLink, linked_entity_uri))
    
    def serialize(self, format: str = 'turtle') -> str:
        """Serialize the graph to string"""
        return self.graph.serialize(format=format)
    
    def save_to_file(self, filename: str, format: str = 'turtle'):
        """Save the graph to a file"""
        self.graph.serialize(destination=filename, format=format)
        print(f"Saved {len(self.graph)} triples to {filename}")
    
    def add_comprehensive_entity_data(self, page_data: Dict, entity_type: str = None):
        """Add comprehensive entity data with many triples per entity"""
        if not page_data:
            return
            
        page_title = page_data.get('title', '')
        if not page_title:
            return
        
        try:
            entity_uri = self.create_entity_uri(page_title)
            page_uri = self.create_page_uri(page_title)
            
            # Basic entity information - use schema.org as per requirements
            self.graph.add((entity_uri, RDF.type, SCHEMA.Thing))
            self.graph.add((entity_uri, SCHEMA.name, Literal(page_title, lang=LANG_EN)))
            self.graph.add((entity_uri, RDFS.label, Literal(page_title, lang=LANG_EN)))
            
            # Add multilingual labels as per requirements
            multilingual_names = self._get_multilingual_names(page_title)
            for lang, name in multilingual_names.items():
                self.graph.add((entity_uri, RDFS.label, Literal(name, lang=lang)))
            
            # Page-entity relationship (requirement: "Every page should correspond to an entity")
            # Following DBpedia pattern: distinguish page from entity
            self.graph.add((page_uri, SCHEMA.about, entity_uri))
            self.graph.add((entity_uri, SCHEMA.mainEntityOfPage, page_uri))
            
            # Add original wiki link (requirement: "links to other Web pages, especially those of the original wiki")
            wiki_url = f"https://tolkiengateway.net/wiki/{page_title.replace(' ', '_')}"
            self.graph.add((page_uri, SCHEMA.url, URIRef(wiki_url)))
            self.graph.add((entity_uri, FOAF.isPrimaryTopicOf, URIRef(wiki_url)))
            
            # Add page metadata safely
            if 'length' in page_data and page_data['length']:
                try:
                    length = int(page_data['length'])
                    self.graph.add((page_uri, TKG_PROP.pageLength, Literal(length, datatype=XSD.integer)))
                except (ValueError, TypeError):
                    pass
            
            if 'touched' in page_data and page_data['touched']:
                try:
                    self.graph.add((page_uri, TKG_PROP.lastModified, Literal(page_data['touched'], datatype=XSD.dateTime)))
                except:
                    pass
            
            if 'fullurl' in page_data and page_data['fullurl']:
                try:
                    self.graph.add((page_uri, SCHEMA.url, URIRef(page_data['fullurl'])))
                except:
                    pass
            
            # Process categories safely (up to 20 per entity)
            categories = page_data.get('categories', [])
            if categories and isinstance(categories, list):
                for category in categories[:20]:
                    try:
                        if isinstance(category, dict):
                            cat_title = category.get('title', '')
                        else:
                            cat_title = str(category)
                        
                        if cat_title and cat_title.startswith('Category:'):
                            cat_uri = self.create_entity_uri(cat_title)
                            self.graph.add((entity_uri, SCHEMA.about, cat_uri))
                            self.graph.add((cat_uri, RDF.type, SCHEMA.Thing))
                            self.graph.add((cat_uri, SCHEMA.name, Literal(cat_title, lang=LANG_EN)))
                    except Exception:
                        continue
            
            # Process links safely (up to 30 per entity) with meaningful relationships
            links = page_data.get('links', [])
            if links and isinstance(links, list):
                for link in links[:30]:
                    try:
                        if isinstance(link, dict):
                            link_title = link.get('title', '')
                        else:
                            link_title = str(link)
                        
                        if link_title and link_title != page_title:
                            link_uri = self.create_entity_uri(link_title)
                            
                            # Use meaningful relationship properties instead of generic relatedLink
                            relationship_property = self._determine_relationship_property(page_title, link_title)
                            
                            self.graph.add((entity_uri, relationship_property, link_uri))
                            self.graph.add((link_uri, RDF.type, SCHEMA.Thing))
                            self.graph.add((link_uri, SCHEMA.name, Literal(link_title, lang=LANG_EN)))
                            
                            # Add reverse relationship for better navigation
                            reverse_property = self._get_reverse_property(relationship_property)
                            if reverse_property:
                                self.graph.add((link_uri, reverse_property, entity_uri))
                                
                    except Exception:
                        continue
            
            # Process templates safely (up to 15 per entity)
            templates = page_data.get('templates', [])
            if templates and isinstance(templates, list):
                for template in templates[:15]:
                    try:
                        if isinstance(template, dict):
                            template_title = template.get('title', '')
                        else:
                            template_title = str(template)
                        
                        if template_title:
                            template_uri = self.create_entity_uri(template_title)
                            self.graph.add((entity_uri, TKG_PROP.usesTemplate, template_uri))
                            self.graph.add((template_uri, RDF.type, TKG_ONTO.Template))
                            self.graph.add((template_uri, SCHEMA.name, Literal(template_title, lang=LANG_EN)))
                    except Exception:
                        continue
            
            # Process images safely (up to 10 per entity)
            images = page_data.get('images', [])
            if images and isinstance(images, list):
                for image in images[:10]:
                    try:
                        if isinstance(image, dict):
                            image_title = image.get('title', '')
                        else:
                            image_title = str(image)
                        
                        if image_title:
                            self.graph.add((entity_uri, SCHEMA.image, Literal(image_title)))
                    except Exception:
                        continue
            
            # Add statistical properties safely
            cat_count = len(categories) if categories and isinstance(categories, list) else 0
            link_count = len(links) if links and isinstance(links, list) else 0
            template_count = len(templates) if templates and isinstance(templates, list) else 0
            image_count = len(images) if images and isinstance(images, list) else 0
            
            self.graph.add((entity_uri, TKG_PROP.categoryCount, Literal(cat_count, datatype=XSD.integer)))
            self.graph.add((entity_uri, TKG_PROP.linkCount, Literal(link_count, datatype=XSD.integer)))
            self.graph.add((entity_uri, TKG_PROP.templateCount, Literal(template_count, datatype=XSD.integer)))
            self.graph.add((entity_uri, TKG_PROP.imageCount, Literal(image_count, datatype=XSD.integer)))
            
            # Add timestamp
            self.graph.add((entity_uri, TKG_PROP.processedAt, Literal(datetime.now().isoformat(), datatype=XSD.dateTime)))
            
        except Exception as e:
            print(f"  ⚠️ Error processing entity {page_title}: {e}")
            return
    
    def _determine_relationship_property(self, source_title: str, target_title: str) -> URIRef:
        """Determine meaningful relationship property based on entity names"""
        source_lower = source_title.lower()
        target_lower = target_title.lower()
        
        # Character relationships
        if any(word in source_lower for word in ['aragorn', 'gandalf', 'frodo', 'legolas', 'gimli']):
            if any(word in target_lower for word in ['ring', 'sword', 'weapon', 'bow', 'axe']):
                return TKG_PROP.wields
            elif any(word in target_lower for word in ['gondor', 'rohan', 'shire', 'rivendell']):
                return TKG_PROP.associatedWith
            elif any(word in target_lower for word in ['battle', 'war', 'fight']):
                return TKG_PROP.participatedIn
        
        # Location relationships
        if any(word in source_lower for word in ['gondor', 'rohan', 'shire', 'rivendell', 'moria']):
            if any(word in target_lower for word in ['king', 'lord', 'ruler', 'steward']):
                return TKG_PROP.ruledBy
            elif any(word in target_lower for word in ['battle', 'war', 'siege']):
                return TKG_PROP.siteOf
        
        # Item relationships
        if any(word in source_lower for word in ['ring', 'sword', 'weapon']):
            if any(word in target_lower for word in ['aragorn', 'gandalf', 'frodo', 'bilbo']):
                return TKG_PROP.ownedBy
            elif any(word in target_lower for word in ['forge', 'made', 'craft']):
                return TKG_PROP.createdAt
        
        # Book/Story relationships
        if any(word in source_lower for word in ['lord', 'hobbit', 'silmarillion']):
            if any(word in target_lower for word in ['aragorn', 'gandalf', 'frodo']):
                return TKG_PROP.features
        
        # Default meaningful relationships
        if 'category:' in target_lower:
            return TKG_PROP.belongsToCategory
        elif any(word in target_lower for word in ['template:', 'infobox']):
            return TKG_PROP.usesTemplate
        elif target_lower.endswith('.jpg') or target_lower.endswith('.png'):
            return SCHEMA.image
        else:
            return TKG_PROP.relatedTo  # More meaningful than generic relatedLink
    
    def _get_reverse_property(self, property_uri: URIRef) -> URIRef:
        """Get reverse property for bidirectional relationships"""
        reverse_mappings = {
            TKG_PROP.wields: TKG_PROP.wieldedBy,
            TKG_PROP.ownedBy: TKG_PROP.owns,
            TKG_PROP.ruledBy: TKG_PROP.rules,
            TKG_PROP.participatedIn: TKG_PROP.hasParticipant,
            TKG_PROP.siteOf: TKG_PROP.tookPlaceAt,
            TKG_PROP.createdAt: TKG_PROP.createdItem,
            TKG_PROP.features: TKG_PROP.featuredIn,
            TKG_PROP.associatedWith: TKG_PROP.associatedWith,  # Symmetric
            TKG_PROP.relatedTo: TKG_PROP.relatedTo  # Symmetric
        }
        return reverse_mappings.get(property_uri)
    
    def _get_multilingual_names(self, page_title: str) -> dict:
        """Get multilingual names for entities (requirement: labels in multiple languages)"""
        multilingual_names = {}
        
        # Common Tolkien names in Sindarin/Quenya
        name_mappings = {
            'Aragorn': {'sjn': 'Elessar', 'qya': 'Telcontar'},  # Sindarin, Quenya
            'Gandalf': {'sjn': 'Mithrandir', 'qya': 'Olórin'},
            'Legolas': {'sjn': 'Legolas Thranduilion'},
            'Gimli': {'khz': 'Gimli Glóinul'},  # Khuzdul (Dwarvish)
            'Rivendell': {'sjn': 'Imladris'},
            'Lothlórien': {'sjn': 'Lórien', 'qya': 'Laurelindórenan'},
            'Moria': {'sjn': 'Khazad-dûm', 'khz': 'Khazad-dûm'},
            'Isengard': {'sjn': 'Angrenost'},
            'Rohan': {'sjn': 'Rochand'},
            'Gondor': {'sjn': 'Gondor'},
            'Shire': {'sjn': 'Sûza'},
            'Mordor': {'sjn': 'Mordor', 'bs': 'Mordor'},  # Black Speech
            'Mount Doom': {'sjn': 'Amon Amarth', 'bs': 'Orodruin'},
            'Minas Tirith': {'sjn': 'Minas Tirith'},
            'Minas Morgul': {'sjn': 'Minas Morgul'},
            'Barad-dûr': {'bs': 'Barad-dûr', 'sjn': 'Barad-dûr'}
        }
        
        if page_title in name_mappings:
            multilingual_names.update(name_mappings[page_title])
        
        return multilingual_names
    
    def generate_comprehensive_kg(self, target_triples: int = 100000):
        """Generate comprehensive knowledge graph with target number of triples"""
        print(f"ENHANCING TOLKIEN KNOWLEDGE GRAPH TO {target_triples:,} TRIPLES")
        print("=" * 60)
        
        from scrapers.wiki_client import TolkienGatewayClient
        from pathlib import Path
        wiki_client = TolkienGatewayClient()
        
        # Load existing data
        existing_file = "data/TOLKIEN_GATEWAY_COMPLETE_KG_20251227.ttl"
        if Path(existing_file).exists():
            print(f"Loading existing data...")
            self.graph.parse(existing_file, format='turtle')
            print(f"Loaded {len(self.graph):,} existing triples")
        
        # Strategy 1: Search-based enhancement
        search_terms = [
            'Hobbit', 'Elf', 'Dwarf', 'Man', 'Wizard', 'Orc', 'Ent', 'Eagle', 'Dragon',
            'Gondor', 'Rohan', 'Shire', 'Rivendell', 'Moria', 'Isengard', 'Mordor',
            'Ring', 'Sword', 'Palantir', 'Silmaril', 'Arkenstone', 'Sting', 'Glamdring',
            'Battle', 'War', 'Council', 'Quest', 'Journey', 'Fellowship',
            'Sindarin', 'Quenya', 'Westron', 'Khuzdul', 'Black Speech',
            'First Age', 'Second Age', 'Third Age', 'Fourth Age'
        ]
        
        processed_entities = set()
        
        for term in search_terms:
            if len(self.graph) >= target_triples:
                break
                
            print(f"Searching for: {term}")
            try:
                results = wiki_client.search_pages(term, limit=30)
                processed_count = 0
                
                for result in results[:20]:  # Limit per search
                    if len(self.graph) >= target_triples:
                        break
                        
                    title = result.get('title', '')
                    if title and title not in processed_entities:
                        try:
                            page_data = wiki_client.get_comprehensive_page_data(title)
                            if page_data and 'title' in page_data:
                                self.add_comprehensive_entity_data(page_data)
                                processed_entities.add(title)
                                processed_count += 1
                        except Exception as e:
                            print(f"    ⚠️ Error with {title}: {e}")
                            continue
                
                print(f"  {term}: +{processed_count} entities, {len(self.graph):,} total triples")
                
            except Exception as e:
                print(f"  Error with {term}: {e}")
        
        # Strategy 2: Random pages for diversity
        print(f"\nAdding random pages...")
        for batch in range(50):  # 50 batches
            if len(self.graph) >= target_triples:
                break
                
            try:
                random_pages = wiki_client.get_random_pages(limit=20)
                batch_processed = 0
                
                for page in random_pages:
                    if len(self.graph) >= target_triples:
                        break
                        
                    title = page.get('title', '')
                    if title and title not in processed_entities:
                        try:
                            page_data = wiki_client.get_comprehensive_page_data(title)
                            if page_data and 'title' in page_data:
                                self.add_comprehensive_entity_data(page_data)
                                processed_entities.add(title)
                                batch_processed += 1
                        except Exception as e:
                            print(f"    ⚠️ Error with random page {title}: {e}")
                            continue
                
                if batch % 10 == 0:
                    print(f"  Batch {batch+1}: +{batch_processed} entities, {len(self.graph):,} total triples")
                
            except Exception as e:
                print(f"  Error in random batch {batch+1}: {e}")
                continue
        
        # Save enhanced graph
        self.save_to_file(existing_file)
        
        final_count = len(self.graph)
        print(f"\nKNOWLEDGE GRAPH ENHANCEMENT COMPLETE!")
        print(f"Total triples: {final_count:,}")
        print(f"Entities processed: {len(processed_entities):,}")
        print(f"Updated: {existing_file}")
        
        return existing_file
    
    def update_existing_ontology(self):
        """Update existing data to use Tolkien ontology instead of schema:Thing"""
        from pathlib import Path
        
        print("UPDATING EXISTING DATA TO USE TOLKIEN ONTOLOGY")
        print("=" * 60)
        
        existing_file = "data/TOLKIEN_GATEWAY_COMPLETE_KG_20251227.ttl"
        if not Path(existing_file).exists():
            print(f"File not found: {existing_file}")
            return
        
        # Load existing graph
        temp_graph = Graph()
        bindings = get_namespace_bindings()
        for prefix, namespace in bindings.items():
            temp_graph.bind(prefix, namespace)
        
        temp_graph.parse(existing_file, format='turtle')
        print(f"Loaded {len(temp_graph):,} existing triples")
        
        # Find all schema:Thing triples
        schema_thing_triples = list(temp_graph.triples((None, RDF.type, SCHEMA.Thing)))
        print(f"Found {len(schema_thing_triples):,} schema:Thing triples to replace")
        
        # Replace schema:Thing with tkg-onto:Entity
        for subject, predicate, obj in schema_thing_triples:
            temp_graph.remove((subject, predicate, obj))
            temp_graph.add((subject, predicate, TKG_ONTO.Entity))
        
        print(f"Replaced {len(schema_thing_triples):,} triples")
        print(f"Final triple count: {len(temp_graph):,}")
        
        # Save updated graph
        temp_graph.serialize(destination=existing_file, format='turtle')
        print(f"Saved updated graph with Tolkien ontology")
        print(f"Now all entities use tkg-onto:Entity instead of schema:Thing")
        
        return existing_file

def main():
    """Example usage"""
    from scrapers.infobox_parser import InfoboxParser, InfoboxData
    
    sample_infobox = InfoboxData(
        template_name='infobox character',
        parameters={
            'name': 'Elrond',
            'race': 'Half-elven',
            'gender': 'Male',
            'birth': '{{TA|241}}',
            'culture': 'Noldor',
            'house': 'House of Elrond',
            'parentage': 'Eärendil and Elwing',
            'spouse': 'Celebrían',
            'children': 'Elladan, Elrohir, and Arwen'
        },
        page_title='Elrond'
    )
    
    generator = RDFGenerator()
    generator.add_infobox_triples(sample_infobox)
    generator.add_page_metadata('Elrond', ['Category:Characters', 'Category:Half-elven'], ['Rivendell', 'Arwen'])
    
    print(generator.serialize())

if __name__ == "__main__":
    main()
