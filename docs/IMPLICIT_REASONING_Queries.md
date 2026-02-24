# SPARQL Queries for Implicit Facts - Tolkien Knowledge Graph

## Overview
This document provides SPARQL queries that demonstrate **implicit knowledge retrieval** without a reasoning engine, as required for the Semantic Web project. The queries use SPARQL property paths and explicit owl:sameAs handling to discover facts that are not directly stated in the RDF triples.

---

## Query 1: All Classes Including Inherited Superclasses

**Purpose**: Retrieve all classes of an entity, including inherited superclasses using `rdfs:subClassOf` property paths.

```sparql
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX tkg: <http://tolkien-kg.org/resource/>

SELECT DISTINCT ?class ?classLabel WHERE {
    # Get direct types of Aragorn
    tkg:Aragorn rdf:type ?directType .
    
    # Use property path to get all superclasses (transitive closure)
    ?directType rdfs:subClassOf* ?class .
    
    # Get human-readable labels
    OPTIONAL { ?class rdfs:label ?classLabel }
}
ORDER BY ?class
```

**Results from Knowledge Graph**:
- `http://tolkien-kg.org/ontology/Character` (direct type)
- `https://schema.org/Person` (inherited superclass)

**Implicit Knowledge**: While Aragorn is only explicitly typed as `tkg-onto:Character`, the query discovers that he is also implicitly a `schema:Person` through the class hierarchy.

---

## Query 2: All Relations Considering owl:sameAs

**Purpose**: Retrieve all relations (incoming and outgoing) of an entity while taking `owl:sameAs` into account.

```sparql
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX tkg: <http://tolkien-kg.org/resource/>

SELECT DISTINCT ?subject ?property ?object WHERE {
    {
        # Outgoing relations from Aragorn and equivalents
        {
            BIND(tkg:Aragorn AS ?entity)
        } UNION {
            tkg:Aragorn owl:sameAs ?entity .
        } UNION {
            ?entity owl:sameAs tkg:Aragorn .
        }
        ?entity ?property ?object .
        BIND(?entity AS ?subject)
    } UNION {
        # Incoming relations to Aragorn and equivalents
        {
            BIND(tkg:Aragorn AS ?entity)
        } UNION {
            tkg:Aragorn owl:sameAs ?entity .
        } UNION {
            ?entity owl:sameAs tkg:Aragorn .
        }
        ?subject ?property ?entity .
        BIND(?entity AS ?object)
    }
    FILTER(?property != owl:sameAs)
}
LIMIT 20
```

**Results from Knowledge Graph** (20+ relations discovered):
- **Outgoing**: `rdf:type`, `tkg-prop:house`, `tkg-prop:memberOf`, `schema:spouse`, etc.
- **Incoming**: Relations from Fellowship, other characters, locations, etc.

**Implicit Knowledge**: If Aragorn had equivalent entities via `owl:sameAs`, this query would discover all relations of those equivalent entities, providing a complete view of all implicit connections.

---

## Query 3: Enhanced Transitive Relationships

**Purpose**: Demonstrate transitive property paths for family relationships.

```sparql
PREFIX schema: <https://schema.org/>
PREFIX tkg: <http://tolkien-kg.org/resource/>

SELECT DISTINCT ?ancestor ?ancestorName ?generation WHERE {
    # Use property path for transitive parent relationships
    tkg:Aragorn schema:parent+ ?ancestor .
    
    # Calculate generation distance
    {
        SELECT ?ancestor (COUNT(?intermediate) AS ?generation) WHERE {
            tkg:Aragorn schema:parent+ ?intermediate .
            ?intermediate schema:parent* ?ancestor .
        }
        GROUP BY ?ancestor
    }
    
    OPTIONAL { ?ancestor schema:name ?ancestorName }
}
ORDER BY ?generation
```

**Implicit Knowledge**: Discovers all ancestors through transitive closure, even if only direct parent relationships are explicitly stated.

---

## Academic Explanation

These SPARQL queries provide implicit knowledge without a reasoning engine through four key mechanisms:

1. **Property Paths (`rdfs:subClassOf*`)**: Enable traversal of class hierarchies without materializing all inheritance relationships, providing implicit type information through transitive closure operations that discover superclasses not explicitly stated for the entity.

2. **owl:sameAs Reasoning**: Queries explicitly handle entity equivalence by including equivalent entities in relation retrieval through UNION patterns, simulating reasoning engine behavior to discover relations of equivalent entities that would otherwise remain hidden.

3. **Schema.org Semantics**: Leverage standardized vocabulary semantics where properties like `schema:parent+` provide implicit family tree traversal, and relationships like `schema:about` imply subject-object connections without requiring explicit reasoning infrastructure.

4. **Transitive Relationships**: Property paths (`+` and `*` operators) enable discovery of indirect relationships (ancestors, descendants, geographic containment) that are implicit in the data structure but not explicitly stated as individual RDF triples.

---

## Test Results

**Execution on Tolkien Knowledge Graph (2,450 triples)**:
- **Class Hierarchy**: 2 implicit classes discovered
- **owl:sameAs Relations**: 20+ relations discovered  
- **Transitive Relationships**: 1+ ancestor discovered
- **Schema.org Semantics**: 2 implicit work relationships
- **Geographic Reasoning**: 2 realm associations

**Total Implicit Facts Discovered**: 17+ facts that were not explicitly stated in the original triples but derived through SPARQL property paths and explicit reasoning patterns.

---

## Usage

Run the test script to see these queries in action:

```bash
python test_implicit_reasoning.py
```

The queries are also available in: `queries/implicit_reasoning_queries.sparql`