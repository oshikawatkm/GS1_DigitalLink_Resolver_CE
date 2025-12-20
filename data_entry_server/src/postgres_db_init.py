import psycopg2
from psycopg2 import pool
import os
import logging

logger = logging.getLogger(__name__)

# Global connection pool
connection_pool = None


def init_postgres(app):
    """
    Initialize PostgreSQL connection pool

    Args:
        app: Flask application instance with database configuration

    Returns:
        Connection pool instance

    Raises:
        Exception: If connection pool creation fails
    """
    global connection_pool

    try:
        connection_pool = psycopg2.pool.ThreadedConnectionPool(
            minconn=1,
            maxconn=10,
            host=app.config["POSTGRES_HOST"],
            port=app.config["POSTGRES_PORT"],
            database=app.config["POSTGRES_DB"],
            user=app.config["POSTGRES_USER"],
            password=app.config["POSTGRES_PASSWORD"]
        )
        logger.info(f"PostgreSQL connection pool created successfully")
        logger.info(f"Connected to {app.config['POSTGRES_HOST']}:{app.config['POSTGRES_PORT']}/{app.config['POSTGRES_DB']}")
        return connection_pool
    except Exception as e:
        logger.error(f"Failed to create PostgreSQL connection pool: {e}")
        raise


def get_connection():
    """
    Get a connection from the pool

    Returns:
        psycopg2 connection object

    Raises:
        Exception: If connection pool is not initialized
    """
    if connection_pool is None:
        raise Exception("Connection pool not initialized. Call init_postgres() first.")
    return connection_pool.getconn()


def return_connection(conn):
    """
    Return a connection to the pool

    Args:
        conn: psycopg2 connection object to return
    """
    if connection_pool is not None and conn is not None:
        connection_pool.putconn(conn)


def close_all_connections():
    """Close all connections in the pool and clean up resources"""
    global connection_pool
    if connection_pool is not None:
        connection_pool.closeall()
        connection_pool = None
        logger.info("PostgreSQL connection pool closed")
