-- PostgreSQL initialization script for Order-to-Audit ERP
-- This runs on first database creation

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Set timezone
SET timezone = 'Asia/Kolkata';

-- Create schemas if needed (Django uses public schema by default)
-- Additional schemas can be created here if required

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'Order-to-Audit ERP database initialized';
END $$;