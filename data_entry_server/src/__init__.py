import time

from flask_restx import Api
from flask import Flask, url_for
from flask import Blueprint
from flask_cors import CORS  # new
import logging
import os
from dotenv import load_dotenv
from data_entry_namespace import data_entry_namespace
from mongo_db_init import mongo, init_mongo


def create_app(test_config=None):
    # create and configure the app
    app = Flask(__name__, instance_relative_config=True, static_folder='public')
    CORS(app)  # enable CORS

    mongo_url = os.getenv('MONGO_URI', "mongodb://gs1resolver:gs1resolver@database-server:27017")
    logging.info(f"Connecting to MongoDB at {mongo_url}")
    print("Connecting to MongoDB at", mongo_url)
    app.config["MONGO_URI"] = mongo_url
    app.config["MONGO_DBNAME"] = "resolver_ce"

    # initialise the MongoDB connection
    init_mongo(app)
    resolver_db = mongo.cx['resolver_ce']
    print('database set up: ', resolver_db)
    resolver_coll = resolver_db['gs1resolver']
    print('create_app() - collection set up: ', resolver_coll)

    # prints server host and port
    print(f"Server info: {mongo.cx.server_info()}")
    # Print out the database used in MongoClient
    print("Database is:", mongo.cx.database)

    # now test write a document to Mongo
    resolver_coll.insert_one({"data_entry_test": "data_entry_test"})
    print("Document inserted")
    # now test read the document from Mongo
    print(resolver_coll.find_one({"data_entry_test": "data_entry_test"}))
    print("Document read")
    # now test delete the document from Mongo
    resolver_coll.delete_one({"data_entry_test": "data_entry_test"})
    print("Document deleted")


    with app.app_context():
        # setting up a blueprint for your API routes
        api_blueprint = Blueprint('api', __name__, url_prefix='/api')

        # Define authentication schemes for Swagger UI
        authorizations = {
            'Bearer': {
                'type': 'apiKey',
                'in': 'header',
                'name': 'Authorization',
                'description': 'Type in the *\'Value\'* input box below: **\'Bearer &lt;JWT&gt;\'**, where JWT is the token from your authentication endpoint. Example: **Bearer secret**'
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

Most endpoints require authentication using a Bearer token:
```
Authorization: Bearer <your-token>
```

The token is configured via the `SESSION_TOKEN` environment variable.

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
