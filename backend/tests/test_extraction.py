from app.services.extraction import extract_product_preview


def test_extracts_brand_product_and_pack_size():
    result = extract_product_preview("Bhaiya Aashirvaad atta 5 kilo hai kya?")
    assert result.brand == "Aashirvaad"
    assert result.canonical_name == "Aashirvaad Wheat flour"
    assert result.pack_size == "5kilo"


def test_common_product_aliases_normalize_to_same_label():
    first = extract_product_preview("Aashirvaad atta 5kg")
    second = extract_product_preview("Ashirwad wheat flour 5 kilo")
    assert first.canonical_name == second.canonical_name


def test_unrecognized_request_is_flagged_for_review():
    result = extract_product_preview("something unusual please")
    assert result.extraction_confidence < 0.70


def test_extracts_customer_count_without_confusing_pack_size():
    result = extract_product_preview("3 customers asked for Amul butter, 500 g pack")
    assert result.customer_count == 3
    assert result.quantity == 1
    assert result.pack_size == "500g"


def test_customer_count_defaults_to_one():
    result = extract_product_preview("Amul butter 500 g pack")
    assert result.customer_count == 1
