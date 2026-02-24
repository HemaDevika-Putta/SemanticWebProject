"""
RDF namespace definitions for the Tolkien Gateway Knowledge Graph
"""

from rdflib import Namespace

# Core namespaces
RDF = Namespace("http://www.w3.org/1999/02/22-rdf-syntax-ns#")
RDFS = Namespace("http://www.w3.org/2000/01/rdf-schema#")
OWL = Namespace("http://www.w3.org/2002/07/owl#")
XSD = Namespace("http://www.w3.org/2001/XMLSchema#")

# Schema.org
SCHEMA = Namespace("https://schema.org/")

# DBpedia
DBPEDIA = Namespace("http://dbpedia.org/resource/")
DBO = Namespace("http://dbpedia.org/ontology/")

# YAGO
YAGO = Namespace("http://yago-knowledge.org/resource/")

# Project-specific namespaces
TKG = Namespace("http://tolkien-kg.org/resource/")  # Tolkien Knowledge Graph entities
TKG_ONTO = Namespace("http://tolkien-kg.org/ontology/")  # Custom ontology
TKG_PROP = Namespace("http://tolkien-kg.org/property/")  # Custom properties

# External sources
TOLKIEN_GATEWAY = Namespace("https://tolkiengateway.net/wiki/")
METW = Namespace("http://tolkien-kg.org/metw/")  # Middle Earth Trading Cards

# FOAF namespace
FOAF = Namespace("http://xmlns.com/foaf/0.1/")

# Language tags
LANG_EN = "en"
LANG_FR = "fr"
LANG_DE = "de"
LANG_ES = "es"

def get_namespace_bindings():
    """Return dictionary of namespace bindings for RDF graphs"""
    return {
        'rdf': RDF,
        'rdfs': RDFS,
        'owl': OWL,
        'xsd': XSD,
        'schema': SCHEMA,
        'dbpedia': DBPEDIA,
        'dbo': DBO,
        'yago': YAGO,
        'tkg': TKG,
        'tkg-onto': TKG_ONTO,
        'tkg-prop': TKG_PROP,
        'tolkien-gateway': TOLKIEN_GATEWAY,
        'metw': METW,
        'foaf': FOAF
    }