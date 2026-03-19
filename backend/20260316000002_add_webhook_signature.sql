-- Add signature support to webhook_events

BEGIN;

-- Add signature_secret column to store HMAC secret for outbound webhook signing
-- This is denormalized from webhook_configs at dispatch time
ALTER TABLE webhook_events ADD COLUMN IF NOT EXISTS signature_secret VARCHAR(255);

-- Index for events that need signing (optional optimization)
CREATE INDEX idx_webhook_events_signature ON webhook_events (signature_secret) WHERE signature_secret IS NOT NULL;

COMMIT;
