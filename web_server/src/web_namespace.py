import json
import logging
import os

from flask import request, abort, Response, send_from_directory, jsonify, make_response
from flask_restx import Namespace, Resource, Api, fields

import web_logic
import web_db

web_namespace = Namespace(
    '',
    description='GS1 Digital Link Resolver API - Resolve GS1 identifiers to web resources'
)
static_folder_path = os.path.join(os.getcwd(), 'public')

logger = logging.getLogger(__name__)

api = Api()

# API Models for Swagger documentation
link_model = web_namespace.model('Link', {
    'linktype': fields.String(required=True, description='GS1 linktype (e.g., gs1:pip, gs1:certificationInfo)', example='gs1:pip'),
    'href': fields.String(required=True, description='Target URL', example='https://example.com/product'),
    'title': fields.String(required=True, description='Human-readable link title', example='Product Information'),
    'type': fields.String(description='MIME type of the target resource', example='text/html'),
    'hreflang': fields.List(fields.String, description='Language tags (BCP-47)', example=['en', 'ja']),
    'context': fields.List(fields.String, description='Context tags', example=['consumer', 'trade'])
})

linkset_entry_model = web_namespace.model('LinksetEntry', {
    'anchor': fields.String(required=True, description='GS1 Digital Link anchor (identifier path)', example='/01/09506000134376'),
    'itemDescription': fields.String(description='Description of the identified item', example='Water Bottle 500ml'),
    'links': fields.List(fields.Nested(link_model), description='Array of links for this identifier')
})

document_model = web_namespace.model('Document', {
    '_id': fields.String(description='Document ID', example='01_09506000134376'),
    'defaultLinktype': fields.String(description='Default linktype for this identifier', example='gs1:pip'),
    'data': fields.List(fields.Raw, description='Array of linkset entries with qualifiers')
})

all_documents_response = web_namespace.model('AllDocumentsResponse', {
    'count': fields.Integer(description='Total number of documents', example=5),
    'documents': fields.List(fields.Nested(document_model), description='Array of all registered documents')
})

error_response = web_namespace.model('ErrorResponse', {
    'error': fields.String(description='Error message', example='Document not found')
})


@web_namespace.route('/favicon.ico')
class Favicon(Resource):
    def get(self):
        """
        Serve the favicon.ico file.
        """
        return send_from_directory(static_folder_path, 'favicon.ico')

    def options(self):
        """
        Handle unsupported HTTP methods gracefully for /favicon.ico.
        """
        return {'error': 'Method not allowed'}, 405


@web_namespace.route('/robots.txt')
class RobotsTxt(Resource):
    def get(self):
        """
        Serve the robots.txt file.
        """
        return send_from_directory(static_folder_path, 'robots.txt')

    def options(self):
        """
        Handle unsupported HTTP methods gracefully for /robots.txt.
        """
        return {'error': 'Method not allowed'}, 405


@web_namespace.route('/heartbeat')
class Heartbeat(Resource):
    @web_namespace.doc(
        description='''
        Health check endpoint to verify that the resolver server is running and responding.

        **Use Cases:**
        - Monitoring and alerting systems
        - Load balancer health checks
        - Service availability verification
        - Uptime monitoring

        Returns a simple JSON response with status 200 when the server is operational.

        **Response:** JSON object with message "Server is running!"
        ''',
        responses={
            200: 'Server is running'
        }
    )
    def get(self):
        """Health check - Verify server is running"""
        return jsonify({'response_message': 'Server is running!'}), 200

    @web_namespace.doc(description='HEAD request for health check (no response body)')
    def head(self):
        """Health check HEAD request"""
        response = make_response('', 200)
        return response

    @web_namespace.doc(description='Get allowed HTTP methods')
    def options(self):
        """OPTIONS - Get allowed methods"""
        return {'error': 'Method not allowed'}, 405


