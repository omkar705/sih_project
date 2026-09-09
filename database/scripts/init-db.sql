-- Offline-First Bitcoin Investigative Intelligence Platform
-- Database Initialization Script (Phase 0)

-- Ensure UUID generation capability for future entity and relationship IDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Healthcheck / connectivity verification table
CREATE TABLE IF NOT EXISTS _system_healthcheck (
    id SERIAL PRIMARY KEY,
    check_time TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) NOT NULL DEFAULT 'initialized'
);

INSERT INTO _system_healthcheck (status) 
VALUES ('Phase 0 Foundation Initialized')
ON CONFLICT DO NOTHING;
