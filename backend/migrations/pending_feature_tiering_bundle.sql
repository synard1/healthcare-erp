-- Migration: add_feature_tiering_and_bundle_support
-- Run this when Supabase MCP connection is available:
-- mcp_supabase-hospital-erp_apply_migration

-- Phase 1: Feature Tiering
ALTER TABLE features ADD COLUMN IF NOT EXISTS tier_level INT NOT NULL DEFAULT 1;
COMMENT ON COLUMN features.tier_level IS 'Feature availability tier: 1=basic, 2=standard, 3=professional, 4=enterprise, 5=ultimate';

-- Phase 1b: Max Feature Tier per plan-module
ALTER TABLE product_plan_modules ADD COLUMN IF NOT EXISTS max_feature_tier INT NOT NULL DEFAULT 5;
COMMENT ON COLUMN product_plan_modules.max_feature_tier IS 'Maximum feature tier accessible for this module within this plan';

-- Phase 2: Product Bundles (Suites)
CREATE TABLE IF NOT EXISTS product_bundles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL UNIQUE,
    label VARCHAR(255) NOT NULL,
    description TEXT,
    icon VARCHAR(50),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    discount_percent NUMERIC(5,2) DEFAULT 0,
    sort_order INT DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS product_bundle_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bundle_id UUID NOT NULL REFERENCES product_bundles(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    included_plan_id UUID REFERENCES product_plans(id) ON DELETE SET NULL,
    sort_order INT DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(bundle_id, product_id)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_features_tier_level ON features(tier_level);
CREATE INDEX IF NOT EXISTS idx_pbi_bundle_id ON product_bundle_items(bundle_id);
CREATE INDEX IF NOT EXISTS idx_pbi_product_id ON product_bundle_items(product_id);

-- RLS
ALTER TABLE product_bundles ENABLE ROW LEVEL SECURITY;
ALTER TABLE product_bundle_items ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies 
        WHERE tablename = 'product_bundles' AND policyname = 'service_role_full_access_bundles'
    ) THEN
        CREATE POLICY "service_role_full_access_bundles" ON product_bundles FOR ALL USING (true) WITH CHECK (true);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies 
        WHERE tablename = 'product_bundle_items' AND policyname = 'service_role_full_access_bundle_items'
    ) THEN
        CREATE POLICY "service_role_full_access_bundle_items" ON product_bundle_items FOR ALL USING (true) WITH CHECK (true);
    END IF;
END
$$;

COMMENT ON TABLE product_bundles IS 'Product bundles/suites (e.g. Hospital Suite = RIS + HRIS + Inventory)';
COMMENT ON TABLE product_bundle_items IS 'Products included in each bundle with their default plan tier';
