#!/usr/bin/env python3
"""
Generate OpenAPI specification files for both servers
Usage: python generate_openapi.py
"""
import json
import sys
import os

def generate_data_entry_openapi():
    """Generate OpenAPI spec for data entry server"""
    # Add data_entry_server/src to path
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'data_entry_server', 'src'))

    # Set required environment variables
    os.environ.setdefault('MONGO_URI', 'mongodb://localhost:27017')
    os.environ.setdefault('SESSION_TOKEN', 'dummy')

    try:
        # Import after setting up path
        import __init__ as data_entry_init

        app = data_entry_init.create_app()

        with app.test_request_context():
            # Access the swagger.json through the test client
            client = app.test_client()
            response = client.get('/api/swagger.json')

            if response.status_code == 200:
                spec = response.get_json()

                # Save JSON
                json_path = os.path.join('data_entry_server', 'openapi.json')
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(spec, f, indent=2, ensure_ascii=False)
                print(f"✓ Data Entry Server OpenAPI JSON: {json_path}")

                # Save YAML
                try:
                    import yaml
                    yaml_path = os.path.join('data_entry_server', 'openapi.yaml')
                    with open(yaml_path, 'w', encoding='utf-8') as f:
                        yaml.dump(spec, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
                    print(f"✓ Data Entry Server OpenAPI YAML: {yaml_path}")
                except ImportError:
                    print("  (PyYAML not installed - skipping YAML)")

                return True
            else:
                print(f"✗ Failed to get swagger.json: {response.status_code}")
                return False

    except Exception as e:
        print(f"✗ Error generating data entry OpenAPI: {e}")
        import traceback
        traceback.print_exc()
        return False

def generate_web_openapi():
    """Generate OpenAPI spec for web server"""
    # Reset path
    sys.path = [p for p in sys.path if 'data_entry_server' not in p]
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'web_server', 'src'))

    # Set required environment variables
    os.environ.setdefault('MONGO_URI', 'mongodb://localhost:27017')
    os.environ.setdefault('FQDN', 'localhost')

    try:
        # Import after setting up path
        import __init__ as web_init

        app = web_init.create_app()

        with app.test_request_context():
            # Access the swagger.json through the test client
            client = app.test_client()
            response = client.get('/api/swagger.json')

            if response.status_code == 200:
                spec = response.get_json()

                # Save JSON
                json_path = os.path.join('web_server', 'openapi.json')
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(spec, f, indent=2, ensure_ascii=False)
                print(f"✓ Web Server OpenAPI JSON: {json_path}")

                # Save YAML
                try:
                    import yaml
                    yaml_path = os.path.join('web_server', 'openapi.yaml')
                    with open(yaml_path, 'w', encoding='utf-8') as f:
                        yaml.dump(spec, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
                    print(f"✓ Web Server OpenAPI YAML: {yaml_path}")
                except ImportError:
                    print("  (PyYAML not installed - skipping YAML)")

                return True
            else:
                print(f"✗ Failed to get swagger.json: {response.status_code}")
                return False

    except Exception as e:
        print(f"✗ Error generating web OpenAPI: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("Generating OpenAPI specifications...\n")

    print("1. Data Entry Server:")
    data_entry_ok = generate_data_entry_openapi()

    print("\n2. Web Server:")
    web_ok = generate_web_openapi()

    print("\n" + "="*50)
    if data_entry_ok and web_ok:
        print("✓ All OpenAPI specifications generated successfully!")
    else:
        print("✗ Some specifications failed to generate")
        sys.exit(1)
