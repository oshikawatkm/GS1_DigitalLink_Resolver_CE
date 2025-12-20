import time

from flask_restx import Api
from flask import Flask, url_for
from flask import Blueprint
from flask_cors import CORS  # new
import logging
import os
from dotenv import load_dotenv
from data_entry_namespace import data_entry_namespace
from postgres_db_init import init_postgres, get_connection, return_connection
import psycopg2.extras


def create_app(test_config=None):
    # create and configure the app
    app = Flask(__name__, instance_relative_config=True, static_folder='public')
    CORS(app, resources={r"/api/*": {"origins": "*", "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"], "allow_headers": ["Content-Type", "Authorization"]}})  # enable CORS

    # PostgreSQL configuration
    postgres_host = os.getenv('POSTGRES_HOST', 'postgres-service')
    postgres_port = os.getenv('POSTGRES_PORT', '5432')
    postgres_db = os.getenv('POSTGRES_DB', 'resolver_ce')
    postgres_user = os.getenv('POSTGRES_USER', 'gs1resolver')
    postgres_password = os.getenv('POSTGRES_PASSWORD', 'gs1resolver')

    logging.info(f"Connecting to PostgreSQL at {postgres_host}:{postgres_port}/{postgres_db}")
    print(f"Connecting to PostgreSQL at {postgres_host}:{postgres_port}/{postgres_db}")

    app.config["POSTGRES_HOST"] = postgres_host
    app.config["POSTGRES_PORT"] = postgres_port
    app.config["POSTGRES_DB"] = postgres_db
    app.config["POSTGRES_USER"] = postgres_user
    app.config["POSTGRES_PASSWORD"] = postgres_password

    # Initialize the PostgreSQL connection pool
    init_postgres(app)
    print('PostgreSQL connection pool initialized')

    # Test connection
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"PostgreSQL version: {version[0]}")

        # Test write
        test_id = "test_entry"
        cursor.execute(
            "INSERT INTO gs1resolver (id, default_linktype, document) VALUES (%s, %s, %s) "
            "ON CONFLICT (id) DO UPDATE SET document = EXCLUDED.document",
            (test_id, "test", psycopg2.extras.Json({"test": "data"}))
        )
        conn.commit()
        print("Test document inserted")

        # Test read
        cursor.execute("SELECT document FROM gs1resolver WHERE id = %s", (test_id,))
        result = cursor.fetchone()
        print(f"Test document read: {result[0]}")

        # Test delete
        cursor.execute("DELETE FROM gs1resolver WHERE id = %s", (test_id,))
        conn.commit()
        print("Test document deleted")

        cursor.close()
        return_connection(conn)
    except Exception as e:
        print(f"PostgreSQL test failed: {e}")
        if 'conn' in locals() and conn:
            return_connection(conn)
        raise


    with app.app_context():
        # setting up a blueprint for your API routes
        api_blueprint = Blueprint('api', __name__, url_prefix='/api')

        # Define JWT authentication scheme for Swagger UI
        authorizations = {
            'Bearer': {
                'type': 'apiKey',
                'in': 'header',
                'name': 'Authorization',
                'description': '''JWT Bearer Token Authentication

**How to use:**
1. First, call POST /api/auth with your username and password to get a JWT token
2. Copy the token from the response
3. Click the "Authorize" button above
4. Paste ONLY the token (without "Bearer ") in the input box
5. Click "Authorize" then "Close"

**Example token:**
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImlhdCI6MTYxMjM0NTY3OH0...
```

**Note:** The system accepts both formats:
- Just the token (recommended for Swagger UI)
- "Bearer <token>" (standard HTTP format)
'''
            }
        }

        # setting up restx API and binding it with blueprint
        api = Api(
            api_blueprint,
            version='3.0',
            title='GS1 Digital Link Resolver - Data Entry API',
            authorizations=authorizations,
            security='Bearer',
            description='''
## Data Entry API for GS1 Digital Link Resolver

This API enables administrators to manage the data in the GS1 Digital Link Resolver.
Register, update, and delete GS1 identifier data including GTINs, GLNs, and their associated web links.

### Overview

The Data Entry API allows you to:
- **Register** new GS1 identifiers and their links
- **Update** existing identifier data
- **Delete** identifiers that are no longer needed
- **Query** registered data for administration and verification

### Authentication

This API uses **JWT (JSON Web Token)** authentication for protected endpoints.

**Protected Endpoints (require JWT authentication):**
- POST /api/new - Create new data
- PUT /api/{anchor_ai_code}/{anchor_ai} - Update data
- DELETE /api/{anchor_ai_code}/{anchor_ai} - Delete data

**Public Endpoints (no authentication required):**
- GET /api/heartbeat - Health check
- POST /api/auth - Obtain JWT token
- GET /api/index - List all documents
- GET /api/{anchor_ai_code}/{anchor_ai} - Retrieve document

**How to authenticate:**
1. **Get a JWT token** by calling POST /api/auth with your credentials
2. **Use the token** in the Authorization header for protected endpoints:
   ```
   Authorization: Bearer <your-jwt-token>
   ```
3. **Or use Swagger UI:** Click "Authorize" button and paste just the token

**Token Details:**
- Tokens automatically expire after 24 hours (configurable via JWT_EXPIRATION_HOURS)
- Default credentials: username=admin, password=password
- Tokens are signed with JWT_SECRET_KEY for security

### Key Concepts

**Identifiers:**
- GTIN (01): Global Trade Item Number for products
- GLN (414): Global Location Number for locations
- Other GS1 Application Identifiers

**Qualifiers:**
- Batch/Lot Number (10)
- Serial Number (21)
- Consumer Product Variant (22)

**Template Variables:**
Use placeholders like `{serialnumber}` or `{lotnumber}` in links to enable dynamic resolution.

### Common Workflows

**1. Register a new product (GTIN-only):**
```
POST /api/new
[{
  "anchor": "/01/09506000134376",
  "itemDescription": "Water Bottle 500ml",
  "defaultLinktype": "gs1:pip",
  "links": [{...}]
}]
```

**2. Register product with serial numbers:**
```
POST /api/new
[
  {...GTIN-only entry...},
  {
    "anchor": "/01/09506000134376",
    "defaultLinktype": "gs1:certificationInfo",
    "qualifiers": [{"21": "{serialnumber}"}],
    "links": [{
      "linktype": "gs1:certificationInfo",
      "href": "https://example.com/cert/{serialnumber}",
      ...
    }]
  }
]
```

**3. List all registered products:**
```
GET /api/index
```

**4. Update product data:**
```
PUT /api/01/09506000134376
[{...updated entries...}]
```

**5. Delete product:**
```
DELETE /api/01/09506000134376
```

### Best Practices

- Always include both GTIN-only and qualifier-specific entries when relevant
- Use template variables for serial/lot numbers to avoid registering each one individually
- Test with /heartbeat to verify server availability
- Use /index to verify successful registration

### Standards Compliance

- GS1 Digital Link Standard v1.2
- GS1 Web Vocabulary for linktypes
- RFC 8288 (Web Linking)
            ''',
            doc='/docs',  # This enables Swagger UI at /api/docs
            prefix='',
            default='Data Entry Operations',
            default_label='Data Management',
            contact='GS1',
            contact_url='https://www.gs1.org/standards/gs1-digital-link'
        )


        # adding namespace (which contains routes) to api
        api.add_namespace(data_entry_namespace)

        # registering api blueprint to app
        app.register_blueprint(api_blueprint)

    return app
