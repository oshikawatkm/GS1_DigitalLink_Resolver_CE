import os

from flask import request, jsonify, abort
from flask_restx import Namespace, Resource, Api, fields
from functools import wraps
import logging
import data_entry_logic
from werkzeug.exceptions import UnsupportedMediaType
from models.request_models import register_models

data_entry_namespace = Namespace(
    '',
    description='GS1 Digital Link Resolver Data Entry API - Manage resolver data'
)

logger = logging.getLogger(__name__)

api = Api()

# Register API models for Swagger documentation
models = register_models(data_entry_namespace)


class TokenResource(Resource):
    @staticmethod
    def is_auth_token_ok():
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return {'result': False, 'message': "Missing Authorization Header"}

        # Remove 'Bearer ' from the start of the auth_header to get the token
        session_token = auth_header.replace('Bearer ', '')
        if session_token == os.environ.get('SESSION_TOKEN'):
            return {'result': True, 'message': "Token is valid"}

        return {'result': False, 'message': "Token is invalid"}


@data_entry_namespace.route('/heartbeat')
class HeartBeat(TokenResource):
    @data_entry_namespace.doc(
        description='''
        Health check endpoint for the Data Entry API.

        **Purpose:**
        - Verify that the data entry server is operational
        - Monitor service availability
        - Use in health check scripts and monitoring systems

        **No authentication required** for this endpoint.

        **Returns:** JSON object with message "Server is running!"
        ''',
        responses={
            200: 'Server is running'
        }
    )
    def get(self):
        """Health check - Verify data entry server is running"""
        return {'response_message': 'Server is running!'}, 200


@data_entry_namespace.route('/new')
class NewDocOperations(TokenResource):
    @data_entry_namespace.doc(
        description='''
        Register new GS1 Digital Link data in the resolver.

        **Authentication:** Required - Include `Authorization: Bearer <token>` header

        **Request Body:**
        Submit an array of document entries. Each entry can be:
        - GTIN-only (no qualifiers)
        - GTIN with specific qualifiers (lot number, serial number)
        - GTIN with template variables for dynamic resolution

        **Important Notes:**
        - Multiple entries with the same anchor are allowed (for different qualifiers)
        - Use template variables (e.g., `{serialnumber}`, `{lotnumber}`) for dynamic values
        - All entries are registered atomically
        - If the anchor already exists, it will be overwritten

        **Example Request Body:**
        ```json
        [
            {
                "anchor": "/01/09506000134376",
                "itemDescription": "Product (GTIN-only)",
                "defaultLinktype": "gs1:pip",
                "links": [{
                    "linktype": "gs1:pip",
                    "href": "https://example.com/product",
                    "title": "Product Info",
                    "type": "text/html",
                    "hreflang": ["en"]
                }]
            },
            {
                "anchor": "/01/09506000134376",
                "itemDescription": "Product with serial",
                "defaultLinktype": "gs1:certificationInfo",
                "qualifiers": [{"21": "{serialnumber}"}],
                "links": [{
                    "linktype": "gs1:certificationInfo",
                    "href": "https://example.com/cert/{serialnumber}",
                    "title": "Certificate",
                    "type": "application/pdf",
                    "hreflang": ["en"]
                }]
            }
        ]
        ```

        **Common Qualifier AI Codes:**
        - 10: Batch/Lot Number
        - 21: Serial Number
        - 22: Consumer Product Variant (CPV)

        **Example Response Body:**
        ```json
        [
            {
                "entry": "01_09506000134376",
                "result": {
                    "response_status": 201,
                    "data": "Document with id 01_09506000134376 created successfully"
                }
            }
        ]
        ```
        ''',
        responses={
            201: ('Created - Document(s) registered successfully', models['entry_response']),
            400: ('Bad Request - Invalid data format', models['error_response']),
            401: ('Unauthorized - Missing authentication', models['auth_error']),
            403: ('Forbidden - Invalid token', models['auth_error']),
            415: ('Unsupported Media Type - Must be JSON', models['error_response']),
            500: ('Internal Server Error', models['error_response'])
        }
    )
    @data_entry_namespace.expect([models['document_entry']], validate=False)
    @data_entry_namespace.marshal_with(models['entry_response'], as_list=True, code=201, description='Document created successfully')
    def post(self):
        """Create new resolver data entries"""
        try:
            token_result = self.is_auth_token_ok()
            if not token_result['result'] and token_result['message'] == "Missing Authorization Header":
                return token_result['message'], 401
            elif not token_result['result']:
                return token_result['message'], 403

            if not request.is_json:
                return "Request must be in JSON format", 415

            data = request.json
            response_data, http_response_status = data_entry_logic.create_document(data)
            return response_data, http_response_status

        except Exception as e:
            logger.warning('Error creating document: ' + str(e))
            abort(500, description="Error creating document:" + str(e))


