"""
API Models for Data Entry Server Swagger Documentation

This module defines request and response models for the GS1 Digital Link Resolver
Data Entry API, providing clear schema definitions for API documentation.
"""

from flask_restx import fields


def register_models(namespace):
    """
    Register all API models with the given namespace for Swagger documentation.

    Args:
        namespace: Flask-RESTX Namespace object

    Returns:
        Dictionary containing all registered models
    """

    # Link Model - Represents a single link in a linkset
    link_model = namespace.model('Link', {
        'linktype': fields.String(
            required=True,
            description='GS1 linktype value (e.g., gs1:pip, gs1:certificationInfo)',
            example='gs1:pip',
            attribute='linktype'
        ),
        'href': fields.String(
            required=True,
            description='Target URL that the Digital Link should resolve to',
            example='https://example.com/products/09506000134369'
        ),
        'title': fields.String(
            required=True,
            description='Human-readable title for this link',
            example='Product information page'
        ),
        'type': fields.String(
            required=False,
            description='MIME type of the target resource (e.g., text/html, application/json, application/pdf)',
            example='text/html'
        ),
        'hreflang': fields.List(
            fields.String,
            required=True,
            description='List of language tags (BCP-47) for which this link is applicable. Use ["und"] for undefined language.',
            example=['en', 'ja']
        ),
        'context': fields.List(
            fields.String,
            required=False,
            description='Optional list of context tags (e.g., consumer, trade, warehouse, recall)',
            example=['consumer', 'online']
        )
    })

    # Qualifier Model - Represents AI qualifiers (lot number, serial number, etc.)
    qualifier_model = namespace.model('Qualifier', {
        '10': fields.String(
            description='Batch/Lot Number (AI 10)',
            example='LOT123'
        ),
        '21': fields.String(
            description='Serial Number (AI 21)',
            example='ABC123'
        ),
        '22': fields.String(
            description='Consumer Product Variant (AI 22)',
            example='VARIANT01'
        )
    })

    # Document Entry Model - Represents a single entry in the document data array
    document_entry_model = namespace.model('DocumentEntry', {
        'anchor': fields.String(
            required=True,
            description='GS1 Digital Link path for the primary identifier. Must start with "/" and include AI code. Examples: /01/09506000134376, /414/9876543210987',
            example='/01/09506000134376'
        ),
        'itemDescription': fields.String(
            required=True,
            description='Free-text description of the identified item',
            example='Water Bottle 500ml'
        ),
        'defaultLinktype': fields.String(
            required=True,
            description='Linktype that should be used as the default when no explicit linktype is requested by the client',
            example='gs1:pip'
        ),
        'qualifiers': fields.List(
            fields.Nested(qualifier_model),
            required=False,
            description='Optional list of qualifier dictionaries (e.g., [{"10": "LOT123"}] for lot number, [{"21": "SER456"}] for serial number). Use template variables like {"21": "{serialnumber}"} for dynamic values.',
            example=[{'10': 'LOT123'}]
        ),
        'links': fields.List(
            fields.Nested(link_model),
            required=True,
            description='Array of links associated with this identifier',
            example=[{
                'linktype': 'gs1:pip',
                'href': 'https://example.com/product',
                'title': 'Product Information',
                'type': 'text/html',
                'hreflang': ['en']
            }]
        )
    })

    # Create/Update Request Model - Array of document entries
    create_request_model = namespace.model('CreateDocumentRequest', {
        'entries': fields.List(
            fields.Nested(document_entry_model),
            required=True,
            description='''
            Array of document entries to register. Each entry can represent:
            - GTIN-only entry (no qualifiers)
            - GTIN with specific qualifier values (e.g., lot number, serial number)
            - GTIN with template variables for dynamic qualifiers

            **Important Notes:**
            - Multiple entries with the same anchor are allowed (for different qualifiers)
            - Template variables (e.g., {serialnumber}, {lotnumber}) enable dynamic resolution
            - All entries in the array are registered/updated together
            ''',
            example=[
                {
                    'anchor': '/01/09506000134376',
                    'itemDescription': 'Product (GTIN-only)',
                    'defaultLinktype': 'gs1:pip',
                    'links': [{
                        'linktype': 'gs1:pip',
                        'href': 'https://example.com/product',
                        'title': 'Product Info',
                        'type': 'text/html',
                        'hreflang': ['en']
                    }]
                },
                {
                    'anchor': '/01/09506000134376',
                    'itemDescription': 'Product with serial number',
                    'defaultLinktype': 'gs1:pip',
                    'qualifiers': [{'21': 'ABC123'}],
                    'links': [{
                        'linktype': 'gs1:certificationInfo',
                        'href': 'https://example.com/cert/ABC123',
                        'title': 'Certification',
                        'type': 'application/pdf',
                        'hreflang': ['en']
                    }]
                }
            ]
        )
    })

    # Result Object Model (nested inside entry)
    result_model = namespace.model('Result', {
        'response_status': fields.Integer(
            description='HTTP status code',
            example=201
        ),
        'data': fields.String(
            description='Success message with document ID',
            example='Document with id 01_09506000134376 created successfully'
        )
    })

    # Entry Response Model
    entry_response_model = namespace.model('EntryResponse', {
        'entry': fields.String(
            description='Document ID that was created/updated',
            example='01_09506000134376'
        ),
        'result': fields.Nested(
            result_model,
            description='Result of the operation'
        )
    })

    # Success Response Model (for backwards compatibility with other endpoints)
    success_response_model = namespace.model('SuccessResponse', {
        'response_status': fields.Integer(
            description='HTTP status code',
            example=200
        ),
        'message': fields.String(
            description='Success message',
            example='Document created successfully'
        ),
        'document_id': fields.String(
            description='ID of the created/updated document',
            example='01_09506000134376'
        )
    })

    # Error Response Model
    error_response_model = namespace.model('ErrorResponse', {
        'response_status': fields.Integer(
            description='HTTP status code',
            example=400
        ),
        'error': fields.String(
            description='Error message describing what went wrong',
            example='Invalid anchor format: must start with /'
        ),
        'details': fields.String(
            description='Additional error details (optional)',
            example='The anchor "/01/INVALID" contains non-numeric characters'
        )
    })

    # Read Document Response Model
    read_response_model = namespace.model('ReadDocumentResponse', {
        'response_status': fields.Integer(
            description='HTTP status code',
            example=200
        ),
        '_id': fields.String(
            description='Document ID',
            example='01_09506000134376'
        ),
        'defaultLinktype': fields.String(
            description='Default linktype for this identifier',
            example='gs1:pip'
        ),
        'data': fields.List(
            fields.Raw,
            description='Array of entries with their linksets and qualifiers'
        )
    })

    # Index Entry Model - Represents a single document in the index
    index_entry_model = namespace.model('IndexEntry', {
        '_id': fields.String(
            description='Document ID',
            example='01_09506000134376'
        ),
        'anchor': fields.String(
            description='GS1 Digital Link anchor',
            example='/01/09506000134376'
        ),
        'defaultLinktype': fields.String(
            description='Default linktype',
            example='gs1:pip'
        ),
        'itemDescription': fields.String(
            description='Item description',
            example='Water Bottle 500ml'
        )
    })

    # Index Response Model
    index_response_model = namespace.model('IndexResponse', {
        'response_status': fields.Integer(
            description='HTTP status code',
            example=200
        ),
        'count': fields.Integer(
            description='Total number of documents',
            example=5
        ),
        'documents': fields.List(
            fields.Nested(index_entry_model),
            description='List of all registered documents with details'
        )
    })

    # Authentication Error Model
    auth_error_model = namespace.model('AuthenticationError', {
        'message': fields.String(
            description='Authentication error message',
            example='Token is invalid'
        )
    })

    # Authentication Request Model
    auth_request_model = namespace.model('AuthRequest', {
        'username': fields.String(
            required=True,
            description='Username for authentication',
            example='admin'
        ),
        'password': fields.String(
            required=True,
            description='Password for authentication',
            example='password'
        )
    })

    # Authentication Response Model
    auth_response_model = namespace.model('AuthResponse', {
        'token': fields.String(
            description='JWT Bearer token for API authentication',
            example='eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImlhdCI6MTYxMjM...'
        ),
        'token_type': fields.String(
            description='Token type (always "Bearer")',
            example='Bearer'
        ),
        'expires_in': fields.Integer(
            description='Token expiration time in seconds from now',
            example=86400
        ),
        'expires_at': fields.String(
            description='ISO 8601 formatted expiration timestamp (UTC)',
            example='2025-12-21T16:30:00Z'
        )
    })

    return {
        'link': link_model,
        'qualifier': qualifier_model,
        'document_entry': document_entry_model,
        'create_request': create_request_model,
        'result': result_model,
        'entry_response': entry_response_model,
        'success_response': success_response_model,
        'error_response': error_response_model,
        'read_response': read_response_model,
        'index_response': index_response_model,
        'auth_error': auth_error_model,
        'auth_request': auth_request_model,
        'auth_response': auth_response_model
    }
