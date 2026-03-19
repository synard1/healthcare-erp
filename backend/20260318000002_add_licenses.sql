-- Migration: 20260318000002_add_licenses.sql
-- Description: Create licenses and seat_assignments tables for product licensing

-- Create licenses table
CREATE TABLE IF NOT EXISTS licenses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    plan_id UUID NOT NULL REFERENCES product_plans(id) ON DELETE RESTRICT,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    start_date DATE NOT NULL DEFAULT CURRENT_DATE,
    expiration_date DATE,
    seat_capacity INTEGER,
    seat_usage_count INTEGER NOT NULL DEFAULT 0,
    assigned_by UUID REFERENCES users(id) ON DELETE SET NULL,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ,
    notes TEXT,
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_license_hospital_product UNIQUE (hospital_id, product_id),
    CONSTRAINT chk_seat_capacity CHECK (seat_capacity IS NULL OR seat_usage_count <= seat_capacity)
);

-- Create indexes for licenses
CREATE INDEX IF NOT EXISTS idx_licenses_hospital_id ON licenses(hospital_id);
CREATE INDEX IF NOT EXISTS idx_licenses_product_id ON licenses(product_id);
CREATE INDEX IF NOT EXISTS idx_licenses_status ON licenses(status);
CREATE INDEX IF NOT EXISTS idx_licenses_hospital_status ON licenses(hospital_id, status);

-- Create seat_assignments table
CREATE TABLE IF NOT EXISTS seat_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    license_id UUID NOT NULL REFERENCES licenses(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    assigned_by UUID REFERENCES users(id) ON DELETE SET NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    activated_at TIMESTAMPTZ,
    deactivated_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_seat_assignment_license_user UNIQUE (license_id, user_id)
);

-- Create indexes for seat_assignments
CREATE INDEX IF NOT EXISTS idx_seat_assignments_license_id ON seat_assignments(license_id);
CREATE INDEX IF NOT EXISTS idx_seat_assignments_user_id ON seat_assignments(user_id);
CREATE INDEX IF NOT EXISTS idx_seat_assignments_license_active ON seat_assignments(license_id, is_active);
