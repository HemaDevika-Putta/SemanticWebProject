# Tolkien Gateway Knowledge Graph

A semantic web implementation that extracts structured data from Tolkien Gateway wiki and transforms it into a queryable RDF knowledge graph containing triples about J.R.R. Tolkien's Middle-earth.

## Project Overview

This project implements a complete semantic web pipeline that:
- Extracts data from 13,000+ Tolkien Gateway articles via MediaWiki API
- Transforms semi-structured wiki content into RDF triples
- Validates data quality using SHACL constraints
- Deploys a production SPARQL endpoint with Apache Jena Fuseki
- Provides a Linked Data interface with content negotiation


## Prerequisites

- Python 3.8 or higher
- Java 11 or higher (for Apache Jena Fuseki)
- Internet connection for wiki data extraction

## Installation

1. Clone the repository:
```bash
git clone https://gitlab.emse.fr/ext.a.amna/semanticweb.git
cd semanticweb
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Verify installation:
```bash
python --version
pip list | grep rdflib
```

## Project Structure

```
├── app.py                  # Main extraction application
├── run_project.py          # Unified project runner
├── config.py               # Configuration settings
├── requirements.txt        # Python dependencies
│
├── scrapers/               # Data extraction modules
│   ├── wiki_client.py      # MediaWiki API client
│   ├── infobox_parser.py   # Template parser
│   └── infobox_types.py    # Entity classification
│
├── transformers/           # RDF generation
│   └── rdf_generator.py    # Wiki to RDF converter
│
├── validation/             # Quality assurance
│   ├── validator.py        # SHACL validation
│   ├── shacl_shapes.ttl    # Validation rules
│   └── validation_report.json
│
├── linked_data/            # Web interface
│   ├── app.py              # Flask Linked Data server
│   └── templates/          # HTML templates
│
├── queries/                # SPARQL query library
│   ├── sample_queries.sparql
│   └── implicit_reasoning_queries.sparql
│
├── data/                   # Generated datasets
│   ├── TOLKIEN_GATEWAY_COMPLETE_KG_20251227.ttl
│   
│
└── docs/                   # Documentation
    ├── SEMANTIC_WEB_PROJECT_REPORT.md
    └── IMPLICIT_REASONING_REPORT.md
```

## Running the System

### 1. Linked Data Interface

Start the Flask web server:
```bash
python run_project.py serve
```

Access the interface at http://localhost:5001

**Available endpoints:**
- `/` - Main landing page with entity browser
- `/resource/<entity>` - Individual entity pages
- `/ontology/<class>` - Ontology class definitions
- `/sparql` - Interactive SPARQL query interface

**Content negotiation:**
```bash
# Get HTML (browser default)
curl http://localhost:5001/resource/Aragorn

# Get RDF/Turtle
curl -H "Accept: text/turtle" http://localhost:5001/resource/Aragorn
```

### 2. SPARQL Endpoint (Apache Jena Fuseki)

Deploy the knowledge graph to a production SPARQL endpoint:

1. Download Apache Jena Fuseki:
```bash
wget https://archive.apache.org/dist/jena/binaries/apache-jena-fuseki-4.10.0.tar.gz
tar -xzf apache-jena-fuseki-4.10.0.tar.gz
cd apache-jena-fuseki-4.10.0
```

2. Start Fuseki server:
```bash
./fuseki-server --port=3030
```

3. Create dataset:
   - Navigate to http://localhost:3030
   - Click "Manage datasets" → "Add new dataset"
   - Dataset name: `tolkien-gateway-kg`
   - Type: "Persistent (TDB2)"
   - Click "Create dataset"

4. Upload knowledge graph:
   - Select dataset `tolkien-gateway-kg`
   - Click "Upload data"
   - Choose file: `data/TOLKIEN_GATEWAY_COMPLETE_KG_20251227.ttl`
   - Click "Upload now"

5. Verify deployment:
```bash
curl -X POST http://localhost:3030/tolkien-gateway-kg/sparql -H "Content-Type: application/sparql-query" -d "SELECT (COUNT(*) AS ?count) WHERE { ?s ?p ?o }"
```

**Endpoint URLs:**
- SPARQL Query: http://localhost:3030/tolkien-gateway-kg/sparql
- SPARQL Update: http://localhost:3030/tolkien-gateway-kg/update
- Graph Store: http://localhost:3030/tolkien-gateway-kg/data

### 3. Data Validation

Run SHACL validation on the knowledge graph:

```bash
python run_project.py validate
```

This generates a validation report showing:
- Total violations found
- Violation details by entity
- Conformance percentage
- Quality assessment summary

View the report at `validation/validation_report.json`

## Testing the System

### Test 1: Basic Entity Retrieval

```sparql
PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
PREFIX schema: <https://schema.org/>

