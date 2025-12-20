import os

from flask import request, jsonify, abort
from flask_restx import Namespace, Resource, Api, fields
from functools import wraps
import logging
import data_entry_logic
from werkzeug.exceptions import UnsupportedMediaType
from models.request_models import register_models
from jwt_utils import generate_jwt_token, verify_jwt_token

data_entry_namespace = Namespace(
    '',
    description='GS1 Digital Link Resolver Data Entry API - Manage resolver data'
)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)
logger.setLevel(logging.INFO)

api = Api()

# Register API models for Swagger documentation
models = register_models(data_entry_namespace)


# Helper function for authentication check
def check_auth_token():
    """
    Check if the request has a valid JWT Bearer token.
    Accepts tokens in two formats:
    - "Bearer <token>" (standard format)
    - "<token>" (token only, for Swagger UI compatibility)

    Returns a tuple: (is_valid, error_response, status_code)
    """
    auth_header = request.headers.get('Authorization')
    print(f"[AUTH DEBUG] Authorization header: {auth_header[:50] if auth_header else 'None'}...")
    logger.info(f"Authorization header received: {auth_header[:50] if auth_header else 'None'}...")

    if not auth_header:
        print("[AUTH DEBUG] Missing Authorization header")
        logger.warning("Missing Authorization header")
        return False, "Missing Authorization Header", 401

    # Extract token - handle both "Bearer <token>" and "<token>" formats
    token = auth_header.strip()

    # If it starts with "Bearer ", extract the token part
    if token.lower().startswith('bearer '):
        token = token[7:].strip()  # Remove "Bearer " prefix
        print(f"[AUTH DEBUG] Extracted token from 'Bearer <token>' format")
    else:
        print(f"[AUTH DEBUG] Using token without 'Bearer' prefix (Swagger UI format)")

    if not token:
        print("[AUTH DEBUG] Empty token after extraction")
        logger.warning("Empty token after extraction")
        return False, "Invalid Authorization header: token is empty", 401

    print(f"[AUTH DEBUG] Token extracted: {token[:20]}...{token[-20:]}")
    logger.info(f"Token extracted: {token[:20]}...{token[-20:]}")

    # Verify JWT token
    print(f"[AUTH DEBUG] Verifying token...")
    is_valid, payload, error_message = verify_jwt_token(token)

    if not is_valid:
        print(f"[AUTH DEBUG] Token verification FAILED: {error_message}")
        logger.error(f"Token verification failed: {error_message}")
        return False, error_message or "Invalid token", 403

    # Token is valid
    print(f"[AUTH DEBUG] Token verified successfully for user: {payload.get('sub')}")
    logger.info(f"Token verified successfully for user: {payload.get('sub')}")
    return True, None, None


class TokenResource(Resource):
    @staticmethod
    def is_auth_token_ok():
        """
        Check JWT token for TokenResource-based endpoints
        Returns dict with 'result' (bool) and 'message' (str)
        """
        print("[AUTH DEBUG - TokenResource] Checking authentication...")
        is_valid, error_message, status_code = check_auth_token()

        if is_valid:
            print("[AUTH DEBUG - TokenResource] Authentication successful")
            return {'result': True, 'message': "Token is valid"}
        else:
            print(f"[AUTH DEBUG - TokenResource] Authentication failed: {error_message}")
            return {'result': False, 'message': error_message}


@data_entry_namespace.route('/heartbeat')
class HeartBeat(Resource):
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


