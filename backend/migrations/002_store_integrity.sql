-- Reqvia: Enforce store-scoped relational integrity

-- Ensure referenced composite keys are unique.
CREATE UNIQUE INDEX IF NOT EXISTS uq_products_store_id
    ON public.products(store_id, id);

CREATE UNIQUE INDEX IF NOT EXISTS uq_demand_groups_store_id
    ON public.demand_groups(store_id, id);

CREATE UNIQUE INDEX IF NOT EXISTS uq_profiles_store_id
    ON public.user_profiles(store_id, id);

-- Products referenced by a demand group must belong to that group’s store.
ALTER TABLE public.demand_groups
    ADD CONSTRAINT fk_demand_groups_store_product
    FOREIGN KEY (store_id, product_id)
    REFERENCES public.products(store_id, id);

-- Products referenced by a customer request must belong to that request's store.
ALTER TABLE public.customer_requests
    ADD CONSTRAINT fk_requests_store_product
    FOREIGN KEY (store_id, product_id)
    REFERENCES public.products(store_id, id);

-- Demand groups referenced by requests must belong to the request's store.
ALTER TABLE public.customer_requests
    ADD CONSTRAINT fk_requests_store_group
    FOREIGN KEY (store_id, demand_group_id)
    REFERENCES public.demand_groups(store_id, id);

-- Staff recorded on a request must belong to that request's store.
ALTER TABLE public.customer_requests
    ADD CONSTRAINT fk_requests_store_recorder
    FOREIGN KEY (store_id, recorded_by)
    REFERENCES public.user_profiles(store_id, id);