@web_namespace.route('/all')
class AllDocuments(Resource):
    @web_namespace.doc(
        description='''
        Retrieve all registered documents from the GS1 Digital Link Resolver database.

        This endpoint returns the complete dataset of all registered GS1 identifiers and their associated link information.
        Useful for administrative purposes, data export, or synchronization with other systems.

        **Use Cases:**
        - Export all resolver data for backup
        - Synchronize with external systems
        - Administrative overview of registered identifiers
        - Data analysis and reporting
        ''',
        responses={
            200: ('Success', all_documents_response),
            500: ('Internal Server Error', error_response)
        }
    )
    @web_namespace.marshal_with(all_documents_response, code=200, description='Successfully retrieved all documents')
    def get(self):
        """Get all registered documents"""
        try:
            result = web_db.read_all_documents()

            if result['response_status'] != 200:
                return {'error': result.get('error', 'Unknown error')}, result['response_status']

            return {
                'count': result['count'],
                'documents': result['data']
            }, 200

        except Exception as e:
            logger.warning('Error getting all documents: ' + str(e))
            abort(500, description="Error getting all documents")

    @web_namespace.doc(description='Get allowed HTTP methods for this endpoint')
    def options(self):
        """OPTIONS - Get allowed methods"""
        return {'message': 'GET, OPTIONS methods are allowed'}, 200


@web_namespace.route('/<non_gs1dl_request>')
class DocOperationsNonGS1DigitalLinkRequest(Resource):
    @web_namespace.doc(
        description='''
        Process compressed GS1 Digital Links and other non-standard requests.

        **Compressed GS1 Digital Links:**
        This endpoint handles compressed/shortened GS1 Digital Links that use base64url encoding.
        The resolver automatically decompresses them and resolves to the appropriate resource.

        **How Compression Works:**
        - Standard: https://example.com/01/09506000134376/21/ABC123
        - Compressed: https://example.com/AQnO2IRCICDKWcnpqQs6QiOu2_A

        The compressed format significantly reduces URL length, making it suitable for:
        - QR codes with limited capacity
        - NFC tags
        - Data Matrix codes
        - URLs shared via SMS or messaging apps

        **Supported Operations:**
        - Automatic decompression of compressed GS1 Digital Links
        - Resolution to target resources
        - All query parameters supported (linkType, compress, etc.)
        ''',
        params={
            'non_gs1dl_request': 'Compressed GS1 Digital Link or other request path'
        },
        responses={
            200: 'Success - Returns linkset or link information',
            307: 'Temporary Redirect',
            400: 'Bad Request - Invalid compressed link or syntax',
            404: 'Not Found',
            500: 'Internal Server Error'
        }
    )
    def get(self, non_gs1dl_request):
        response = self._handle_request(non_gs1dl_request)
        return response

    def head(self, non_gs1dl_request):
        response_tuple = self._handle_request(non_gs1dl_request)

        # If the response from GET is a tuple, unpack it
        if isinstance(response_tuple, tuple):
            response_data, status_code = response_tuple
            response = make_response(response_data, status_code)
        else:
            response = make_response(response_tuple)
        return response

    def options(self, non_gs1dl_request=None):
        """
        Handle HTTP OPTIONS requests. Returns allowed methods
        """
        # Constructs a response indicating available methods
        response = Response()
        response.headers['Allow'] = 'GET, HEAD, OPTIONS'
        return response

    def _handle_request(self, non_gs1dl_request):
        # Existing processing logic as outlined previously
        try:
            print('NON GS1DL REQUEST: ', non_gs1dl_request)
            decompress_result = web_logic.uncompress_gs1_digital_link(non_gs1dl_request)
            print('DEBUG ==> decompress_result: ', decompress_result)
            if decompress_result['SUCCESS']:
                # Process decompressed result
                anchor_ai_code = list(decompress_result['identifiers'][0].keys())[0]
                anchor_ai = list(decompress_result['identifiers'][0].values())[0]
                identifiers = f'/{anchor_ai_code}/{anchor_ai}'
                doc_id = f'{anchor_ai_code}_{anchor_ai}'
                qualifiers = ['{0}/{1}'.format(list(d.keys())[0], list(d.values())[0]) for d in decompress_result['qualifiers']]
                qualifier_path = '/' + '/'.join(qualifiers) if qualifiers else None
                return _process_response(doc_id, identifiers, qualifier_path or None)
            else:
                return jsonify({'error': decompress_result['error']}), 400

        except Exception as e:
            logger.warning('Error getting document ' + str(e))
            abort(500, description="Error getting document")