@data_entry_namespace.route('/auth')
class Authentication(Resource):
    @data_entry_namespace.doc(
        description='''
        Authenticate with username and password to obtain a JWT Bearer token.

        **Purpose:**
        - Obtain a JWT (JSON Web Token) Bearer token for API authentication
        - Use this token in the Authorization header for protected endpoints

        **No authentication required** for this endpoint.

        **Default Credentials:**
        - Username and password are configured via environment variables
        - `DEFAULT_USER_ID` - Default username (default: "admin")
        - `DEFAULT_USER_PASSWORD` - Default password (default: "password")

        **Token Details:**
        - **Type:** JWT (JSON Web Token)
        - **Expiration:** Configurable via `JWT_EXPIRATION_HOURS` (default: 24 hours)
        - **Algorithm:** HS256
        - **Claims:** Includes username, issued-at time, and expiration time

        **How to Use the Token:**
        1. Call this endpoint with valid credentials
        2. Copy the returned JWT token
        3. Use it in the Authorization header: `Authorization: Bearer <token>`
        4. Or use the "Authorize" button in Swagger UI
        5. Obtain a new token when the current one expires

        **Example Request:**
        ```json
        {
            "username": "admin",
            "password": "password"
        }
        ```

        **Example Response:**
        ```json
        {
            "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImlhdCI6MTYxMjM0NTY3OCwiZXhwIjoxNjEyNDMyMDc4fQ.signature",
            "token_type": "Bearer",
            "expires_in": 86400,
            "expires_at": "2025-12-21T16:30:00Z"
        }
        ```

        **Environment Variables Required:**
        - `JWT_SECRET_KEY` - Secret key for signing JWT tokens (REQUIRED)
        - `JWT_EXPIRATION_HOURS` - Token expiration time in hours (default: 24)
        - `DEFAULT_USER_ID` - Default username (default: "admin")
        - `DEFAULT_USER_PASSWORD` - Default password (default: "password")

        **Security Notes:**
        - In production, use strong passwords and secret keys
        - Set `JWT_SECRET_KEY` to a strong random string (at least 32 characters)
        - Tokens automatically expire after the configured time
        - Use HTTPS to protect credentials and tokens in transit
        - Store tokens securely on the client side
        - Never share your `JWT_SECRET_KEY`
        ''',
        responses={
            200: ('Success - Authentication successful', models['auth_response']),
            401: ('Unauthorized - Invalid credentials', models['auth_error']),
            400: ('Bad Request - Missing username or password', models['error_response'])
        }
    )
    @data_entry_namespace.expect(models['auth_request'], validate=True)
    @data_entry_namespace.marshal_with(models['auth_response'], code=200, description='Authentication successful')
    def post(self):
        """Authenticate and obtain Bearer token"""
        try:
            if not request.is_json:
                return {'message': 'Request must be in JSON format'}, 400

            data = request.json

            # Validate required fields
            if 'username' not in data or 'password' not in data:
                return {'message': 'Username and password are required'}, 400

            username = data['username']
            password = data['password']

            # Get credentials from environment variables
            default_user_id = os.environ.get('DEFAULT_USER_ID', 'admin')
            default_user_password = os.environ.get('DEFAULT_USER_PASSWORD', 'password')

            # Validate credentials
            if username == default_user_id and password == default_user_password:
                # Generate JWT token
                try:
                    token_data = generate_jwt_token(username)
                    return token_data, 200
                except Exception as token_error:
                    logger.error(f'Error generating JWT token: {str(token_error)}')
                    return {
                        'message': 'Failed to generate authentication token',
                        'error': str(token_error)
                    }, 500
            else:
                return {'message': 'Invalid username or password'}, 401

        except Exception as e:
            logger.warning('Error during authentication: ' + str(e))
            return {'message': 'Authentication failed: ' + str(e)}, 500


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
class DocOperations(Resource):
    @data_entry_namespace.doc(
        description='''
        Retrieve a specific document by its identifier.

        **No authentication required** for this endpoint.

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
            404: ('Not Found', models['error_response']),
            500: ('Internal Server Error', models['error_response'])
        }
    )
    @data_entry_namespace.marshal_with(models['read_response'], code=200, description='Document retrieved successfully')
    def get(self, anchor_ai_code, anchor_ai):
        """Retrieve a specific document"""
        try:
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
            # Check authentication
            is_valid, error_msg, status_code = check_auth_token()
            if not is_valid:
                return error_msg, status_code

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
            # Check authentication
            is_valid, error_msg, status_code = check_auth_token()
            if not is_valid:
                return error_msg, status_code

            document_id = f'{anchor_ai_code}_{anchor_ai}'
            response_data = data_entry_logic.delete_document(document_id)
            return response_data, response_data['response_status']

        except Exception as e:
            logger.warning('Error deleting document: ' + str(e))
            abort(450, description="Error deleting document")


@data_entry_namespace.route('/<anchor_ai_code>/<anchor_ai>/<path:extra_segments>')
class DocOperationsExtended(Resource):
    @data_entry_namespace.doc(
        description='''
        Retrieve a document using its extended anchor path with qualifiers.

        **No authentication required** for this endpoint.

        This endpoint handles identifiers with multiple qualifiers in the path.
        ''',
        responses={
            200: 'Success',
            404: 'Not Found',
            500: 'Internal Server Error'
        }
    )
    def get(self, anchor_ai_code, anchor_ai, extra_segments):
        """Retrieve a document using extended anchor path"""
        try:
            document_id = data_entry_logic.convert_path_to_document_id(f"/{anchor_ai_code}/{anchor_ai}/{extra_segments}")
            response_data = data_entry_logic.read_document(document_id)
            return response_data, response_data['response_status']

        except Exception as e:
            logger.warning('Error getting document ' + str(e))
            abort(500, description="Error getting document")