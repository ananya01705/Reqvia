-- Reqvia — Proposed Supabase PostgreSQL Schema
-- Status: Foundation Design (apply to Supabase SQL Editor when provisioning DB)

create extension if not exists "pgcrypto";

-- 1. Stores
create table if not exists public.stores (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    category text not null default 'grocery_kirana',
    city text,
    state text,
    preferred_languages text[] not null default array['en', 'hi', 'kn'],
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- 2. User Profiles (1:1 with Supabase auth.users)
create table if not exists public.user_profiles (
    id uuid primary key references auth.users(id) on delete cascade,
    store_id uuid not null references public.stores(id) on delete cascade,
    full_name text not null,
    role text not null default 'owner' check (role in ('owner', 'staff')),
    created_at timestamptz not null default now()
);

-- 3. Products (normalized per store)
create table if not exists public.products (
    id uuid primary key default gen_random_uuid(),
    store_id uuid not null references public.stores(id) on delete cascade,
    canonical_name text not null,
    brand text,
    category text,
    unit text,
    pack_size text,
    created_at timestamptz not null default now()
);

create unique index if not exists idx_products_store_canonical_unique
    on public.products (store_id, lower(canonical_name), coalesce(pack_size, ''));

-- 4. Demand Groups (aggregated unmet demand)
create table if not exists public.demand_groups (
    id uuid primary key default gen_random_uuid(),
    store_id uuid not null references public.stores(id) on delete cascade,
    product_id uuid references public.products(id) on delete set null,
    group_label text not null,
    request_count integer not null default 1 check (request_count >= 0),
    status text not null default 'open' check (status in ('open', 'ordered', 'stocked', 'dismissed')),
    last_requested_at timestamptz not null default now(),
    created_at timestamptz not null default now()
);

create index if not exists idx_demand_groups_store_rank
    on public.demand_groups (store_id, status, request_count desc);

-- 5. Customer Requests (voice/text logs with transcript preservation)
create table if not exists public.customer_requests (
    id uuid primary key default gen_random_uuid(),
    store_id uuid not null references public.stores(id) on delete cascade,
    recorded_by uuid references public.user_profiles(id) on delete set null,
    product_id uuid references public.products(id) on delete set null,
    demand_group_id uuid references public.demand_groups(id) on delete set null,
    audio_storage_path text,
    detected_language text not null default 'unknown',
    stt_provider text not null default 'manual',
    original_transcript text not null,
    corrected_transcript text,
    stt_confidence numeric(4, 3) check (stt_confidence >= 0 and stt_confidence <= 1),
    needs_review boolean not null default false,
    extracted_payload jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create index if not exists idx_customer_requests_store_recent
    on public.customer_requests (store_id, created_at desc);

create index if not exists idx_customer_requests_review_queue
    on public.customer_requests (store_id, created_at desc)
    where needs_review = true;

-- ============================================================
-- Row Level Security (RLS) & Store Isolation
-- ============================================================

alter table public.stores enable row level security;
alter table public.user_profiles enable row level security;
alter table public.products enable row level security;
alter table public.demand_groups enable row level security;
alter table public.customer_requests enable row level security;

create or replace function public.current_user_store_id()
returns uuid
language sql
stable
security definer
set search_path = public
as $$
    select store_id
    from public.user_profiles
    where id = auth.uid()
    limit 1;
$$;

-- Stores: users can view/update only their own store
create policy "stores_select_own" on public.stores
    for select using (id = public.current_user_store_id());

create policy "stores_update_own" on public.stores
    for update using (id = public.current_user_store_id());

-- User Profiles: users can view profiles in their own store, and update their own profile
create policy "profiles_select_store" on public.user_profiles
    for select using (store_id = public.current_user_store_id());

create policy "profiles_update_self" on public.user_profiles
    for update using (id = auth.uid());

-- Products: strict store_id isolation
create policy "products_all_own_store" on public.products
    for all
    using (store_id = public.current_user_store_id())
    with check (store_id = public.current_user_store_id());

-- Demand Groups: strict store_id isolation
create policy "demand_groups_all_own_store" on public.demand_groups
    for all
    using (store_id = public.current_user_store_id())
    with check (store_id = public.current_user_store_id());

-- Customer Requests: strict store_id isolation
create policy "customer_requests_all_own_store" on public.customer_requests
    for all
    using (store_id = public.current_user_store_id())
    with check (store_id = public.current_user_store_id());
