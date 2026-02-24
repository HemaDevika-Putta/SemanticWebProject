"""
Main runner script for the Tolkien Gateway Knowledge Graph project
Provides a simple interface to run different parts of the pipeline
"""

import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

def run_test():
    """Run the test extraction"""
    print("Running test extraction...")
    from test_extraction import main
    main()

def run_extraction(mode='comprehensive', limit=50, target=100000):
    """Run the main extraction"""
    print(f"Running extraction in {mode} mode...")
    from app import TolkienKGBuilder
    
    builder = TolkienKGBuilder()
    
    if mode == 'sample':
        builder.extract_sample_data(limit)
    elif mode == 'characters':
        builder.extract_third_age_characters(limit)
    elif mode == 'all':
        builder.extract_all_pages(limit)
    elif mode == 'comprehensive':
        builder.extract_comprehensive_data(target)

def run_linked_data():
    """Start the Linked Data server"""
    print("Starting Linked Data server...")
    from linked_data.app import app
    app.run(debug=True, port=5001)

def install_dependencies():
    """Install required Python packages"""
    import subprocess
    print("Installing dependencies...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

def main():
    parser = argparse.ArgumentParser(description='Tolkien Gateway Knowledge Graph Project')
    parser.add_argument('command', choices=['test', 'extract', 'serve', 'install'], 
                       help='Command to run')
    parser.add_argument('--mode', choices=['sample', 'characters', 'all', 'comprehensive'], 
                       default='comprehensive', help='Extraction mode')
    parser.add_argument('--limit', type=int, default=50, 
                       help='Number of pages for sample extraction')
    parser.add_argument('--target', type=int, default=100000,
                       help='Target number of triples for comprehensive extraction')
    
    args = parser.parse_args()
    
    if args.command == 'install':
        install_dependencies()
    elif args.command == 'test':
        run_test()
    elif args.command == 'extract':
        run_extraction(args.mode, args.limit, args.target)
    elif args.command == 'serve':
        run_linked_data()

if __name__ == '__main__':
    main()