@web_namespace.route('/<anchor_ai_code>/<anchor_ai>')
class DocOperationsIdentifiersOnly(Resource):
    @web_namespace.doc(
        description='''
        Resolve a GS1 Digital Link with identifier only (no qualifiers).

        **Supported AI Codes:**
        - 01: GTIN (Global Trade Item Number)
        - 414: GLN (Global Location Number)
        - 8003: GRAI (Global Returnable Asset Identifier)
        - 8004: GIAI (Global Individual Asset Identifier)
        - And other GS1 Application Identifiers

        **Query Parameters:**
        - `linkType`: Specify the link type to resolve (e.g., gs1:pip, gs1:certificationInfo)
        - `linkType=linkset`: Return all available links in linkset format
        - `compress`: Request compressed GS1 Digital Link in response

        **Examples:**
        - GET /01/09506000134376 - Resolve GTIN to default link
        - GET /01/09506000134376?linkType=gs1:pip - Resolve to product information page
        - GET /01/09506000134376?linkType=linkset - Get all available links
        ''',
        params={
            'anchor_ai_code': 'GS1 Application Identifier code (e.g., 01 for GTIN)',
            'anchor_ai': 'The identifier value'
        },
        responses={
            200: 'Success - Returns linkset or link information',
            307: 'Temporary Redirect - Redirects to the target URL',
            400: 'Bad Request - Invalid GS1 Digital Link syntax',
            404: 'Not Found - No document found for the specified identifier',
            500: 'Internal Server Error'
        }
    )
    def get(self, anchor_ai_code, anchor_ai):
        try:
            # Ensure that a Resolver Description File is returned
            if anchor_ai_code == '.well-known' and anchor_ai == 'gs1resolver':
                return send_from_directory(static_folder_path, 'gs1resolver.json')

            anchor_ai = _confirm_gtin_14(anchor_ai, anchor_ai_code)
            identifiers = f'/{anchor_ai_code}/{anchor_ai}'
            doc_id = f'{anchor_ai_code}_{anchor_ai}'
            print('GS1 identifiers only: ', identifiers)

            # Extract all query strings into a URL-compatible string
            query_strings = _extract_query_strings(request)

            compress = request.args.get('compress', None)
            return _process_response(doc_id, identifiers, compress=compress, query_strings=query_strings)

        except Exception as e:
            logger.warning('Error getting document ' + str(e))
            abort(500, description="Error getting document")

    def head(self, anchor_ai_code, anchor_ai):
        # Reuse the get logic to construct a proper Response object
        response_tuple = self.get(anchor_ai_code, anchor_ai)

        # If the response from GET is a tuple, unpack it
        if isinstance(response_tuple, tuple):
            response_data, status_code = response_tuple
            response = make_response(response_data, status_code)
        else:
            response = make_response(response_tuple)

        # Clear the body for the HEAD request
        response.data = ''
        return response

    def options(self, anchor_ai_code=None, anchor_ai=None):
        # Response with allowed methods
        response = Response()
        response.headers['Allow'] = 'GET, HEAD, OPTIONS'
        return response


