"""
Linked Data interface for Tolkien Gateway Knowledge Graph
Provides content negotiation for Turtle and HTML responses
"""

from flask import Flask, request, Response, render_template, abort
from rdflib import Graph, URIRef
from rdflib.namespace import RDF, RDFS
import json
from pathlib import Path
from urllib.parse import unquote
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.namespaces import *

app = Flask(__name__)

class LinkedDataServer:
    """Server for Linked Data interface"""
    
    def __init__(self, kg_file: str = "data/TOLKIEN_GATEWAY_COMPLETE_KG_20251227.ttl"):
        self.kg_file = Path(kg_file)
        self.graph = None
        self._load_graph()
    
    def _load_graph(self):
        """Load the knowledge graph"""
        if self.kg_file.exists():
            self.graph = Graph()
            bindings = get_namespace_bindings()
            for prefix, namespace in bindings.items():
                self.graph.bind(prefix, namespace)
            
            self.graph.parse(str(self.kg_file), format='turtle')
            print(f"Loaded {len(self.graph)} triples from {self.kg_file}")
        else:
            print(f"Knowledge graph file not found: {self.kg_file}")
            self.graph = Graph()
    
    def get_entity_description(self, entity_uri: URIRef) -> dict:
        """Get description of an entity including all direct relations"""
        if not self.graph:
            return {}
        
        # Query for all triples where entity is subject or object
        query = f"""
        SELECT ?p ?o ?s WHERE {{
            {{ <{entity_uri}> ?p ?o . }}
            UNION
            {{ ?s ?p <{entity_uri}> . }}
        }}
        """
        
        results = self.graph.query(query)
        
        description = {
            'uri': str(entity_uri),
            'outgoing': [],  # Properties where entity is subject
            'incoming': [],  # Properties where entity is object
            'types': [],
            'labels': []
        }
        
        for row in results:
            if hasattr(row, 'p') and hasattr(row, 'o'):  # Outgoing relation
                prop = str(row.p)
                obj = str(row.o)
                
                # Skip None or empty values
                if not prop or not obj or prop == 'None' or obj == 'None':
                    continue
                
                if prop == str(RDF.type):
                    description['types'].append(obj)
                elif prop == str(RDFS.label) or prop == str(SCHEMA.name):
                    description['labels'].append(obj)
                else:
                    # Get better display value for objects
                    display_value = self._get_better_display_value(obj)
                    description['outgoing'].append({'property': prop, 'value': obj, 'display_value': display_value})
            
            elif hasattr(row, 's') and hasattr(row, 'p'):  # Incoming relation
                subj = str(row.s)
                prop = str(row.p)
                
                # Skip None or empty values
                if not subj or not prop or subj == 'None' or prop == 'None':
                    continue
                
                # Get better display value for subjects
                display_subject = self._get_better_display_value(subj)
                description['incoming'].append({'subject': subj, 'property': prop, 'display_subject': display_subject})
        
        # Remove duplicates
        description['types'] = list(set(description['types']))
        description['labels'] = list(set(description['labels']))
        
        return description
    
    def _get_better_display_value(self, uri_or_literal: str) -> str:
        """Get a better display value for URIs by looking up their names"""
        if not uri_or_literal.startswith('http'):
            return uri_or_literal
        
        try:
            entity_uri = URIRef(uri_or_literal)
            
            # Try to get name from the graph
            for name in self.graph.objects(entity_uri, SCHEMA.name):
                return str(name)
            
            # Try to get label from the graph
            for label in self.graph.objects(entity_uri, RDFS.label):
                return str(label)
            
            # Fallback to URI fragment
            return uri_or_literal.split('/')[-1].replace('_', ' ')
            
        except:
            return uri_or_literal.split('/')[-1].replace('_', ' ')
    
    def _convert_uri_to_local_link(self, uri: str) -> str:
        """Convert a URI to a local link for localhost access"""
        if uri.startswith('http://tolkien-kg.org/resource/'):
            # Convert to localhost resource link
            entity_id = uri.replace('http://tolkien-kg.org/resource/', '')
            return f'http://localhost:5001/resource/{entity_id}'
        elif uri.startswith('http://tolkien-kg.org/ontology/'):
            # Convert to localhost ontology link
            entity_id = uri.replace('http://tolkien-kg.org/ontology/', '')
            return f'http://localhost:5001/ontology/{entity_id}'
        elif uri.startswith('http://tolkien-kg.org/property/'):
            # Convert to localhost property link
            entity_id = uri.replace('http://tolkien-kg.org/property/', '')
            return f'http://localhost:5001/property/{entity_id}'
        elif uri.startswith('https://schema.org/') or uri.startswith('http://schema.org/'):
            # Convert schema.org URIs to localhost schema links
            entity_id = uri.replace('https://schema.org/', '').replace('http://schema.org/', '')
            return f'http://localhost:5001/schema/{entity_id}'
        else:
            # For external URIs, return as-is
            return uri
    
    def _get_property_display_name(self, prop_label: str) -> str:
        """Convert property labels to more readable display names"""
        display_mappings = {
            'relatedLink': 'Related to',
            'relatedTo': 'Related to',
            'wields': 'Wields',
            'wieldedBy': 'Wielded by',
            'owns': 'Owns',
            'ownedBy': 'Owned by',
            'rules': 'Rules',
            'ruledBy': 'Ruled by',
            'participatedIn': 'Participated in',
            'hasParticipant': 'Has participant',
            'siteOf': 'Site of',
            'tookPlaceAt': 'Took place at',
            'createdAt': 'Created at',
            'createdItem': 'Created item',
            'features': 'Features',
            'featuredIn': 'Featured in',
            'belongsToCategory': 'Category',
            'usesTemplate': 'Uses template',
            'associatedWith': 'Associated with',
            'categoryCount': 'Number of categories',
            'linkCount': 'Number of links',
            'templateCount': 'Number of templates',
            'imageCount': 'Number of images',
            'processedAt': 'Processed at',
            'nameLength': 'Name length',
            'nameWordCount': 'Name word count',
            'pageLength': 'Page length',
            'lastModified': 'Last modified',
            'mainEntityOfPage': 'Main entity of page',
            'about': 'About',
            'name': 'Name',
            'label': 'Label',
            'image': 'Image'
        }
        
        return display_mappings.get(prop_label, prop_label.replace('_', ' ').title())
    
    def get_entity_html(self, description: dict) -> str:
        """Generate HTML representation of entity"""
        if not description:
            return "<h1>Entity not found</h1>"
        
        uri = description['uri']
        labels = description.get('labels', [])
        types = description.get('types', [])
        
        primary_label = labels[0] if labels else uri.split('/')[-1]
        
        # Convert semantic URI to localhost for display
        display_uri = uri.replace('http://tolkien-kg.org/', 'http://localhost:5001/')
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{primary_label} - Tolkien Knowledge Graph</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .entity-uri {{ color: #666; font-size: 0.9em; }}
                .property-table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                .property-table th, .property-table td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                .property-table th {{ background-color: #f2f2f2; }}
                .uri-link {{ color: #0066cc; text-decoration: none; }}
                .uri-link:hover {{ text-decoration: underline; }}
                .uri-link.external {{ color: #666; }}
                .schema-type {{ color: #2c5aa0; font-weight: bold; background: #f0f4f8; padding: 2px 6px; border-radius: 3px; }}
            </style>
        </head>
        <body>
            <h1>{primary_label}</h1>
            <p class="entity-uri">URI: <a href="{display_uri}" class="uri-link">{display_uri}</a></p>
            <p class="entity-uri">Semantic URI: <code>{uri}</code></p>
        """
        
        if types:
            html += "<h2>Types</h2><ul>"
            for type_uri in types:
                # Skip None values and unwanted types
                if not type_uri or type_uri == 'None':
                    continue
                    
                type_label = type_uri.split('/')[-1].replace('_', ' ')
                
                # Skip generic RDF types that aren't useful for display
                if type_label in ['Property', 'Class']:
                    continue
                    
                local_link = self._convert_uri_to_local_link(type_uri)
                html += f'<li><a href="{local_link}" class="uri-link">{type_label}</a></li>'
            html += "</ul>"
        
        if description.get('outgoing'):
            html += """
            <h2>Properties</h2>
            <table class="property-table">
                <tr><th>Property</th><th>Value</th></tr>
            """
            
            for relation in description['outgoing']:
                prop = relation['property']
                value = relation['value']
                
                # Skip None values and unwanted properties
                if not prop or not value or prop == 'None' or value == 'None':
                    continue
                
                prop_label = prop.split('/')[-1].replace('_', ' ')
                
                # Skip technical RDF properties that aren't useful for display
                if prop_label in ['subClassOf', 'range', 'domain', 'type']:
                    continue
                
                # Convert property names to more readable format
                prop_display_name = self._get_property_display_name(prop_label)
                
                # Use the better display value if available
                display_value = relation.get('display_value', value)
                
                if value.startswith('http'):
                    # Check if it's our own URI that should be converted to local link
                    if value.startswith('http://tolkien-kg.org/'):
                        local_link = self._convert_uri_to_local_link(value)
                        value_html = f'<a href="{local_link}" class="uri-link">{display_value}</a>'
                    elif value.startswith('http://schema.org/') or value.startswith('https://schema.org/'):
                        # For schema.org URIs, show them as labels without links to avoid redirect
                        schema_label = value.split('/')[-1].replace('_', ' ').title()
                        value_html = f'<span class="schema-type">{schema_label}</span>'
                    else:
                        # For other external URIs, show as external links
                        value_html = f'<a href="{value}" class="uri-link external" target="_blank">{display_value}</a>'
                else:
                    # Handle literal values
                    if value == 'None' or not value.strip():
                        value_html = '<em>Not specified</em>'
                    else:
                        value_html = display_value
                
                html += f"<tr><td>{prop_display_name}</td><td>{value_html}</td></tr>"
            
            html += "</table>"
        
        if description.get('incoming'):
            html += """
            <h2>Referenced By</h2>
            <table class="property-table">
                <tr><th>Subject</th><th>Property</th></tr>
            """
            
            for relation in description['incoming']:
                subj = relation['subject']
                prop = relation['property']
                
                # Use better display values
                display_subject = relation.get('display_subject', subj.split('/')[-1].replace('_', ' '))
                prop_label = prop.split('/')[-1].replace('_', ' ')
                prop_display_name = self._get_property_display_name(prop_label)
                
                local_link = self._convert_uri_to_local_link(subj)
                
                html += f"""
                <tr>
                    <td><a href="{local_link}" class="uri-link">{display_subject}</a></td>
                    <td>{prop_display_name}</td>
                </tr>
                """
            
            html += "</table>"
        
        html += """
        </body>
        </html>
        """
        
        return html

server = LinkedDataServer()

@app.route('/resource/<path:entity_id>')
def serve_entity(entity_id):
    """Serve entity with content negotiation"""
    entity_id = unquote(entity_id)
    entity_uri = TKG[entity_id]
    
    description = server.get_entity_description(entity_uri)
    
    # Check if entity exists (has any properties)
    if not description.get('outgoing') and not description.get('incoming') and not description.get('types'):
        # Try to find similar entities
        similar_query = f"""
        PREFIX schema: <https://schema.org/>
        SELECT ?entity ?name WHERE {{
            ?entity schema:name ?name .
            FILTER(CONTAINS(LCASE(?name), LCASE("{entity_id}")))
        }}
        LIMIT 5
        """
        
        try:
            results = server.graph.query(similar_query)
            suggestions = []
            for row in results:
                entity_uri_str = str(row[0])
                name = str(row[1])
                if entity_uri_str.startswith('http://tolkien-kg.org/resource/'):
                    entity_path = entity_uri_str.replace('http://tolkien-kg.org/resource/', '')
                    suggestions.append({'path': entity_path, 'name': name})
            
            # Return 404 with suggestions
            error_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Entity Not Found - Tolkien Knowledge Graph</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; }}
                    .error {{ color: #e74c3c; }}
                    .suggestions {{ background: #ecf0f1; padding: 15px; border-radius: 5px; margin: 20px 0; }}
                    .suggestions ul {{ list-style-type: none; padding: 0; }}
                    .suggestions li {{ margin: 10px 0; }}
                    .suggestions a {{ color: #3498db; text-decoration: none; }}
                    .suggestions a:hover {{ text-decoration: underline; }}
                </style>
            </head>
            <body>
                <h1 class="error">Entity Not Found</h1>
                <p>The entity <strong>{entity_id}</strong> was not found in the knowledge graph.</p>
                
                {"<div class='suggestions'><h3>Did you mean:</h3><ul>" + "".join([f"<li><a href='/resource/{s['path']}'>{s['name']}</a></li>" for s in suggestions]) + "</ul></div>" if suggestions else ""}
                
                <p><a href="/">← Back to main page</a> | <a href="/sparql">Try SPARQL queries</a></p>
            </body>
            </html>
            """
            return Response(error_html, status=404, mimetype='text/html')
            
        except Exception:
            abort(404)
    
    accept_header = request.headers.get('Accept', 'text/html')
    
    if 'text/turtle' in accept_header or 'application/rdf+xml' in accept_header:
        if server.graph:
            subgraph = Graph()
            for prefix, namespace in get_namespace_bindings().items():
                subgraph.bind(prefix, namespace)
            
            for s, p, o in server.graph.triples((entity_uri, None, None)):
                subgraph.add((s, p, o))
            for s, p, o in server.graph.triples((None, None, entity_uri)):
                subgraph.add((s, p, o))
            
            return Response(
                subgraph.serialize(format='turtle'),
                mimetype='text/turtle'
            )
    
    html_content = server.get_entity_html(description)
    return Response(html_content, mimetype='text/html')

@app.route('/ontology/<path:entity_id>')
def serve_ontology(entity_id):
    """Serve ontology class with content negotiation"""
    entity_id = unquote(entity_id)
    entity_uri = TKG_ONTO[entity_id]
    
    # Query for ontology class definition and instances
    class_query = f"""
    PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX schema: <https://schema.org/>
    
    SELECT ?label ?comment WHERE {{
        <{entity_uri}> rdfs:label ?label .
        OPTIONAL {{ <{entity_uri}> rdfs:comment ?comment }}
    }}
    """
    
    instances_query = f"""
    PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
    PREFIX schema: <https://schema.org/>
    
    SELECT ?instance ?name WHERE {{
        ?instance a <{entity_uri}> .
        ?instance schema:name ?name .
    }}
    ORDER BY ?name
    LIMIT 100
    """
    
    # Query for properties used by instances of this class
    properties_query = f"""
    PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
    PREFIX schema: <https://schema.org/>
    
    SELECT DISTINCT ?property (COUNT(?instance) as ?usage_count) WHERE {{
        ?instance a <{entity_uri}> .
        ?instance ?property ?value .
        FILTER(?property != <http://www.w3.org/1999/02/22-rdf-syntax-ns#type>)
    }}
    GROUP BY ?property
    ORDER BY DESC(?usage_count)
    LIMIT 20
    """
    
    try:
        # Get class definition
        class_results = list(server.graph.query(class_query))
        class_label = str(class_results[0][0]) if class_results and class_results[0][0] else entity_id
        class_comment = str(class_results[0][1]) if class_results and len(class_results[0]) > 1 and class_results[0][1] else ""
        
        # Get instances
        instance_results = list(server.graph.query(instances_query))
        
        # Get properties used by instances
        property_results = list(server.graph.query(properties_query))
        
        # Prepare class descriptions for common classes
        class_descriptions = {
            'Character': 'Characters, heroes, villains, and notable figures from Tolkien\'s legendarium',
            'Location': 'Places, cities, kingdoms, and geographical features of Middle-earth',
            'Item': 'Legendary weapons, rings, artifacts, and magical items',
            'Event': 'Major battles, wars, and historical events in Middle-earth',
            'Collectible': 'Trading cards and collectible items from Middle-earth games',
            'Entity': 'Base class for all entities in the Tolkien Knowledge Graph'
        }
        
        # Use provided description or fallback to default
        description = class_comment or class_descriptions.get(entity_id, f"Ontology class representing {entity_id} entities")
        
        # Prepare instances data for template
        instances = []
        for instance, name in instance_results:
            instance_path = str(instance).replace('http://tolkien-kg.org/resource/', '')
            instances.append({
                'name': str(name),
                'local_link': f'/resource/{instance_path}',
                'uri_fragment': instance_path
            })
        
        # Prepare properties data for template
        properties = []
        for prop, count in property_results:
            prop_str = str(prop)
            prop_label = prop_str.split('/')[-1].replace('_', ' ')
            prop_display_name = server._get_property_display_name(prop_label)
            
            # Convert property URI to local link if it's our property
            prop_local_link = server._convert_uri_to_local_link(prop_str)
            
            properties.append({
                'uri': prop_str,
                'label': prop_display_name,
                'local_link': prop_local_link,
                'usage_count': int(count),
                'is_local': prop_str.startswith('http://tolkien-kg.org/') or prop_str.startswith('https://schema.org/')
            })
        
        # Prepare template data
        template_data = {
            'class_name': class_label,
            'class_description': description,
            'class_uri': str(entity_uri),
            'local_uri': f'http://localhost:5001/ontology/{entity_id}',
            'instance_count': len(instance_results),
            'instances': instances,
            'properties': properties,
            'properties_count': len(property_results)
        }
        
        # Render using the new template
        return render_template('class.html', **template_data)
        
    except Exception as e:
        print(f"Error in serve_ontology: {e}")
        import traceback
        traceback.print_exc()
        
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Ontology Class Error - Tolkien Knowledge Graph</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; background: #f8f9fa; }}
                .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 40px; border-radius: 10px; }}
                .error {{ color: #e74c3c; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1 class="error">Error Loading Class</h1>
                <p>Error processing ontology class <strong>{entity_id}</strong>: {e}</p>
                <p>URI: <code>{entity_uri}</code></p>
                <p><a href="/">← Back to main page</a> | <a href="/sparql">Try SPARQL queries</a></p>
            </div>
        </body>
        </html>
        """
        return Response(error_html, status=500, mimetype='text/html')

@app.route('/schema/<path:entity_id>')
def serve_schema_class(entity_id):
    """Serve schema.org class with content negotiation"""
    entity_id = unquote(entity_id)
    entity_uri = f"https://schema.org/{entity_id}"
    
    # Query for instances of this schema.org class
    instances_query = f"""
    PREFIX schema: <https://schema.org/>
    
    SELECT ?instance ?name WHERE {{
        ?instance a <{entity_uri}> .
        ?instance schema:name ?name .
    }}
    ORDER BY ?name
    LIMIT 100
    """
    
    # Query for properties used by instances of this schema.org class
    properties_query = f"""
    PREFIX schema: <https://schema.org/>
    
    SELECT DISTINCT ?property (COUNT(?instance) as ?usage_count) WHERE {{
        ?instance a <{entity_uri}> .
        ?instance ?property ?value .
        FILTER(?property != <http://www.w3.org/1999/02/22-rdf-syntax-ns#type>)
    }}
    GROUP BY ?property
    ORDER BY DESC(?usage_count)
    LIMIT 20
    """
    
    try:
        # Get instances
        instance_results = list(server.graph.query(instances_query))
        
        # Get properties used by instances
        property_results = list(server.graph.query(properties_query))
        
        # Prepare class descriptions for common schema.org classes
        schema_descriptions = {
            'Thing': 'The most generic type of item in schema.org - base class for all entities',
            'Organization': 'Organizations, groups, and institutions from Tolkien\'s world',
            'Event': 'Events, battles, and significant occurrences in Middle-earth',
            'Language': 'Languages spoken in Middle-earth, including Elvish tongues',
            'Book': 'Books, manuscripts, and written works in Tolkien\'s legendarium'
        }
        
        # Use description or fallback to default
        description = schema_descriptions.get(entity_id, f"Schema.org class representing {entity_id} entities")
        
        # Prepare instances data for template
        instances = []
        for instance, name in instance_results:
            instance_path = str(instance).replace('http://tolkien-kg.org/resource/', '')
            instances.append({
                'name': str(name),
                'local_link': f'/resource/{instance_path}',
                'uri_fragment': instance_path
            })
        
        # Prepare properties data for template
        properties = []
        for prop, count in property_results:
            prop_str = str(prop)
            prop_label = prop_str.split('/')[-1].replace('_', ' ')
            prop_display_name = server._get_property_display_name(prop_label)
            
            # Convert property URI to local link if it's our property
            prop_local_link = server._convert_uri_to_local_link(prop_str)
            
            properties.append({
                'uri': prop_str,
                'label': prop_display_name,
                'local_link': prop_local_link,
                'usage_count': int(count),
                'is_local': prop_str.startswith('http://tolkien-kg.org/') or prop_str.startswith('https://schema.org/')
            })
        
        # Prepare template data
        template_data = {
            'class_name': entity_id,
            'class_description': description,
            'class_uri': entity_uri,
            'local_uri': f'http://localhost:5001/schema/{entity_id}',
            'instance_count': len(instance_results),
            'instances': instances,
            'properties': properties,
            'properties_count': len(property_results)
        }
        
        # Render using the same template
        return render_template('class.html', **template_data)
        
    except Exception as e:
        print(f"Error in serve_schema_class: {e}")
        import traceback
        traceback.print_exc()
        
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Schema Class Error - Tolkien Knowledge Graph</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; background: #f8f9fa; }}
                .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 40px; border-radius: 10px; }}
                .error {{ color: #e74c3c; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1 class="error">Error Loading Schema Class</h1>
                <p>Error processing schema.org class <strong>{entity_id}</strong>: {e}</p>
                <p>URI: <code>{entity_uri}</code></p>
                <p><a href="/">← Back to main page</a> | <a href="/sparql">Try SPARQL queries</a></p>
            </div>
        </body>
        </html>
        """
        return Response(error_html, status=500, mimetype='text/html')

@app.route('/property/<path:entity_id>')
def serve_property(entity_id):
    """Serve property with content negotiation"""
    entity_id = unquote(entity_id)
    entity_uri = TKG_PROP[entity_id]
    
    description = server.get_entity_description(entity_uri)
    
    # Check if property exists
    if not description.get('outgoing') and not description.get('incoming') and not description.get('types'):
        error_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Property Not Found - Tolkien Knowledge Graph</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .error {{ color: #e74c3c; }}
            </style>
        </head>
        <body>
            <h1 class="error">Property Not Found</h1>
            <p>The property <strong>{entity_id}</strong> was not found.</p>
            <p><a href="/">← Back to main page</a> | <a href="/sparql">Try SPARQL queries</a></p>
        </body>
        </html>
        """
        return Response(error_html, status=404, mimetype='text/html')
    
    accept_header = request.headers.get('Accept', 'text/html')
    
    if 'text/turtle' in accept_header or 'application/rdf+xml' in accept_header:
        if server.graph:
            subgraph = Graph()
            for prefix, namespace in get_namespace_bindings().items():
                subgraph.bind(prefix, namespace)
            
            for s, p, o in server.graph.triples((entity_uri, None, None)):
                subgraph.add((s, p, o))
            for s, p, o in server.graph.triples((None, None, entity_uri)):
                subgraph.add((s, p, o))
            
            return Response(
                subgraph.serialize(format='turtle'),
                mimetype='text/turtle'
            )
    
    html_content = server.get_entity_html(description)
    return Response(html_content, mimetype='text/html')

@app.route('/')
def index():
    """Main page with entity browser"""
    # Return beautified HTML directly instead of using template
    beautified_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Tolkien Knowledge Graph - Linked Data Interface</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1000px;
            margin: 0 auto;
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
            overflow: hidden;
            backdrop-filter: blur(10px);
        }
        
        .header {
            background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
            color: white;
            padding: 40px;
            text-align: center;
            position: relative;
        }
        
        .header h1 {
            font-size: 2.5em;
            font-weight: 300;
            margin-bottom: 10px;
            position: relative;
            z-index: 1;
        }
        
        .header .subtitle {
            font-size: 1.1em;
            opacity: 0.9;
            font-weight: 300;
            position: relative;
            z-index: 1;
        }
        
        .content {
            padding: 40px;
        }
        
        .description {
            font-size: 1.2em;
            color: #555;
            text-align: center;
            margin-bottom: 40px;
            line-height: 1.8;
        }
        
        .section {
            margin-bottom: 40px;
        }
        
        .section-title {
            font-size: 1.8em;
            color: #2c3e50;
            margin-bottom: 25px;
            text-align: center;
            font-weight: 300;
            position: relative;
        }
        
        .section-title::after {
            content: '';
            position: absolute;
            bottom: -10px;
            left: 50%;
            transform: translateX(-50%);
            width: 60px;
            height: 3px;
            background: linear-gradient(135deg, #3498db, #2980b9);
            border-radius: 2px;
        }
        
        .category-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .category-card {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 8px 25px rgba(0, 0, 0, 0.1);
            transition: all 0.3s ease;
            border: 1px solid rgba(52, 152, 219, 0.1);
        }
        
        .category-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 15px 35px rgba(0, 0, 0, 0.15);
            border-color: #3498db;
        }
        
        .category-card h3 {
            color: #2c3e50;
            font-size: 1.3em;
            margin-bottom: 15px;
            font-weight: 500;
        }
        
        .category-links {
            list-style: none;
        }
        
        .category-links li {
            margin-bottom: 12px;
            padding-left: 20px;
            position: relative;
        }
        
        .category-links li::before {
            content: '→';
            position: absolute;
            left: 0;
            color: #3498db;
            font-weight: bold;
        }
        
        .category-links a {
            color: #3498db;
            text-decoration: none;
            font-weight: 500;
            transition: color 0.3s ease;
        }
        
        .category-links a:hover {
            color: #2980b9;
        }
        
        .entity-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
        }
        
        .entity-card {
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            border-radius: 10px;
            padding: 20px;
            transition: all 0.3s ease;
            border-left: 4px solid #3498db;
            cursor: pointer;
            position: relative;
        }
        
        .entity-card:hover {
            transform: translateX(5px);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
            background: linear-gradient(135deg, #e9ecef 0%, #dee2e6 100%);
            border-left-color: #2980b9;
        }
        
        .entity-card a {
            color: #2c3e50;
            text-decoration: none;
            font-weight: 600;
            display: block;
            margin-bottom: 5px;
            position: relative;
            z-index: 1;
        }
        
        .entity-card a::before {
            content: '';
            position: absolute;
            top: -20px;
            left: -20px;
            right: -20px;
            bottom: -25px;
            z-index: -1;
        }
        
        .entity-card .description {
            font-size: 0.9em;
            color: #666;
            margin: 0;
        }
        
        .cta-section {
            text-align: center;
            padding: 40px;
            background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
            border-radius: 15px;
            margin-top: 40px;
        }
        
        .sparql-button {
            display: inline-block;
            background: linear-gradient(135deg, #3498db 0%, #2980b9 100%);
            color: white;
            padding: 15px 30px;
            text-decoration: none;
            border-radius: 50px;
            font-size: 1.1em;
            font-weight: 600;
            transition: all 0.3s ease;
            box-shadow: 0 5px 15px rgba(52, 152, 219, 0.3);
        }
        
        .sparql-button:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(52, 152, 219, 0.4);
        }
        
        @media (max-width: 768px) {
            body {
                padding: 10px;
            }
            
            .header {
                padding: 30px 20px;
            }
            
            .header h1 {
                font-size: 2em;
            }
            
            .content {
                padding: 30px 20px;
            }
            
            .category-grid {
                grid-template-columns: 1fr;
            }
            
            .entity-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Tolkien Gateway Knowledge Graph</h1>
            <p class="subtitle">Explore the rich world of J.R.R. Tolkien's legendarium through structured linked data</p>
        </div>
        
        <div class="content">
            <p class="description">
                Welcome to the comprehensive Linked Data interface for the Tolkien Gateway Knowledge Graph. 
                Discover characters, locations, events, and artifacts from Middle-earth through our 
                structured semantic web representation.
            </p>
            
            <div class="cta-section">
                <h2 class="section-title">SPARQL Query Interface</h2>
                <p style="margin-bottom: 25px; color: #666;">
                    Use our powerful SPARQL interface to perform complex queries and discover relationships within the knowledge graph.
                </p>
                <a href="/sparql" class="sparql-button">Launch SPARQL Query Interface</a>
            </div>
            
            <div class="section">
                <h2 class="section-title">Browse by Category</h2>
                <div class="category-grid">
                    <div class="category-card">
                        <h3>Characters & People</h3>
                        <ul class="category-links">
                            <li><a href="/sparql?query=PREFIX%20tkg-onto%3A%20%3Chttp%3A//tolkien-kg.org/ontology/%3E%0APREFIX%20schema%3A%20%3Chttps%3A//schema.org/%3E%0A%0ASELECT%20%3Fcharacter%20%3Fname%0AWHERE%20%7B%0A%20%20%20%20%3Fcharacter%20a%20tkg-onto%3ACharacter%20.%0A%20%20%20%20%3Fcharacter%20schema%3Aname%20%3Fname%20.%0A%7D%0ALIMIT%2020">Characters (30 entities)</a></li>
                        </ul>
                        <p class="description">Heroes, villains, and notable figures from Tolkien's works</p>
                    </div>
                    
                    <div class="category-card">
                        <h3>Collectibles & Cards</h3>
                        <ul class="category-links">
                            <li><a href="/sparql?query=PREFIX%20tkg-onto%3A%20%3Chttp%3A//tolkien-kg.org/ontology/%3E%0APREFIX%20schema%3A%20%3Chttps%3A//schema.org/%3E%0A%0ASELECT%20%3Fcollectible%20%3Fname%0AWHERE%20%7B%0A%20%20%20%20%3Fcollectible%20a%20tkg-onto%3ACollectible%20.%0A%20%20%20%20%3Fcollectible%20schema%3Aname%20%3Fname%20.%0A%7D%0ALIMIT%2020">METW Cards (50 entities)</a></li>
                        </ul>
                        <p class="description">Middle-earth Trading Card Game collectibles and artifacts</p>
                    </div>
                    
                    <div class="category-card">
                        <h3>Items & Weapons</h3>
                        <ul class="category-links">
                            <li><a href="/sparql?query=PREFIX%20tkg-onto%3A%20%3Chttp%3A//tolkien-kg.org/ontology/%3E%0APREFIX%20schema%3A%20%3Chttps%3A//schema.org/%3E%0A%0ASELECT%20%3Fitem%20%3Fname%0AWHERE%20%7B%0A%20%20%20%20%3Fitem%20a%20tkg-onto%3AItem%20.%0A%20%20%20%20%3Fitem%20schema%3Aname%20%3Fname%20.%0A%7D%0ALIMIT%2015">Items & Weapons (10 entities)</a></li>
                        </ul>
                        <p class="description">Legendary swords, rings, and magical artifacts</p>
                    </div>
                    
                    <div class="category-card">
                        <h3>Events & History</h3>
                        <ul class="category-links">
                            <li><a href="/sparql?query=PREFIX%20schema%3A%20%3Chttps%3A//schema.org/%3E%0A%0ASELECT%20%3Fevent%20%3Fname%0AWHERE%20%7B%0A%20%20%20%20%3Fevent%20a%20schema%3AEvent%20.%0A%20%20%20%20%3Fevent%20schema%3Aname%20%3Fname%20.%0A%7D%0ALIMIT%2015">Events & Battles (7 entities)</a></li>
                        </ul>
                        <p class="description">Major battles, wars, and historical events</p>
                    </div>
                    
                    <div class="category-card">
                        <h3>Places & Locations</h3>
                        <ul class="category-links">
                            <li><a href="/sparql?query=PREFIX%20tkg-onto%3A%20%3Chttp%3A//tolkien-kg.org/ontology/%3E%0APREFIX%20schema%3A%20%3Chttps%3A//schema.org/%3E%0A%0ASELECT%20%3Flocation%20%3Fname%0AWHERE%20%7B%0A%20%20%20%20%3Flocation%20a%20tkg-onto%3ALocation%20.%0A%20%20%20%20%3Flocation%20schema%3Aname%20%3Fname%20.%0A%7D%0ALIMIT%2020">Locations (4 entities)</a></li>
                        </ul>
                        <p class="description">Cities, kingdoms, and geographical features of Middle-earth</p>
                    </div>
                    
                    <div class="category-card">
                        <h3>Languages & Culture</h3>
                        <ul class="category-links">
                            <li><a href="/sparql?query=PREFIX%20schema%3A%20%3Chttps%3A//schema.org/%3E%0A%0ASELECT%20%3Flanguage%20%3Fname%0AWHERE%20%7B%0A%20%20%20%20%3Flanguage%20a%20schema%3ALanguage%20.%0A%20%20%20%20%3Flanguage%20schema%3Aname%20%3Fname%20.%0A%7D%0ALIMIT%2010">Languages (5 entities)</a></li>
                            <li><a href="/sparql?query=PREFIX%20schema%3A%20%3Chttps%3A//schema.org/%3E%0A%0ASELECT%20%3Forganization%20%3Fname%0AWHERE%20%7B%0A%20%20%20%20%3Forganization%20a%20schema%3AOrganization%20.%0A%20%20%20%20%3Forganization%20schema%3Aname%20%3Fname%20.%0A%7D%0ALIMIT%2010">Organizations (1 entity)</a></li>
                        </ul>
                        <p class="description">Elvish languages, groups, and cultural organizations</p>
                    </div>
                </div>
            </div>
            
            <div class="section">
                <h2 class="section-title">Featured Entities</h2>
                <div class="entity-grid">
                    <div class="entity-card" onclick="window.location.href='/resource/Aragorn'">
                        <a href="/resource/Aragorn">Aragorn</a>
                        <p class="description">King of Gondor and Arnor, Ranger of the North</p>
                    </div>
                    <div class="entity-card" onclick="window.location.href='/resource/Gandalf'">
                        <a href="/resource/Gandalf">Gandalf</a>
                        <p class="description">The Grey Wizard, member of the Istari</p>
                    </div>
                    <div class="entity-card" onclick="window.location.href='/resource/Elrond'">
                        <a href="/resource/Elrond">Elrond</a>
                        <p class="description">Half-elven lord of Rivendell</p>
                    </div>
                    <div class="entity-card" onclick="window.location.href='/resource/Card_Alatar_the_Hunter'">
                        <a href="/resource/Card_Alatar_the_Hunter">Alatar the Hunter</a>
                        <p class="description">METW trading card character</p>
                    </div>
                    <div class="entity-card" onclick="window.location.href='/resource/Rivendell'">
                        <a href="/resource/Rivendell">Rivendell</a>
                        <p class="description">Hidden valley and refuge of the Elves</p>
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>"""
    return Response(beautified_html, mimetype='text/html')

@app.route('/sparql', methods=['GET', 'POST'])
def sparql_endpoint():
    """SPARQL query interface with light UI and proper column names"""
    if request.method == 'POST':
        query = request.form.get('query', '') or request.get_json().get('query', '')
    else:
        query = request.args.get('query', '')
    
    # Debug logging
    print(f"SPARQL endpoint called - Method: {request.method}")
    print(f"Query received: {query[:200] if query else 'No query'}")
    print(f"Server graph exists: {server.graph is not None}")
    if server.graph:
        print(f"Graph has {len(server.graph)} triples")
    
    if query and server.graph:
        try:
            print(f"Executing SPARQL query: {query[:100]}...")  # Debug log
            
            # Test a simple query first to ensure graph is working
            test_query = "SELECT (COUNT(*) as ?count) WHERE { ?s ?p ?o }"
            test_results = list(server.graph.query(test_query))
            print(f"Test query result: {test_results}")
            
            # Now execute the actual query
            results = server.graph.query(query)
            result_list = []
            
            # Convert results to list format with proper column handling
            for row in results:
                row_data = []
                for item in row:
                    if item is not None:
                        row_data.append(str(item))
                    else:
                        row_data.append("")
                result_list.append(row_data)
            
            print(f"Query returned {len(result_list)} results")  # Debug log
            
            return Response(
                json.dumps({
                    'results': result_list,
                    'count': len(result_list),
                    'query': query  # Include query for column name extraction
                }, indent=2),
                mimetype='application/json'
            )
        except Exception as e:
            print(f"SPARQL query error: {e}")  # Debug log
            import traceback
            traceback.print_exc()
            return Response(
                json.dumps({
                    'error': str(e),
                    'query': query
                }, indent=2),
                mimetype='application/json',
                status=400
            )
    
    if not server.graph:
        return Response(
            json.dumps({
                'error': 'No RDF graph loaded',
                'message': 'The knowledge graph could not be loaded'
            }, indent=2),
            mimetype='application/json',
            status=500
        )
    
    # Return light UI HTML template directly
    light_ui_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SPARQL Query Interface - Tolkien Knowledge Graph</title>
    <style>
        /* Light UI Theme - White background, black text */
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #ffffff;
            color: #000000;
            line-height: 1.6;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: #ffffff;
            border: 1px solid #e0e0e0;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .header {
            background: #f8f9fa;
            padding: 20px 30px;
            border-bottom: 1px solid #e0e0e0;
            border-radius: 8px 8px 0 0;
        }
        
        .header h1 {
            margin: 0;
            color: #000000;
            font-size: 1.8em;
            font-weight: 600;
        }
        
        .header p {
            margin: 5px 0 0 0;
            color: #666666;
            font-size: 0.95em;
        }
        
        .content {
            padding: 30px;
        }
        
        .query-section {
            margin-bottom: 30px;
        }
        
        .query-section h2 {
            color: #000000;
            font-size: 1.3em;
            margin-bottom: 15px;
            font-weight: 500;
        }
        
        .query-form {
            display: flex;
            flex-direction: column;
            gap: 15px;
        }
        
        .query-textarea {
            width: 100%;
            min-height: 200px;
            padding: 15px;
            border: 1px solid #cccccc;
            border-radius: 4px;
            font-family: 'Courier New', monospace;
            font-size: 14px;
            background-color: #ffffff;
            color: #000000;
            resize: vertical;
            box-sizing: border-box;
        }
        
        .query-textarea:focus {
            outline: none;
            border-color: #007acc;
            box-shadow: 0 0 0 2px rgba(0, 122, 204, 0.2);
        }
        
        .button-group {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
        }
        
        .btn {
            padding: 10px 20px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
            font-weight: 500;
            transition: all 0.2s ease;
            text-decoration: none;
            display: inline-block;
            text-align: center;
        }
        
        .btn-primary {
            background-color: #007acc;
            color: white;
        }
        
        .btn-primary:hover {
            background-color: #005a9e;
        }
        
        .btn-secondary {
            background-color: #f8f9fa;
            color: #000000;
            border: 1px solid #cccccc;
        }
        
        .btn-secondary:hover {
            background-color: #e9ecef;
        }
        
        .examples-section {
            margin-bottom: 30px;
        }
        
        .example-queries {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }
        
        .example-query {
            background: #f8f9fa;
            border: 1px solid #e0e0e0;
            border-radius: 4px;
            padding: 15px;
            cursor: pointer;
            transition: all 0.2s ease;
        }
        
        .example-query:hover {
            background: #e9ecef;
            border-color: #007acc;
        }
        
        .example-query h4 {
            margin: 0 0 8px 0;
            color: #000000;
            font-size: 1em;
        }
        
        .example-query p {
            margin: 0;
            color: #666666;
            font-size: 0.9em;
        }
        
        .results-section {
            margin-top: 30px;
        }
        
        .results-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
            flex-wrap: wrap;
            gap: 10px;
        }
        
        .results-info {
            color: #666666;
            font-size: 0.9em;
        }
        
        .export-buttons {
            display: flex;
            gap: 8px;
        }
        
        .results-table {
            width: 100%;
            border-collapse: collapse;
            background: #ffffff;
            border: 1px solid #e0e0e0;
            border-radius: 4px;
            overflow: hidden;
        }
        
        .results-table th {
            background: #f8f9fa;
            color: #000000;
            font-weight: 600;
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid #e0e0e0;
            font-size: 0.9em;
        }
        
        .results-table td {
            padding: 10px 15px;
            border-bottom: 1px solid #f0f0f0;
            color: #000000;
            font-size: 0.9em;
            word-break: break-all;
            max-width: 300px;
        }
        
        .results-table tr:hover {
            background-color: #f5f5f5;
        }
        
        .results-table tr:last-child td {
            border-bottom: none;
        }
        
        .uri-link {
            color: #007acc;
            text-decoration: none;
        }
        
        .uri-link:hover {
            text-decoration: underline;
        }
        
        .error-message {
            background: #fff5f5;
            border: 1px solid #fed7d7;
            color: #c53030;
            padding: 15px;
            border-radius: 4px;
            margin-top: 15px;
        }
        
        .loading {
            text-align: center;
            padding: 40px;
            color: #666666;
        }
        
        .no-results {
            text-align: center;
            padding: 40px;
            color: #666666;
            background: #f8f9fa;
            border-radius: 4px;
        }
        
        @media (max-width: 768px) {
            body {
                padding: 10px;
            }
            
            .content {
                padding: 20px;
            }
            
            .header {
                padding: 15px 20px;
            }
            
            .results-table {
                font-size: 0.8em;
            }
            
            .results-table th,
            .results-table td {
                padding: 8px 10px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>SPARQL Query Interface</h1>
            <p>Query the Tolkien Gateway Knowledge Graph with proper column names and light UI</p>
        </div>
        
        <div class="content">
            <div class="examples-section">
                <h2>Example Queries</h2>
                <div class="example-queries">
                    <div class="example-query" onclick="loadExample('characters')">
                        <h4>List Characters</h4>
                        <p>Get all characters with proper column names</p>
                    </div>
                    <div class="example-query" onclick="loadExample('cards')">
                        <h4>METW Trading Cards</h4>
                        <p>Query collectible cards with types</p>
                    </div>
                    <div class="example-query" onclick="loadExample('weapons')">
                        <h4>Weapons & Items</h4>
                        <p>Find legendary weapons and artifacts</p>
                    </div>
                    <div class="example-query" onclick="loadExample('locations')">
                        <h4>Locations & Places</h4>
                        <p>Find locations in Middle-earth</p>
                    </div>
                    <div class="example-query" onclick="loadExample('events')">
                        <h4>Events & Battles</h4>
                        <p>Query historical events and battles</p>
                    </div>
                    <div class="example-query" onclick="loadExample('languages')">
                        <h4>Languages & Culture</h4>
                        <p>Explore Tolkien's constructed languages</p>
                    </div>
                    <div class="example-query" onclick="loadExample('relationships')">
                        <h4>Character Relationships</h4>
                        <p>Explore connections between entities</p>
                    </div>
                    <div class="example-query" onclick="loadExample('complex')">
                        <h4>Complex Query</h4>
                        <p>Advanced query with multiple conditions</p>
                    </div>
                </div>
            </div>
            
            <div class="query-section">
                <h2>Enter Your SPARQL Query</h2>
                <form class="query-form" id="sparqlForm">
                    <textarea 
                        class="query-textarea" 
                        id="queryInput" 
                        name="query" 
                        placeholder="Enter your SPARQL query here...&#10;&#10;Example:&#10;PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>&#10;PREFIX schema: <https://schema.org/>&#10;&#10;SELECT ?character_uri ?character_name WHERE {&#10;    ?character_uri a tkg-onto:Character .&#10;    ?character_uri schema:name ?character_name .&#10;} LIMIT 10"
                    ></textarea>
                    
                    <div class="button-group">
                        <button type="submit" class="btn btn-primary">Execute Query</button>
                        <button type="button" class="btn btn-secondary" onclick="clearQuery()">Clear</button>
                        <a href="/" class="btn btn-secondary">← Back to Main</a>
                    </div>
                </form>
            </div>
            
            <div class="results-section" id="resultsSection" style="display: none;">
                <div class="results-header">
                    <div class="results-info" id="resultsInfo"></div>
                    <div class="export-buttons">
                        <button class="btn btn-secondary" onclick="exportResults('json')">Export JSON</button>
                        <button class="btn btn-secondary" onclick="exportResults('csv')">Export CSV</button>
                    </div>
                </div>
                <div id="resultsContainer"></div>
            </div>
        </div>
    </div>

    <script>
        let currentResults = null;
        
        const exampleQueries = {
            characters: `PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
PREFIX schema: <https://schema.org/>

SELECT ?character_uri ?character_name WHERE {
    ?character_uri a tkg-onto:Character .
    ?character_uri schema:name ?character_name .
} LIMIT 15`,
            
            cards: `PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
PREFIX schema: <https://schema.org/>
PREFIX tkg-prop: <http://tolkien-kg.org/property/>

SELECT ?card_uri ?card_name ?card_type WHERE {
    ?card_uri a tkg-onto:Collectible .
    ?card_uri schema:name ?card_name .
    OPTIONAL { ?card_uri tkg-prop:type ?card_type }
} LIMIT 12`,

            weapons: `PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
PREFIX schema: <https://schema.org/>
PREFIX tkg-prop: <http://tolkien-kg.org/property/>

SELECT ?item_uri ?item_name ?item_type WHERE {
    ?item_uri a tkg-onto:Item .
    ?item_uri schema:name ?item_name .
    OPTIONAL { ?item_uri tkg-prop:type ?item_type }
} LIMIT 10`,
            
            locations: `PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
PREFIX schema: <https://schema.org/>

SELECT ?location_uri ?location_name WHERE {
    ?location_uri a tkg-onto:Location .
    ?location_uri schema:name ?location_name .
} LIMIT 10`,

            events: `PREFIX schema: <https://schema.org/>
PREFIX tkg-prop: <http://tolkien-kg.org/property/>

SELECT ?event_uri ?event_name ?event_description WHERE {
    ?event_uri a schema:Event .
    ?event_uri schema:name ?event_name .
    OPTIONAL { ?event_uri schema:description ?event_description }
} LIMIT 8`,

            languages: `PREFIX schema: <https://schema.org/>
PREFIX tkg-prop: <http://tolkien-kg.org/property/>

SELECT ?language_uri ?language_name ?language_family WHERE {
    ?language_uri a schema:Language .
    ?language_uri schema:name ?language_name .
    OPTIONAL { ?language_uri tkg-prop:languageFamily ?language_family }
} LIMIT 8`,
            
            relationships: `PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
PREFIX schema: <https://schema.org/>
PREFIX tkg-prop: <http://tolkien-kg.org/property/>

SELECT ?subject_name ?relationship ?object_name WHERE {
    ?subject a tkg-onto:Character .
    ?subject schema:name ?subject_name .
    ?subject ?relationship ?object .
    ?object schema:name ?object_name .
    FILTER(?relationship != <http://www.w3.org/1999/02/22-rdf-syntax-ns#type>)
} LIMIT 10`,

            complex: `PREFIX tkg-onto: <http://tolkien-kg.org/ontology/>
PREFIX schema: <https://schema.org/>
PREFIX tkg-prop: <http://tolkien-kg.org/property/>

SELECT ?character_name ?item_name ?location_name WHERE {
    ?character a tkg-onto:Character .
    ?character schema:name ?character_name .
    ?character tkg-prop:hasItem ?item .
    ?item schema:name ?item_name .
    ?character tkg-prop:livesIn ?location .
    ?location schema:name ?location_name .
} LIMIT 5`
        };
        
        function loadExample(type) {
            document.getElementById('queryInput').value = exampleQueries[type];
        }
        
        function clearQuery() {
            document.getElementById('queryInput').value = '';
            document.getElementById('resultsSection').style.display = 'none';
        }
        
        function formatURI(uri) {
            if (uri.startsWith('http://tolkien-kg.org/resource/')) {
                const entityId = uri.replace('http://tolkien-kg.org/resource/', '');
                return `<a href="/resource/${entityId}" class="uri-link">${entityId}</a>`;
            }
            return uri;
        }
        
        function displayResults(data) {
            const container = document.getElementById('resultsContainer');
            const info = document.getElementById('resultsInfo');
            
            console.log('Displaying results:', data); // Debug log
            
            if (!data || !data.results || data.results.length === 0) {
                container.innerHTML = '<div class="no-results">No results found for your query.</div>';
                info.textContent = 'No results';
                return;
            }
            
            // Extract column names from the first result
            const columnCount = data.results[0].length;
            const columnNames = [];
            
            // Generate proper column names based on query variables
            const query = document.getElementById('queryInput').value;
            const variableMatches = query.match(/SELECT\\s+([^{]+)/i);
            
            if (variableMatches) {
                const selectClause = variableMatches[1].trim();
                const variables = selectClause.split(/\\s+/).filter(v => v.startsWith('?'));
                
                for (let i = 0; i < columnCount; i++) {
                    if (variables[i]) {
                        // Convert ?variable_name to "Variable Name"
                        const cleanName = variables[i].substring(1).replace(/_/g, ' ');
                        columnNames.push(cleanName.charAt(0).toUpperCase() + cleanName.slice(1));
                    } else {
                        columnNames.push(`Column ${i + 1}`);
                    }
                }
            } else {
                // Fallback to generic column names
                for (let i = 0; i < columnCount; i++) {
                    columnNames.push(`Column ${i + 1}`);
                }
            }
            
            // Build table
            let html = '<table class="results-table"><thead><tr>';
            columnNames.forEach(name => {
                html += `<th>${name}</th>`;
            });
            html += '</tr></thead><tbody>';
            
            data.results.forEach(row => {
                html += '<tr>';
                row.forEach(cell => {
                    const cellValue = cell || '';
                    const formattedCell = cellValue.startsWith('http://') ? formatURI(cellValue) : cellValue;
                    html += `<td>${formattedCell}</td>`;
                });
                html += '</tr>';
            });
            
            html += '</tbody></table>';
            container.innerHTML = html;
            info.textContent = `${data.results.length} results found`;
        }
        
        function exportResults(format) {
            if (!currentResults) return;
            
            const query = document.getElementById('queryInput').value;
            const variableMatches = query.match(/SELECT\\s+([^{]+)/i);
            let columnNames = [];
            
            if (variableMatches) {
                const selectClause = variableMatches[1].trim();
                const variables = selectClause.split(/\\s+/).filter(v => v.startsWith('?'));
                columnNames = variables.map(v => v.substring(1).replace(/_/g, ' '));
            }
            
            if (format === 'json') {
                const blob = new Blob([JSON.stringify(currentResults, null, 2)], {type: 'application/json'});
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'sparql_results.json';
                a.click();
            } else if (format === 'csv') {
                let csv = columnNames.join(',') + '\\n';
                currentResults.results.forEach(row => {
                    csv += row.map(cell => `"${(cell || '').replace(/"/g, '""')}"`).join(',') + '\\n';
                });
                const blob = new Blob([csv], {type: 'text/csv'});
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'sparql_results.csv';
                a.click();
            }
        }
        
        document.getElementById('sparqlForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const query = document.getElementById('queryInput').value.trim();
            if (!query) return;
            
            const resultsSection = document.getElementById('resultsSection');
            const container = document.getElementById('resultsContainer');
            
            resultsSection.style.display = 'block';
            container.innerHTML = '<div class="loading">Executing query...</div>';
            
            try {
                const response = await fetch('/sparql', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ query: query })
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    currentResults = data;
                    displayResults(data);
                } else {
                    container.innerHTML = `<div class="error-message">Error: ${data.error || 'Unknown error occurred'}</div>`;
                }
            } catch (error) {
                container.innerHTML = `<div class="error-message">Network error: ${error.message}</div>`;
            }
        });
    </script>
</body>
</html>"""
    
    return Response(light_ui_html, mimetype='text/html')

@app.route('/debug')
def debug_info():
    """Debug information about the loaded graph"""
    info = {
        'graph_loaded': server.graph is not None,
        'triple_count': len(server.graph) if server.graph else 0,
        'kg_file': str(server.kg_file),
        'file_exists': server.kg_file.exists(),
        'namespaces': list(get_namespace_bindings().keys())
    }
    
    if server.graph:
        # Get some sample triples
        sample_triples = []
        count = 0
        for s, p, o in server.graph:
            if count < 5:
                sample_triples.append({
                    'subject': str(s),
                    'predicate': str(p), 
                    'object': str(o)
                })
                count += 1
            else:
                break
        info['sample_triples'] = sample_triples
    
    return Response(
        json.dumps(info, indent=2),
        mimetype='application/json'
    )

if __name__ == '__main__':
    app.run(debug=True, port=5001)