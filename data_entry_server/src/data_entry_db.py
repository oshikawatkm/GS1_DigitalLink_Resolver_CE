import json
import psycopg2
from psycopg2 import errors as pg_errors
from psycopg2.extras import Json, RealDictCursor
import os
import logging
from postgres_db_init import get_connection, return_connection

logger = logging.getLogger(__name__)


# This script provides the four CRUD functions to interact with the PostgreSQL database

def _init_connection():
    """Get a connection from the pool"""
    return get_connection()


def _return_connection(conn):
    """Return connection to the pool"""
    return_connection(conn)


# This function reformats the document id to be used in the database.
# Example: '/01/05392000229648' -> '01_05392000229648'. The leading '/' is removed
# and any other '/' characters are replaced with '_'. This is because some
# document database systems do not allow '/' characters in the primary identifier.
# This function survives keeping the correct format if called with a format that is already the internal format!
def _reformat_id_for_db(document_id):
    document_id = document_id.replace('/', '_')
    if document_id[:1] == '_':
        document_id = document_id[1:]
    return document_id


# This function reverses the reformatting performed by _reformat_id_for_db().
# Example: '01_05392000229648' -> '/01/05392000229648'. The leading '_' is replaced
# with a '/' and any other '_' characters are replaced with '/'. This is because
# we should be consistent with external views of id'.
# Note that, like function _reformat_id_for_db(), this function survives keeping the
# correct format should it be called with the external format already!
def _reformat_id_for_external_use(document_id):
    if document_id[0:1] == '/':
        return document_id.replace('_', '/')
    else:
        return '/' + document_id.replace('_', '/')


# Create a new document in the 'gs1resolver' table
def create_document(data):
    # Ensure '_id' is provided in 'data'
    if '_id' not in data:
        return {"response_status": 400, "error": "Missing '_id' in data"}

    conn = None
    cursor = None

    try:
        conn = _init_connection()
        cursor = conn.cursor()

        # Check if a document with same '_id' exists
        cursor.execute("SELECT id FROM gs1resolver WHERE id = %s", (data['_id'],))
        existing = cursor.fetchone()

        if existing:
            cursor.close()
            _return_connection(conn)
            return {"response_status": 409, "error": f"Document with id {data['_id']} already exists"}

        # Extract fields
        doc_id = data['_id']
        default_linktype = data.get('defaultLinktype', '')

        # Store the entire data dict as JSONB (excluding _id which is the PK)
        document_json = {k: v for k, v in data.items() if k != '_id'}

        # Insert the document
        cursor.execute(
            """
            INSERT INTO gs1resolver (id, default_linktype, document)
            VALUES (%s, %s, %s)
            """,
            (doc_id, default_linktype, Json(document_json))
        )

        conn.commit()
        cursor.close()
        _return_connection(conn)

        return {"response_status": 201, "data": f"Document with id {doc_id} created successfully"}

    except pg_errors.UniqueViolation as e:
        if conn:
            conn.rollback()
        if cursor:
            cursor.close()
        if conn:
            _return_connection(conn)
        return {"response_status": 409, "error": "Duplicate key error: " + str(e)}

    except Exception as e:
        if conn:
            conn.rollback()
        if cursor:
            cursor.close()
        if conn:
            _return_connection(conn)
        logger.error(f"Database error in create_document: {e}")
        return {"response_status": 500, "error": "Database error: " + str(e)}


# Read a document from the 'gs1resolver' table
def read_document(document_id):
    conn = None
    cursor = None

    try:
        conn = _init_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        internal_document_id = _reformat_id_for_db(document_id)

        cursor.execute(
            "SELECT id, default_linktype, document FROM gs1resolver WHERE id = %s",
            (internal_document_id,)
        )

        row = cursor.fetchone()
        cursor.close()
        _return_connection(conn)

        # Document not found
        if not row:
            return {
                "response_status": 404,
                "error": f"No document found for anchor: {_reformat_id_for_external_use(document_id)}"
            }

        # Reconstruct the document in MongoDB format
        document = {
            "_id": row['id'],
            "defaultLinktype": row['default_linktype'],
            **row['document']  # Unpack the JSONB document
        }

        return {"response_status": 200, "data": document}

    except Exception as e:
        if cursor:
            cursor.close()
        if conn:
            _return_connection(conn)
        logger.error(f"Database error in read_document: {e}")
        return {"response_status": 500, "error": "Database error: " + str(e)}


