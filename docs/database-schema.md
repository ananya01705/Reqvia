# Reqvia — Database Architecture & Schema

This document describes the PostgreSQL schema designed for **Supabase** (PostgreSQL + Auth + Row Level Security).

> **Status:** Schema and RLS policies are **designed and ready for review** in [schema.sql](./schema.sql). They have not yet been applied to a live Supabase instance.

---

## 1. Entity-Relationship Overview

```
auth.users (Supabase Auth)
    |
    | 1:1
    v
user_profiles ----(N:1)----> stores
                                |
          +---------------------+---------------------+
          | 1:N                                       | 1:N
          v                                           v
   customer_requests                           demand_groups
          |                                           ^
          +-----(N:1, optional)-----> products <------+ (1:1 or N:1 per store)
```

---

## 2. Table Specifications

### 2.1 `stores`
Represents a retail shop (e.g., a kirana store).
- **Primary Key:** `id` (`uuid`, default `gen_random_uuid()`)
- **Key Columns:** `name`, `category` (default `'grocery_kirana'`), `city`, `state`, `preferred_languages` (`text[]`, e.g., `{'en', 'hi', 'kn'}`), `created_at`, `updated_at`

### 2.2 `user_profiles`
Links Supabase `auth.users` to a specific `store_id` and role.
- **Primary Key:** `id` (`uuid`, references `auth.users(id)` ON DELETE CASCADE)
- **Foreign Keys:** `store_id` -> `stores(id)` ON DELETE CASCADE
- **Key Columns:** `full_name`, `role` (`'owner' | 'staff'`), `created_at`

### 2.3 `products`
Canonical normalized product catalog (scoped per store or shared global + store override; scoped per `store_id` here for strict isolation).
- **Primary Key:** `id` (`uuid`)
- **Foreign Keys:** `store_id` -> `stores(id)` ON DELETE CASCADE
- **Key Columns:** `canonical_name`, `brand`, `category`, `unit` (e.g., `'kg'`, `'g'`, `'L'`, `'pack'`), `pack_size`, `created_at`
- **Unique Constraint:** `(store_id, lower(canonical_name), coalesce(pack_size, ''))`

### 2.4 `demand_groups`
Aggregated demand buckets for similar customer requests within a store.
- **Primary Key:** `id` (`uuid`)
- **Foreign Keys:**
  - `store_id` -> `stores(id)` ON DELETE CASCADE
  - `product_id` -> `products(id)` ON DELETE SET NULL
- **Key Columns:** `group_label`, `request_count` (`integer`), `status` (`'open' | 'ordered' | 'stocked' | 'dismissed'`), `last_requested_at`, `created_at`

### 2.5 `customer_requests`
Individual voice/text customer inquiries recorded by the shopkeeper.
- **Primary Key:** `id` (`uuid`)
- **Foreign Keys:**
  - `store_id` -> `stores(id)` ON DELETE CASCADE
  - `recorded_by` -> `user_profiles(id)` ON DELETE SET NULL
  - `product_id` -> `products(id)` ON DELETE SET NULL
  - `demand_group_id` -> `demand_groups(id)` ON DELETE SET NULL
- **Key Columns:**
  - `audio_storage_path` (`text`, nullable — path in private Supabase Storage bucket)
  - `detected_language` (`text`, e.g., `'en'`, `'hi'`, `'kn'`, `'mixed'`)
  - `stt_provider` (`text`, e.g., `'whisper'`, `'ai4bharat'`, `'bhashini'`, `'manual'`)
  - `original_transcript` (`text` — **never overwritten**, preserves raw STT output)
  - `corrected_transcript` (`text`, nullable — shopkeeper's manual edit)
  - `stt_confidence` (`numeric(4,3)` — 0.000 to 1.000)
  - `needs_review` (`boolean` — true when confidence is below threshold or provider errored)
  - `extracted_payload` (`jsonb` — structured extraction output)
  - `created_at` (`timestamptz`)

---

## 3. Indexing Considerations

1. **Tenant filtering:** Every query filters by `store_id`. Composite indexes `(store_id, created_at DESC)` on `customer_requests` and `(store_id, request_count DESC)` on `demand_groups` keep dashboard loads fast.
2. **Review queue:** Partial index on `customer_requests(store_id, created_at DESC) WHERE needs_review = true` speeds up low-confidence transcript review.
3. **Product lookup:** Case-insensitive index on `products(store_id, lower(canonical_name))` avoids duplicate canonical products.

---

## 4. Row Level Security (RLS) & Store Isolation

- **RLS is enabled on all 5 tables.**
- A helper SQL function `public.current_user_store_id()` reads the `store_id` for `auth.uid()` from `user_profiles`.
- Every `SELECT`, `INSERT`, `UPDATE`, and `DELETE` policy checks `store_id = public.current_user_store_id()`.
- **Result:** Even if a user modifies frontend requests, PostgreSQL itself blocks access to any other store's rows.
- **Key Rule:** The frontend only uses `SUPABASE_ANON_KEY` + the user's JWT. `SUPABASE_SERVICE_ROLE_KEY` (which bypasses RLS) is strictly backend-only and never shipped to the browser.
