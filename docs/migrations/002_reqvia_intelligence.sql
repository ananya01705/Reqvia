-- Reqvia Phase 1-5 compatibility migration.
-- Run once in Supabase SQL Editor after the original schema.sql.
-- Aligns the live REST service contract with the original_transcript schema.

alter table public.customer_requests
  add column if not exists transcript text,
  add column if not exists quantity integer not null default 1 check (quantity between 1 and 10000),
  add column if not exists source text not null default 'manual' check (source in ('voice','manual')),
  add column if not exists detected_language text not null default 'unknown',
  add column if not exists stt_provider text not null default 'manual',
  add column if not exists stt_confidence numeric(4,3) check (stt_confidence between 0 and 1),
  add column if not exists needs_review boolean not null default false,
  add column if not exists corrected_transcript text,
  add column if not exists extracted_payload jsonb not null default '{}'::jsonb;

update public.customer_requests
set transcript = coalesce(transcript, corrected_transcript, original_transcript)
where transcript is null;

alter table public.customer_requests alter column transcript set not null;

create index if not exists idx_customer_requests_store_recent
  on public.customer_requests(store_id, created_at desc);
create index if not exists idx_customer_requests_review_queue
  on public.customer_requests(store_id, created_at desc) where needs_review = true;

-- Product records are store-scoped. A unique normalized key supports idempotent upserts.
create table if not exists public.products (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores(id) on delete cascade,
  canonical_name text not null,
  brand text,
  category text,
  unit text,
  pack_size text,
  normalized_key text not null,
  created_at timestamptz not null default now(),
  unique(store_id, normalized_key)
);

-- The original foundation schema may already have created products without normalized_key.
alter table public.products add column if not exists normalized_key text;
update public.products
set normalized_key = lower(trim(regexp_replace(canonical_name || ' ' || coalesce(pack_size, ''), '\\s+', ' ', 'g')))
where normalized_key is null;
alter table public.products alter column normalized_key set not null;
create unique index if not exists idx_products_store_normalized_key
  on public.products(store_id, normalized_key);

alter table public.products enable row level security;
drop policy if exists products_all_own_store on public.products;
create policy products_all_own_store on public.products for all
  using (store_id = public.current_user_store_id())
  with check (store_id = public.current_user_store_id());

-- Add product linkage only if the existing schema has not already done so.
alter table public.customer_requests
  add column if not exists product_id uuid references public.products(id) on delete set null;

-- Atomic onboarding RPC. The caller's JWT determines auth.uid(); no client-supplied user ID.
create or replace function public.create_store_for_current_user(store_name text)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
  new_store_id uuid;
  current_name text := nullif(trim(store_name), '');
begin
  if auth.uid() is null then
    raise exception 'Authentication required' using errcode = '42501';
  end if;
  if length(current_name) < 2 or length(current_name) > 120 then
    raise exception 'Store name must be between 2 and 120 characters';
  end if;
  if exists (select 1 from public.user_profiles where id = auth.uid()) then
    raise exception 'User already has a store profile' using errcode = '23505';
  end if;
  insert into public.stores(name) values (current_name) returning id into new_store_id;
  insert into public.user_profiles(id, store_id, full_name, role)
  values (auth.uid(), new_store_id, coalesce(auth.jwt()->'user_metadata'->>'full_name', 'Store Owner'), 'owner');
  return new_store_id;
end;
$$;
revoke all on function public.create_store_for_current_user(text) from public;
grant execute on function public.create_store_for_current_user(text) to authenticated;

-- Ensure store users cannot read or mutate another store's records.
alter table public.customer_requests enable row level security;
drop policy if exists customer_requests_all_own_store on public.customer_requests;
create policy customer_requests_all_own_store on public.customer_requests for all
  using (store_id = public.current_user_store_id())
  with check (store_id = public.current_user_store_id());
