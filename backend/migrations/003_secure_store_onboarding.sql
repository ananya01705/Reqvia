-- Secure first-store onboarding for the authenticated user.

CREATE OR REPLACE FUNCTION public.create_store_for_current_user(
    store_name TEXT
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    current_user_id UUID;
    new_store_id UUID;
BEGIN
    current_user_id := auth.uid();

    IF current_user_id IS NULL THEN
        RAISE EXCEPTION 'Authentication required';
    END IF;

    IF store_name IS NULL OR length(trim(store_name)) < 2
       OR length(trim(store_name)) > 120 THEN
        RAISE EXCEPTION 'Invalid store name';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.user_profiles
        WHERE id = current_user_id
    ) THEN
        RAISE EXCEPTION 'User already has a profile';
    END IF;

    INSERT INTO public.stores (name)
    VALUES (trim(store_name))
    RETURNING id INTO new_store_id;

    INSERT INTO public.user_profiles (id, store_id, role)
    VALUES (current_user_id, new_store_id, 'owner');

    RETURN new_store_id;
END;
$$;

REVOKE ALL ON FUNCTION public.create_store_for_current_user(TEXT)
FROM PUBLIC, anon;

GRANT EXECUTE ON FUNCTION public.create_store_for_current_user(TEXT)
TO authenticated;