@web_namespace.route('/<anchor_ai_code>/<anchor_ai>/<path:extra_segments>')
class DocOperationsResource(Resource):
    @web_namespace.doc(
        description='''
        Resolve a GS1 Digital Link with qualifiers (lot number, serial number, etc.).

        **Qualifiers (AI Codes):**
        - 10: Batch/Lot Number
        - 21: Serial Number
        - 22: CPV (Consumer Product Variant)
        - Multiple qualifiers can be combined (e.g., /01/GTIN/10/LOT123/21/SERIAL456)

        **Query Parameters:**
        - `linkType`: Specify the link type to resolve
        - `linkType=linkset`: Return all available links including both GTIN-only and qualifier-specific links
        - `compress`: Request compressed GS1 Digital Link in response

        **Examples:**
        - GET /01/09506000134376/21/ABC123 - Resolve GTIN with serial number
        - GET /01/09506000134376/10/LOT123 - Resolve GTIN with lot number
        - GET /01/09506000134376/21/ABC123?linkType=linkset - Get all links for GTIN and serial
        - GET /01/09506000134376/10/LOT123/21/SER456 - Multiple qualifiers

        **Important:**
        When `linkType=linkset` is specified with qualifiers, the response includes:
        1. Links for the GTIN-only (no qualifiers)
        2. Links specific to the qualified identifier (with lot/serial)
        ''',
        params={
            'anchor_ai_code': 'GS1 Application Identifier code (e.g., 01 for GTIN)',
            'anchor_ai': 'The identifier value',
            'extra_segments': 'Qualifier path (e.g., 21/ABC123 for serial number)'
        },
        responses={
            200: 'Success - Returns linkset or link information',
            307: 'Temporary Redirect - Redirects to the target URL',
            400: 'Bad Request - Invalid GS1 Digital Link syntax',
            404: 'Not Found - No document found for the specified identifier',
            500: 'Internal Server Error'
        }
    )
    def get(self, anchor_ai_code, anchor_ai, extra_segments=None):
        try:
            # Process the extra segments
            # This will include everything after the anchor_ai, such as 'foo', qualifiers, etc.
            print("Extra segments:", extra_segments)

            anchor_ai = _confirm_gtin_14(anchor_ai, anchor_ai_code)
            identifiers = f'/{anchor_ai_code}/{anchor_ai}'
            doc_id = f'{anchor_ai_code}_{anchor_ai}'

            if extra_segments:
                qualifier_path = f'/{extra_segments}'
            else:
                qualifier_path = ''

            print('Processed identifiers and qualifiers:', identifiers + qualifier_path)

            # Extract all query strings into a URL-compatible string
            query_strings = _extract_query_strings(request)

            compress = request.args.get('compress', None)
            return _process_response(doc_id, identifiers, qualifier_path=qualifier_path, compress=compress, query_strings=query_strings)

        except Exception as e:
            logger.warning('Error getting document: ' + str(e))
            abort(500, description="Error getting document")

    def head(self, anchor_ai_code, anchor_ai, extra_segments=None):
        response_tuple = self.get(anchor_ai_code, anchor_ai, extra_segments)
        if isinstance(response_tuple, tuple):
            response_data, status_code = response_tuple
            response = make_response(response_data, status_code)
        else:
            response = make_response(response_tuple)

        response.data = ''
        return response

    def options(self, anchor_ai_code=None, anchor_ai=None, extra_segments=None):
        response = Response()
        response.headers['Allow'] = 'GET, HEAD, OPTIONS'
        return response


# This function is used to extract the query strings from the request and return them as a list of parameters
# as well obtain the three contexts that are used in the web_logic.py file. Note that the decision to
# return a linkset rather than attempt a 307 redirect is made here by setting the linkset_requested variable
# should the 'Accept' header contain 'application/linkset+json' or 'application/json'
def _get_request_parameters():
    query_strings = request.args

    # do we have a 'linktype' query string? Bear in mind it might be in mixed case such as 'linkType'
    # so we will need to parse the list looking for a match where we compare lowercase values
    linktype = next((value for key, value in query_strings.items() if key.lower() == 'linktype'), None)

    # is 'context' in the query string? Do the same as for linkype to avoid case mismatch.
    context = next((value for key, value in query_strings.items() if key.lower() == 'context'), None)

    # construct the response_query_string
    response_query_string = '&'.join(f'{key}={value}' for key, value in query_strings.items())

    # do we have an 'accept-language' header?
    accept_language_list = request.headers.get('Accept-Language', 'und').split(',')

    # do we have an 'accept' header?
    if request.headers.get('Accept'):
        media_types_list = request.headers['Accept'].split(',')
        linkset_requested = 'application/linkset+json' in media_types_list or 'application/json' in media_types_list or linktype == 'all' or linktype == 'linkset'
    else:
        media_types_list = None
        linkset_requested = False

    return accept_language_list, context, linktype, media_types_list, linkset_requested


