-- Migration: Add webhook_events table for reliable webhook delivery
-- Created: 2026-03-10
-- Purpose: Track webhook events, delivery attempts, and retry logic with exponential backoff
-- Updated: 2026-03-16 - Added hospital_id foreign key and corrected column names to match model

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA extensions;

-- ==================== WEBHOOK_EVENTS TABLE ====================
CREATE TABLE IF NOT EXISTS public.webhook_events (
    id UUID PRIMARY KEY DEFAULT extensions.uuid_generate_v4(),
    event_type VARCHAR(100) NOT NULL,
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    payload JSONB NOT NULL,
    target_url VARCHAR(500) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    max_retries INTEGER NOT NULL DEFAULT 5,
    retry_count INTEGER NOT NULL DEFAULT 0,
    last_attempt_at TIMESTAMPTZ NULL,
    next_retry_at TIMESTAMPTZ NULL,
    last_response_status INTEGER NULL,
    last_response_body TEXT NULL,
    last_error TEXT NULL,
    dead_letter_reason TEXT NULL,
    dead_lettered_at TIMESTAMPTZ NULL,
    delivery_duration_ms INTEGER NULL,
    first_attempt_at TIMESTAMPTZ NULL,
    signature_secret VARCHAR(255) NULL,
    event_id VARCHAR(100) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for webhook_events
CREATE INDEX IF NOT EXISTS idx_webhook_status_next_retry ON public.webhook_events(status, next_retry_at);
CREATE INDEX IF NOT EXISTS idx_webhook_hospital_event ON public.webhook_events(hospital_id, event_type);
CREATE INDEX IF NOT EXISTS idx_webhook_event_type ON public.webhook_events(event_type);
CREATE INDEX IF NOT EXISTS idx_webhook_created ON public.webhook_events(created_at);

-- ==================== TRIGGERS ====================
-- Function to auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for webhook_events
CREATE TRIGGER update_webhook_events_updated_at
    BEFORE UPDATE ON public.webhook_events
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ==================== ROW LEVEL SECURITY ====================
ALTER TABLE public.webhook_events ENABLE ROW LEVEL SECURITY;

-- RLS Policies will be implemented when service role key integration is in place.
-- For now, superadmin can access all rows via service_role key.

-- ==================== COMMENTS ====================
COMMENT ON TABLE public.webhook_events IS 'Tracks webhook events for reliable delivery with retry logic and exponential backoff.';
COMMENT ON COLUMN public.webhook_events.event_type IS 'Type of event (e.g., license.activated, order.completed, payment.verified).';
COMMENT ON COLUMN public.webhook_events.payload IS 'JSON payload containing event data.';
COMMENT ON COLUMN public.webhook_events.target_url IS 'Optional per-event target URL override. Falls back to configuration if NULL.';
COMMENT ON COLUMN public.webhook_events.status IS 'Delivery status: pending, success, or failed.';
COMMENT ON COLUMN public.webhook_events.retry_count IS 'Number of delivery attempts made.';
COMMENT ON COLUMN public.webhook_events.next_retry_at IS 'Scheduled time for next retry (exponential backoff: 2^attempts minutes).';
