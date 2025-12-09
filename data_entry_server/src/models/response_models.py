from flask_restx import fields

def register_response_models(namespace):
  new_document_result_model = namespace.model('NewDocumentResult', {
      'response_status': fields.Integer(
          required=True,
          description='HTTP status code of the operation.',
          example=200
      ),
      'data': fields.String(
          required=True,
          description='Human-readable message of the operation result.',
          example='Document with anchor 01_09506000134369 updated successfully'
      )
  })

  new_document_response_item_model = namespace.model('NewDocumentResponseItem', {
      'entry': fields.String(
          required=True,
          description='Document entry identifier (anchor id).',
          example='01_09506000134369'
      ),
      'qualifiers': fields.List(
          fields.Raw,
          required=False,
          description='List of qualifier key/value pairs (present on update).',
          example=[
              {"10": "{lotnumber}"},
              {"21": "{serialnumber}"}
          ]
      ),
      'result': fields.Nested(
          new_document_result_model,
          required=True,
          description='Result metadata of the operation.'
      )
  })

  # Index response model
  index_response_model = namespace.model('IndexResponse', {
      'response_status': fields.Integer(
          required=True,
          description='HTTP status code of the operation.',
          example=200
      ),
      'data': fields.List(
          fields.String,
          required=True,
          description='List of all document anchors in the database, formatted as Digital Link paths (e.g., /01/09506000134369).',
          example=['/01/09506000134369', '/01/12345678901234', '/01/09506000134452']
      )
  })

  return new_document_response_item_model, index_response_model
