-- =====================================================
-- Phase 4: Shopping Cart & Order Management
-- Migration: Add Invoices, Payments, and Webhook enhancements
-- Date: 2026-03-14
-- =====================================================

BEGIN;

-- =====================================================
-- 1. INVOICES TABLE
-- =====================================================

CREATE TABLE IF NOT EXISTS invoices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    invoice_number VARCHAR(50) UNIQUE NOT NULL,
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,

    -- Invoice status: drafted, sent, paid, overdue, void
    status VARCHAR(20) NOT NULL DEFAULT 'drafted',

    -- Financial totals
    subtotal NUMERIC(12,2) NOT NULL,
    tax_amount NUMERIC(12,2) NOT NULL DEFAULT 0.00,
    discount_amount NUMERIC(12,2) NOT NULL DEFAULT 0.00,
    total_amount NUMERIC(12,2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'IDR',

    -- Billing snapshot (denormalized from order)
    billing_name VARCHAR(255),
    billing_email VARCHAR(255),
    billing_address TEXT,
    tax_id VARCHAR(50),

    -- Dates
    issue_date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    due_date TIMESTAMPTZ NOT NULL,
    paid_date TIMESTAMPTZ,

    -- Payment tracking
    payment_method VARCHAR(50),
    payment_reference VARCHAR(100),

    -- PDF storage
    pdf_data BYTEA,
    pdf_url VARCHAR(500),
    pdf_hash VARCHAR(64),

    -- QR code for payment
    qr_code_data TEXT,

    -- Audit
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    sent_by UUID REFERENCES users(id) ON DELETE SET NULL,
    sent_at TIMESTAMPTZ,
    voided_by UUID REFERENCES users(id) ON DELETE SET NULL,
    voided_at TIMESTAMPTZ,
    void_reason TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for invoices
CREATE INDEX idx_invoices_hospital_status ON invoices(hospital_id, status);
CREATE INDEX idx_invoices_issue_date ON invoices(issue_date);
CREATE INDEX idx_invoices_due_date ON invoices(due_date);
CREATE INDEX idx_invoices_status ON invoices(status);

-- Row Level Security
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only access their hospital's invoices
CREATE POLICY "Users can access own hospital invoices" ON invoices
    USING (hospital_id = current_setting('app.current_hospital_id')::UUID);

-- =====================================================
-- 2. PAYMENTS TABLE (moved from invoices domain)
-- =====================================================

CREATE TABLE IF NOT EXISTS payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    invoice_id UUID NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,

    -- Payment details
    amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    currency VARCHAR(3) NOT NULL DEFAULT 'IDR',
    payment_method VARCHAR(50) NOT NULL,
    payment_reference VARCHAR(100),

    -- Verification status: pending, verified, failed, disputed
    status VARCHAR(20) NOT NULL DEFAULT 'pending',

    -- Evidence storage (JSONB for flexibility)
    evidence JSONB,

    -- Timestamps
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    verified_at TIMESTAMPTZ,
    verified_by UUID REFERENCES users(id) ON DELETE SET NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for payments
CREATE INDEX idx_payments_invoice ON payments(invoice_id);
CREATE INDEX idx_payments_status ON payments(status);
CREATE INDEX idx_payments_hospital ON payments(hospital_id);

-- Row Level Security
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can access own hospital payments" ON payments
    USING (hospital_id = current_setting('app.current_hospital_id')::UUID);

-- =====================================================
-- 3. ENHANCE WEBHOOK_EVENTS TABLE (add missing columns)
-- =====================================================

-- Add missing columns if they don't exist
ALTER TABLE webhook_events
    ADD COLUMN IF NOT EXISTS event_id VARCHAR(100) UNIQUE,
    ADD COLUMN IF NOT EXISTS max_retries INTEGER NOT NULL DEFAULT 5,
    ADD COLUMN IF NOT EXISTS retry_count INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS last_response_status INTEGER,
    ADD COLUMN IF NOT EXISTS last_response_body TEXT,
    ADD COLUMN IF NOT EXISTS dead_letter_reason TEXT,
    ADD COLUMN IF NOT EXISTS dead_lettered_at TIMESTAMPTZ;

-- Create index for scheduling retries
CREATE INDEX IF NOT EXISTS idx_webhook_status_next_retry ON webhook_events(status, next_retry_at);
CREATE INDEX IF NOT EXISTS idx_webhook_hospital_event ON webhook_events(hospital_id, event_type);

-- Add constraint for status values
ALTER TABLE webhook_events
    ADD CONSTRAINT chk_webhook_status
    CHECK (status IN ('pending', 'processing', 'delivered', 'failed', 'cancelled'));

-- =====================================================
-- 4. HOSPITAL RELATIONSHIPS (add backrefs if needed)
-- =====================================================

-- Add webhook_events relationship to hospitals (if not exists)
-- The relationship is defined in the Hospital model ORM

-- Indices for invoices.order_id (for quick order lookup)
CREATE INDEX IF NOT EXISTS idx_invoices_order_id ON invoices(order_id);

-- =====================================================
-- 5. TRIGGER FOR updated_at
-- =====================================================

-- Function to auto-update updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply trigger to invoices
DROP TRIGGER IF EXISTS update_invoices_updated_at ON invoices;
CREATE TRIGGER update_invoices_updated_at
    BEFORE UPDATE ON invoices
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Apply trigger to payments
DROP TRIGGER IF EXISTS update_payments_updated_at ON payments;
CREATE TRIGGER update_payments_updated_at
    BEFORE UPDATE ON payments
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Apply trigger to webhook_events (if not already present)
DROP TRIGGER IF EXISTS update_webhook_events_updated_at ON webhook_events;
CREATE TRIGGER update_webhook_events_updated_at
    BEFORE UPDATE ON webhook_events
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

COMMIT;

-- =====================================================
-- 6. COMMENTS
-- =====================================================

COMMENT ON TABLE invoices IS 'Stores invoice documents generated from orders, including PDF data and payment tracking';
COMMENT ON COLUMN invoices.invoice_number IS 'Unique invoice number in format INV-YYYYMMDD-NNNN';
COMMENT ON COLUMN invoices.status IS 'Invoice lifecycle: drafted, sent, paid, overdue, void';
COMMENT ON COLUMN invoices.qr_code_data IS 'QR code payload for payment verification';

COMMENT ON TABLE payments IS 'Payment records against invoices with verification workflow and evidence storage';
COMMENT ON COLUMN payments.status IS 'Payment verification status: pending, verified, failed, disputed';
COMMENT ON COLUMN payments.evidence IS 'JSONB storing payment proof (bank transfer, receipt, etc.)';

COMMENT ON TABLE webhook_events IS 'Persistent webhook event queue with retry, DLQ, and idempotency support';
COMMENT ON COLUMN webhook_events.event_id IS 'Idempotency key to prevent duplicate webhook deliveries';
COMMENT ON COLUMN webhook_events.max_retries IS 'Maximum number of retry attempts before DLQ';
COMMENT ON COLUMN webhook_events.next_retry_at IS 'Scheduled time for next delivery attempt (exponential backoff)';
