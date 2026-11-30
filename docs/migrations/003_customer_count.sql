-- Add a separate customer count without changing the meaning of quantity.
-- Existing requests are backfilled as one customer because no reliable
-- customer count was previously stored.
alter table public.customer_requests
  add column if not exists customer_count integer not null default 1
  check (customer_count between 1 and 10000);

comment on column public.customer_requests.customer_count is
  'Number of distinct customers represented by this request; quantity remains units requested.';
