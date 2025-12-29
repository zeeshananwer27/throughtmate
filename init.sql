-- ThoughtMate Database Initialization
-- This script runs when PostgreSQL container starts for the first time

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Note: The full schema will be applied by the backend service
-- This file just ensures the extensions are available
