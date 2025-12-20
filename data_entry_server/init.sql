-- PostgreSQL initialization script for GS1 Digital Link Resolver Data Entry Service
-- This script creates the database schema for storing GS1 resolver documents

-- Create the main resolver table with JSONB storage for document flexibility
CREATE TABLE IF NOT EXISTS gs1resolver (
    id VARCHAR(255) PRIMARY KEY,
    default_linktype VARCHAR(255),
    document JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create GIN index on JSONB column for efficient querying
-- GIN (Generalized Inverted Index) is optimal for JSONB data
CREATE INDEX IF NOT EXISTS idx_gs1resolver_document_gin
ON gs1resolver USING GIN (document);

-- Create index on updated_at for tracking recent changes
CREATE INDEX IF NOT EXISTS idx_gs1resolver_updated_at
ON gs1resolver (updated_at);

-- Create function to automatically update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to call the function before each UPDATE
CREATE TRIGGER update_gs1resolver_updated_at
    BEFORE UPDATE ON gs1resolver
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Grant necessary permissions (if needed for specific user roles)
-- GRANT ALL PRIVILEGES ON TABLE gs1resolver TO gs1resolver;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO gs1resolver;