def read_index():
    conn = None
    cursor = None

    try:
        conn = _init_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("SELECT id, default_linktype, document FROM gs1resolver ORDER BY id")

        rows = cursor.fetchall()
        cursor.close()
        _return_connection(conn)

        # Document ids not found
        if not rows:
            return {"response_status": 404, "error": "No documents found"}

        documents = []
        for row in rows:
            doc_id = row['id']
            default_linktype = row['default_linktype']
            document = row['document']

            # Extract itemDescription from the first linkset entry
            item_description = ""
            if document and 'data' in document and len(document['data']) > 0:
                first_data = document['data'][0]
                if 'linkset' in first_data and len(first_data['linkset']) > 0:
                    first_linkset = first_data['linkset'][0]
                    item_description = first_linkset.get('itemDescription', '')

            documents.append({
                "_id": doc_id,
                "anchor": '/' + doc_id.replace('_', '/'),
                "defaultLinktype": default_linktype,
                "itemDescription": item_description
            })

        return {"response_status": 200, "data": documents}

    except Exception as e:
        if cursor:
            cursor.close()
        if conn:
            _return_connection(conn)
        logger.error(f"Database error in read_index: {e}")
        return {"response_status": 500, "error": "Database error: " + str(e)}


# Update an existing document in the 'gs1resolver' table
def update_document(data):
    conn = None
    cursor = None

    try:
        conn = _init_connection()
        cursor = conn.cursor()

        doc_id = data["_id"]
        default_linktype = data.get('defaultLinktype', '')

        # Store the entire data dict as JSONB (excluding _id which is the PK)
        document_json = {k: v for k, v in data.items() if k != '_id'}

        cursor.execute(
            """
            UPDATE gs1resolver
            SET default_linktype = %s, document = %s
            WHERE id = %s
            """,
            (default_linktype, Json(document_json), doc_id)
        )

        if cursor.rowcount == 0:
            conn.rollback()
            cursor.close()
            _return_connection(conn)
            return {"response_status": 404, "error": f"No document found with id: {doc_id}"}

        conn.commit()
        cursor.close()
        _return_connection(conn)

        return {"response_status": 200, "data": f"Document with anchor {doc_id} updated successfully"}

    except Exception as e:
        if conn:
            conn.rollback()
        if cursor:
            cursor.close()
        if conn:
            _return_connection(conn)
        logger.error(f"Database error in update_document: {e}")
        print('update_document: Internal Server Error - ', str(e))
        return {"response_status": 500, "error": "Database error: " + str(e)}


# Delete a document from the 'gs1resolver' table
def delete_document(document_id):
    conn = None
    cursor = None

    try:
        conn = _init_connection()
        cursor = conn.cursor()

        document_id = _reformat_id_for_db(document_id)

        cursor.execute("DELETE FROM gs1resolver WHERE id = %s", (document_id,))

        if cursor.rowcount == 0:
            conn.rollback()
            cursor.close()
            _return_connection(conn)
            return {"response_status": 404, "error": f"No document found with id: {document_id}"}

        conn.commit()
        cursor.close()
        _return_connection(conn)

        # Operation was successful and the document was deleted
        return {"response_status": 200, "data": f"Document with anchor {document_id} deleted successfully"}

    except Exception as e:
        if conn:
            conn.rollback()
        if cursor:
            cursor.close()
        if conn:
            _return_connection(conn)
        logger.error(f"Database error in delete_document: {e}")
        return {"response_status": 500, "error": "Internal Server Error - " + str(e)}
