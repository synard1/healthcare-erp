-- Add webhook configuration table for hospital-specific webhook settings

BEGIN;

-- Create webhook_configs table
CREATE TABLE IF NOT EXISTS webhook_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    event_type VARCHAR(100) NOT NULL,
    target_url VARCHAR(500) NOT NULL,
    secret VARCHAR(255),  -- HMAC secret for signature verification
    is_active BOOLEAN NOT NULL DEFAULT true,
    retry_policy JSONB,  -- Optional retry overrides
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (hospital_id, event_type)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_webhook_configs_hospital_event ON webhook_configs (hospital_id, event_type);
CREATE INDEX IF NOT EXISTS idx_webhook_configs_active ON webhook_configs (hospital_id, is_active) WHERE is_active = true;

-- RLS: Users can only access their hospital's webhook configs
ALTER TABLE webhook_configs ENABLE ROW LEVEL SECURITY;

-- Policy: Allow hospital admins and superadmin to manage webhook configs
-- Uses app.current_hospital_id from JWT context
CREATE POLICY "Users can manage own hospital webhook configs" ON webhook_configs
    USING (hospital_id = current_setting('app.current_hospital_id')::UUID);

-- RLS policy for superadmin to bypass (they have all hospitals via view)
-- Superadmin queries should include her own hospital filtering, but we allow
-- explicit queries via service layer that checks superadmin role separately

COMMIT;