@data_entry_namespace.route('/index')
class DocOperationsAll(Resource):
    @data_entry_namespace.doc(
        description='''
        Get an index of all registered documents in the database.

        **Purpose:**
        - List all registered GTINs and identifiers
        - Admin overview of resolver data
        - Data inventory and audit
        - Export list of registered items

        **No authentication required** for this endpoint.

        **Returns:**
        Array of document summaries including:
        - Document ID
        - Anchor (identifier path)
        - Default linktype
        - Item description

        **Use Cases:**
        - Generate reports of registered products
        - Verify data registration
        - Data synchronization checks
        - Inventory management
        ''',
        responses={
            200: ('Success', models['index_response']),
            500: ('Internal Server Error', models['error_response'])
        }
    )
    @data_entry_namespace.marshal_with(models['index_response'], code=200, description='Index retrieved successfully')
    def get(self):
        """Get index of all registered documents"""
        try:
            response_data = data_entry_logic.read_index()
            return response_data, response_data['response_status']

        except Exception as e:
            logger.warning('Error getting document ' + str(e))
            abort(500, description="Error getting document index")


@data_entry_namespace.route('/<anchor_ai_code>/<anchor_ai>')
class DocOperations(TokenResource):
    @data_entry_namespace.doc(
        description='''
        Retrieve a specific document by its identifier.

        **Authentication:** Required

        **Parameters:**
        - anchor_ai_code: GS1 Application Identifier code (e.g., 01 for GTIN)
        - anchor_ai: The identifier value (e.g., 09506000134376)

        **Returns:**
        Complete document including all entries (GTIN-only and with qualifiers)

        **Example:**
        GET /01/09506000134376
        Returns all registered data for GTIN 09506000134376
        ''',
        params={
            'anchor_ai_code': 'GS1 AI code (e.g., 01 for GTIN)',
            'anchor_ai': 'Identifier value'
        },
        responses={
            200: ('Success', models['read_response']),
            401: ('Unauthorized', models['auth_error']),
            403: ('Forbidden', models['auth_error']),
            404: ('Not Found', models['error_response']),
            500: ('Internal Server Error', models['error_response'])
        }
    )
    @data_entry_namespace.marshal_with(models['read_response'], code=200, description='Document retrieved successfully')
    def get(self, anchor_ai_code, anchor_ai):
        """Retrieve a specific document"""
        try:
            token_result = self.is_auth_token_ok()
            if not token_result['result'] and token_result['message'] == "Missing Authorization Header":
                return token_result['message'], 401
            elif not token_result['result']:
                return token_result['message'], 403

            document_id = f'{anchor_ai_code}_{anchor_ai}'
            response_data = data_entry_logic.read_document(document_id)
            return response_data, response_data['response_status']

        except Exception as e:
            logger.warning('Error getting document ' + str(e))
            abort(500, description="Error getting document")

    @data_entry_namespace.doc(
        description='''
        Update an existing document by replacing all its data.

        **Authentication:** Required

        **Request Body:**
        Same format as POST /new - array of document entries

        **Important:**
        - This operation replaces ALL data for the specified identifier
        - All entries (GTIN-only and with qualifiers) must be included
        - Missing entries will be removed
        - Currently equivalent to POST /new (will be enhanced in future versions)

        **Use Cases:**
        - Modify existing links
        - Add new qualifiers to existing GTIN
        - Update item descriptions
        - Change default linktype

        **Example Response Body:**
        ```json
        [
            {
                "entry": "01_09506000134376",
                "result": {
                    "response_status": 201,
                    "data": "Document with id 01_09506000134376 created successfully"
                }
            }
        ]
        ```
        ''',
        params={
            'anchor_ai_code': 'GS1 AI code',
            'anchor_ai': 'Identifier value'
        },
        responses={
            201: ('Created/Updated - Document(s) updated successfully', models['entry_response']),
            400: ('Bad Request', models['error_response']),
            401: ('Unauthorized', models['auth_error']),
            403: ('Forbidden', models['auth_error']),
            415: ('Unsupported Media Type', models['error_response']),
            500: ('Internal Server Error', models['error_response'])
        }
    )
    @data_entry_namespace.expect([models['document_entry']], validate=False)
    @data_entry_namespace.marshal_with(models['entry_response'], as_list=True, code=201, description='Document updated successfully')
    def put(self, anchor_ai_code, anchor_ai):
        """Update an existing document"""
        try:
            token_result = self.is_auth_token_ok()
            if not token_result['result'] and token_result['message'] == "Missing Authorization Header":
                return token_result['message'], 401
            elif not token_result['result']:
                return token_result['message'], 403

            if not request.is_json:
                return "Request must be in JSON format", 415

            data = request.json
            # Currently create and update are the same code - will change in future
            # to enable updating individual links
            response_data, http_response_status = data_entry_logic.create_document(data)
            return response_data, http_response_status

        except Exception as e:
            logger.warning('Error creating account: ' + str(e))
            abort(500, description="Error updating document:" + str(e))

    @data_entry_namespace.doc(
        description='''
        Delete a document and all its associated data.

        **Authentication:** Required

        **Warning:**
        - This operation is **irreversible**
        - Deletes ALL entries for the specified identifier
        - Includes GTIN-only and all qualifier-specific entries
        - The identifier will no longer be resolvable

        **Use Cases:**
        - Remove discontinued products
        - Clean up test data
        - Data maintenance and cleanup

        **Example:**
        DELETE /01/09506000134376
        Removes all data for GTIN 09506000134376
        ''',
        params={
            'anchor_ai_code': 'GS1 AI code',
            'anchor_ai': 'Identifier value'
        },
        responses={
            200: ('Success - Document deleted', models['success_response']),
            401: ('Unauthorized', models['auth_error']),
            403: ('Forbidden', models['auth_error']),
            404: ('Not Found', models['error_response']),
            500: ('Internal Server Error', models['error_response'])
        }
    )
    @data_entry_namespace.marshal_with(models['success_response'], code=200, description='Document deleted successfully')
    def delete(self, anchor_ai_code, anchor_ai):
        """Delete a document"""
        try:
            token_result = self.is_auth_token_ok()
            if not token_result['result'] and token_result['message'] == "Missing Authorization Header":
                return token_result['message'], 401
            elif not token_result['result']:
                return token_result['message'], 403

            document_id = f'{anchor_ai_code}_{anchor_ai}'
            response_data = data_entry_logic.delete_document(document_id)
            return response_data, response_data['response_status']

        except Exception as e:
            logger.warning('Error deleting document: ' + str(e))
            abort(450, description="Error deleting document")


@data_entry_namespace.route('/<anchor_ai_code>/<anchor_ai>/<path:extra_segments>')
class DocOperations(TokenResource):
    @api.doc(description="Retrieve a document using its anchor")
    def get(self, anchor_ai_code, anchor_ai, extra_segments):
        try:
            token_result = self.is_auth_token_ok()
            if not token_result['result'] and token_result['message'] == "Missing Authorization Header":
                return token_result['message'], 401
            elif not token_result['result']:
                return token_result['message'], 403

            document_id = data_entry_logic.convert_path_to_document_id(f"/{anchor_ai_code}/{anchor_ai}/{extra_segments}")
            response_data = data_entry_logic.read_document(document_id)
            return response_data, response_data['response_status']

        except Exception as e:
            logger.warning('Error getting document ' + str(e))
            abort(500, description="Error getting document")