def _confirm_gtin_14(anchor_ai, anchor_ai_code):
    # if the anchor_ai_code is '01' and the length of the anchor_ai is 13, add a leading zero
    # to cope with GRIN-13 entries
    if anchor_ai_code == '01' and len(anchor_ai) == 13:
        anchor_ai = '0' + anchor_ai
    return anchor_ai


def _extract_query_strings(request):
    # Extract all query strings into a URL-compatible string
    query_strings = ''
    for key, value in request.args.items():
        query_strings += f"{key}={value}&"
    # Remove the trailing '&' character
    query_strings = query_strings[:-1]
    return query_strings


def _process_response(doc_id, identifiers, qualifier_path=None, compress=None, query_strings=''):
    accept_language_list, context, linktype, media_types_list, linkset_requested = _get_request_parameters()

    # if compress is present and set to true, we return the compressed version of a
    # compressed GS1 Digital Link
    if compress:
        uncompressed_link = identifiers
        if qualifier_path:
            uncompressed_link += qualifier_path
        print(f'Compressing link {uncompressed_link}...')
        response_data = web_logic.get_compressed_link(uncompressed_link)
        return response_data, 200

    # ... otherwise we search for and process the requested document as normal:
    response_data, link_header = web_logic.read_document(identifiers,
                                            doc_id,
                                            qualifier_path,
                                            linktype,
                                            accept_language_list,
                                            context,
                                            media_types_list,
                                            linkset_requested)


    # if the response status is 400 or greater, we need to return the response_data and the response status
    if response_data['response_status'] >= 400:
        return response_data, response_data['response_status']


    # The final link header entry should be to the JSON-LD context source as requested by the GS1 Resolver
    # Standard document. This is a mandatory requirement.
    link_header += ',<http://www.w3.org/ns/json-ld#context;type=application/ld+json>; rel=http://www.w3.org/ns/json-ld#context; type="text/html"'

    # if the linkset is requested, we need to format thw response to include json-ld
    # and add our document to a 'linkset' property.
    if linkset_requested:
        # We need to include JSON-LD to add context to the response
        response_linkset = web_logic.format_linkset_for_external_use(response_data, identifiers)

        response = Response(
            response=json.dumps(response_linkset),  # Set response data
            status=response_data['response_status'],  # Set status code
        )

    else: # linkset was not requested
        response = Response(
            response=json.dumps(response_data),  # Set response data
            status=response_data['response_status'],  # Set status code
        )



    # add the link header, ensuring will survive over an HTTP 1.0 or 1.1 which allows latin-1 characters only.
    if link_header is not None:
        try:
            response.headers['Link'] = link_header.encode('latin-1').decode('ascii')
        except UnicodeEncodeError:
            response.headers['Link'] = link_header.encode('unicode_escape').decode('ascii')

    # if the accept header is application/json or application/linkset+json, return the response header
    # 'Content-Type with the SAME value as the request 'Accept' header,
    print('Accept header:', request.headers['Accept'])
    if 'application/json' in request.headers['Accept'] or 'application/linkset+json' in request.headers['Accept']:
        response.headers['Content-Type'] = request.headers['Accept']
        return response


    # If response_data['status'] is 307, we need to return a redirect response
    if response_data['response_status'] == 307:
        response.headers['Location'] = response_data['data']['href']
        # if we have any query_strings then we need to append them to response.headers['Location']:
        if query_strings:
            response.headers['Location'] += '?' + query_strings

        return response

    elif response_data['response_status'] == 300:
        return {'linkset': response_data['data']}, 300

    return response
