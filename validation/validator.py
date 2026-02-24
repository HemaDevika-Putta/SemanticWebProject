"""
SHACL Validation for Tolkien Gateway Knowledge Graph
Validates the RDF data against defined SHACL shapes
"""

from rdflib import Graph
from pyshacl import validate
import json
from pathlib import Path
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TolkienKGValidator:
    """Validator for Tolkien Knowledge Graph using SHACL"""
    
    def __init__(self, kg_file: str = "data/tolkien_kg.ttl", shapes_file: str = "validation/shacl_shapes.ttl"):
        self.kg_file = Path(kg_file)
        self.shapes_file = Path(shapes_file)
        self.data_graph = None
        self.shapes_graph = None
        self._load_graphs()
    
    def _load_graphs(self):
        """Load the knowledge graph and SHACL shapes"""
        if self.kg_file.exists():
            self.data_graph = Graph()
            self.data_graph.parse(str(self.kg_file), format='turtle')
            print(f"Loaded data graph with {len(self.data_graph)} triples")
        else:
            raise FileNotFoundError(f"Knowledge graph file not found: {self.kg_file}")
        
        if self.shapes_file.exists():
            self.shapes_graph = Graph()
            self.shapes_graph.parse(str(self.shapes_file), format='turtle')
            print(f"Loaded shapes graph with {len(self.shapes_graph)} triples")
        else:
            raise FileNotFoundError(f"SHACL shapes file not found: {self.shapes_file}")
    
    def validate(self) -> dict:
        """Validate the knowledge graph against SHACL shapes"""
        print("Running SHACL validation...")
        
        try:
            conforms, results_graph, results_text = validate(
                data_graph=self.data_graph,
                shacl_graph=self.shapes_graph,
                inference='rdfs',
                abort_on_first=False,
                allow_infos=True,
                allow_warnings=True
            )
            
            validation_results = {
                'conforms': conforms,
                'total_violations': 0,
                'violations': [],
                'summary': {}
            }
            
            if not conforms:
                violations = self._parse_violations(results_graph)
                validation_results['violations'] = violations
                validation_results['total_violations'] = len(violations)
                validation_results['summary'] = self._create_summary(violations)
            
            validation_results['results_text'] = results_text
            
            return validation_results
            
        except Exception as e:
            return {
                'error': str(e),
                'conforms': False,
                'total_violations': 0,
                'violations': [],
                'summary': {}
            }
    
    def _parse_violations(self, results_graph: Graph) -> list:
        """Parse SHACL validation results into structured format"""
        violations = []
        
        SH = "http://www.w3.org/ns/shacl#"
        
        query = f"""
        PREFIX sh: <{SH}>
        SELECT ?result ?focusNode ?resultPath ?value ?message ?severity WHERE {{
            ?result a sh:ValidationResult .
            ?result sh:focusNode ?focusNode .
            OPTIONAL {{ ?result sh:resultPath ?resultPath }}
            OPTIONAL {{ ?result sh:value ?value }}
            OPTIONAL {{ ?result sh:resultMessage ?message }}
            OPTIONAL {{ ?result sh:resultSeverity ?severity }}
        }}
        """
        
        for row in results_graph.query(query):
            violation = {
                'focus_node': str(row.focusNode) if row.focusNode else None,
                'result_path': str(row.resultPath) if row.resultPath else None,
                'value': str(row.value) if row.value else None,
                'message': str(row.message) if row.message else "No message",
                'severity': str(row.severity).split('#')[-1] if row.severity else "Violation"
            }
            violations.append(violation)
        
        return violations
    
    def _create_summary(self, violations: list) -> dict:
        """Create summary statistics from violations"""
        summary = {
            'by_severity': {},
            'by_focus_node': {},
            'by_message': {}
        }
        
        for violation in violations:
            severity = violation['severity']
            summary['by_severity'][severity] = summary['by_severity'].get(severity, 0) + 1
            
            focus_node = violation['focus_node']
            if focus_node:
                node_name = focus_node.split('/')[-1]
                summary['by_focus_node'][node_name] = summary['by_focus_node'].get(node_name, 0) + 1
            
            message = violation['message']
            summary['by_message'][message] = summary['by_message'].get(message, 0) + 1
        
        return summary
    
    def generate_report(self, output_file: str = "validation/validation_report.json"):
        """Generate and save validation report"""
        results = self.validate()
        
        output_path = Path(output_file)
        output_path.parent.mkdir(exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n=== VALIDATION REPORT ===")
        print(f"Conforms: {results['conforms']}")
        print(f"Total violations: {results['total_violations']}")
        
        if results['total_violations'] > 0:
            print(f"\nViolations by severity:")
            for severity, count in results['summary'].get('by_severity', {}).items():
                print(f"  {severity}: {count}")
            
            print(f"\nTop violated entities:")
            for entity, count in list(results['summary'].get('by_focus_node', {}).items())[:5]:
                print(f"  {entity}: {count} violations")
            
            print(f"\nMost common issues:")
            for message, count in list(results['summary'].get('by_message', {}).items())[:3]:
                print(f"  {message}: {count} occurrences")
        
        print(f"\nFull report saved to: {output_path}")
        return results

def main():
    """Main validation function"""
    validator = TolkienKGValidator()
    validator.generate_report()

if __name__ == '__main__':
    main()