SELECT ?character ?name WHERE {
    ?character a tkg-onto:Character .
    ?character schema:name ?name .
}
LIMIT 10
```

Execute via:
- Web interface: http://localhost:5001/sparql
- Fuseki interface: http://localhost:3030

### Test 2: Relationship Queries

```sparql
PREFIX tkg-prop: <http://tolkien-kg.org/property/>
PREFIX schema: <https://schema.org/>

SELECT ?character ?weapon WHERE {
    ?character tkg-prop:wields ?weapon .
    ?character schema:name ?charName .
    ?weapon schema:name ?weaponName .
}
```

### Test 3: Implicit Reasoning

```sparql
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX tkg: <http://tolkien-kg.org/resource/>

SELECT DISTINCT ?class WHERE {
    tkg:Aragorn rdf:type ?directType .
    ?directType rdfs:subClassOf* ?class .
}
```

This discovers inherited classes through property path traversal.

### Test 4: Content Negotiation

```bash
# Test HTML response
curl -i http://localhost:5001/resource/Aragorn

# Test Turtle response
curl -i -H "Accept: text/turtle" http://localhost:5001/resource/Aragorn
```

Verify that the Content-Type header matches the requested format.

## Example SPARQL Queries

### Query 1: List All Characters
```sparql
PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
PREFIX schema: <https://schema.org/>

SELECT ?character ?name WHERE {
    ?character a tkg-onto:Character .
    ?character schema:name ?name .
}
ORDER BY ?name
```

### Query 2: Find Character Relationships
```sparql
PREFIX schema: <https://schema.org/>

SELECT ?person1 ?name1 ?relationship ?person2 ?name2 WHERE {
    ?person1 schema:spouse ?person2 .
    ?person1 schema:name ?name1 .
    ?person2 schema:name ?name2 .
    BIND("spouse" AS ?relationship)
}
```

### Query 3: Transitive Ancestor Discovery
```sparql
PREFIX schema: <https://schema.org/>
PREFIX tkg: <http://tolkien-kg.org/resource/>

SELECT ?ancestor ?ancestorName WHERE {
    tkg:Aragorn schema:parent+ ?ancestor .
    OPTIONAL { ?ancestor schema:name ?ancestorName }
}
```

More examples available in `queries/sample_queries.sparql` and `queries/implicit_reasoning_queries.sparql`

## Troubleshooting

### Issue: Import errors when running scripts
**Solution:** Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Issue: Fuseki server won't start
**Solution:** Check Java version and port availability:
```bash
java -version
netstat -an | grep 3030
```

### Issue: Flask server shows "Address already in use"
**Solution:** Kill existing process or use different port:
```bash
# Windows
netstat -ano | findstr :5001
taskkill /PID <process_id> /F

# Linux/Mac
lsof -ti:5001 | xargs kill -9
```

### Issue: No data returned from SPARQL queries
**Solution:** Verify dataset is loaded in Fuseki:
```bash
curl http://localhost:3030/tolkien-gateway-kg/sparql -d "query=SELECT (COUNT(*) AS ?count) WHERE { ?s ?p ?o }"
```

## Technologies Used

- Python 3.8+ - Core programming language
- RDFLib 7.0.0 - RDF graph manipulation and serialization
- Flask 3.0.0 - Web framework for Linked Data interface
- pyshacl 0.25.0 - SHACL validation engine
- BeautifulSoup 4.12.2 - HTML parsing for wiki content
- Apache Jena Fuseki 4.10.0 - SPARQL endpoint and triplestore
- Schema.org - Primary vocabulary for RDF properties
- OWL/RDFS - Ontology definition and reasoning

## Documentation

Detailed documentation available in the `docs/` directory:

- SEMANTIC_WEB_PROJECT_REPORT.pdf - Complete project report covering all requirements
- IMPLICIT_REASONING_REPORT.md - Explanation of implicit reasoning implementation

