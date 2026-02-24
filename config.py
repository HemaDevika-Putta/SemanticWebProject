"""
Configuration settings for Tolkien Gateway Knowledge Graph project
"""

import os
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = DATA_DIR
TEMPLATES_DIR = PROJECT_ROOT / "templates"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)

# MediaWiki API settings
TOLKIEN_GATEWAY_API = "https://tolkiengateway.net/w/api.php"
USER_AGENT = "TolkienKG-Scraper/1.0 (Educational project; contact@example.com)"
RATE_LIMIT_DELAY = 1.0  # seconds between requests

# RDF settings
DEFAULT_NAMESPACE = "http://tolkien-kg.org/resource/"
ONTOLOGY_NAMESPACE = "http://tolkien-kg.org/ontology/"
PROPERTY_NAMESPACE = "http://tolkien-kg.org/property/"

# Output files
KG_OUTPUT_FILE = DATA_DIR / "tolkien_kg.ttl"
STATS_FILE = DATA_DIR / "extraction_stats.json"
LOG_FILE = DATA_DIR / "extraction.log"

# External data sources
METW_CARDS_URL = "https://raw.githubusercontent.com/example/metw-cards/main/cards.json"
LOTR_CHARACTERS_URL = "https://raw.githubusercontent.com/example/lotr-data/main/characters.csv"

# Categories to prioritize for extraction
PRIORITY_CATEGORIES = [
    "Third Age characters",
    "Characters",
    "Locations",
    "Items",
    "Books",
    "Battles"
]

# Infobox templates to process
INFOBOX_TEMPLATES = {
    'infobox character': 'Character',
    'infobox location': 'Location', 
    'infobox item': 'Item',
    'infobox book': 'Book',
    'infobox battle': 'Event',
    'infobox organization': 'Organization',
    'infobox language': 'Language',
    'infobox weapon': 'Weapon',
    'infobox ship': 'Vehicle',
    'infobox building': 'Building'
}

# Linked Data server settings
LINKED_DATA_PORT = 5001
SPARQL_ENDPOINT_PORT = 5002

# Logging configuration
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        },
    },
    'handlers': {
        'default': {
            'level': 'INFO',
            'formatter': 'standard',
            'class': 'logging.StreamHandler',
        },
        'file': {
            'level': 'DEBUG',
            'formatter': 'standard',
            'class': 'logging.FileHandler',
            'filename': str(LOG_FILE),
            'mode': 'a',
        },
    },
    'loggers': {
        '': {
            'handlers': ['default', 'file'],
            'level': 'DEBUG',
            'propagate': False
        }
    }
}