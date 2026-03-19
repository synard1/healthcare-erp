-- Migration: 20260318000001_add_api_keys.sql
-- Description: Create api_keys table for external system integration

-- Create api_keys table
CREATE TABLE IF NOT EXISTS api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    key_hash VARCHAR(255) NOT NULL UNIQUE,
    key_prefix VARCHAR(8) NOT NULL,
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    permissions JSONB NOT NULL DEFAULT '[]',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    expires_at TIMESTAMPTZ,
    last_used_at TIMESTAMPTZ,
    last_used_ip VARCHAR(45),
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Create indexes for api_keys
CREATE INDEX IF NOT EXISTS idx_api_keys_hospital_active ON api_keys(hospital_id, is_active);
CREATE INDEX IF NOT EXISTS idx_api_keys_key_prefix ON api_keys(key_prefix);

-- Add foreign key constraint for hospital relationship
ALTER TABLE api_keys 
    ADD CONSTRAINT fk_api_keys_hospital 
    FOREIGN KEY (hospital_id) 
    REFERENCES hospitals(id) 
    ON DELETE CASCADE;

-- Note: The hospital relationship back_populates need the api_keys column in hospitals table
-- This is handled by SQLAlchemy models, not direct database constraints
