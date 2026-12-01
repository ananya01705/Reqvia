-- Reqvia: Initial stores table

CREATE TABLE IF NOT EXISTS public.stores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Reqvia: User profiles

CREATE TABLE IF NOT EXISTS public.user_profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    store_id UUID REFERENCES public.stores(id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'staff'
        CHECK (role IN ('owner', 'staff')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Reqvia: Products

CREATE TABLE IF NOT EXISTS public.products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    store_id UUID NOT NULL REFERENCES public.stores(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Reqvia: Demand groups

CREATE TABLE IF NOT EXISTS public.demand_groups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    store_id UUID NOT NULL REFERENCES public.stores(id) ON DELETE CASCADE,
    product_id UUID REFERENCES public.products(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Reqvia: Customer requests

CREATE TABLE IF NOT EXISTS public.customer_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    store_id UUID NOT NULL REFERENCES public.stores(id) ON DELETE CASCADE,
    recorded_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    product_id UUID REFERENCES public.products(id) ON DELETE SET NULL,
    demand_group_id UUID REFERENCES public.demand_groups(id) ON DELETE SET NULL,
    transcript TEXT,
    quantity INTEGER CHECK (quantity IS NULL OR quantity > 0),
    source TEXT NOT NULL DEFAULT 'voice',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
-- Reqvia: Indexes

CREATE INDEX IF NOT EXISTS idx_profiles_store
    ON public.user_profiles(store_id);

CREATE INDEX IF NOT EXISTS idx_products_store
    ON public.products(store_id);

CREATE INDEX IF NOT EXISTS idx_products_normalized_name
    ON public.products(store_id, normalized_name);

CREATE INDEX IF NOT EXISTS idx_demand_groups_store
    ON public.demand_groups(store_id);

CREATE INDEX IF NOT EXISTS idx_customer_requests_store_created
    ON public.customer_requests(store_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_customer_requests_product
    ON public.customer_requests(product_id);
    -- Reqvia: Enable Row Level Security

ALTER TABLE public.stores ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.products ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.demand_groups ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.customer_requests ENABLE ROW LEVEL SECURITY;