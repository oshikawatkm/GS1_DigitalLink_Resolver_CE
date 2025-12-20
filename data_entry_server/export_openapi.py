#!/usr/bin/env python3
"""
Export OpenAPI specification to JSON and YAML files
"""
import json
import sys
import os

# Add the src directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src import create_app

def export_openapi():
    """Export OpenAPI specification to JSON and YAML files"""
    app = create_app()

    with app.app_context():
        # Get the API object from the blueprint
        api_blueprint = app.blueprints['api']

        # Flask-RESTX stores the API in the blueprint's 'restx_doc' attribute
        # We need to access it through the app's extensions
        from flask import current_app

        # Get the OpenAPI spec as a dictionary
        spec = None
        for ext_name, ext_obj in app.extensions.items():
            if hasattr(ext_obj, '__schema__'):
                spec = ext_obj.__schema__
                break

        if spec is None:
            # Alternative method: use the api namespace directly
            from data_entry_namespace import data_entry_namespace
            from flask_restx import Api

            # Create a temporary API to get the schema
            temp_api = Api(
                version='3.0',
                title='GS1 Digital Link Resolver - Data Entry API'
            )
            temp_api.add_namespace(data_entry_namespace)
            spec = temp_api.__schema__

        # Export to JSON
        json_path = os.path.join(os.path.dirname(__file__), 'openapi.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(spec, f, indent=2, ensure_ascii=False)
        print(f"OpenAPI JSON exported to: {json_path}")

        # Export to YAML
        try:
            import yaml
            yaml_path = os.path.join(os.path.dirname(__file__), 'openapi.yaml')
            with open(yaml_path, 'w', encoding='utf-8') as f:
                yaml.dump(spec, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
            print(f"OpenAPI YAML exported to: {yaml_path}")
        except ImportError:
            print("PyYAML not installed. Skipping YAML export. Install with: pip install pyyaml")

if __name__ == '__main__':
    export_openapi()
