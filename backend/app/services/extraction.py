"""Deterministic product extraction with common Indian retail aliases."""
import re
from app.schemas.foundation import ExtractedProduct

BRAND_ALIASES = {
    "Aashirvaad": ["aashirvaad", "aashirwad", "ashirwad", "ashirvaad"],
    "Amul": ["amul"],
    "Nandini": ["nandini"],
    "Maggi": ["maggi"],
    "Bru": ["bru"],
    "Tata": ["tata"],
    "Fortune": ["fortune"],
    "Parle": ["parle"],
    "Britannia": ["britannia"],
    "Surf Excel": ["surf excel", "surf"],
    "Dove": ["dove"],
}
PRODUCT_ALIASES = [
    (["atta", "aata", "wheat flour", "gehun ka atta"], "Wheat flour"),
    (["milk", "haalu", "doodh"], "Milk"),
    (["curd", "yogurt", "dahi", "mosaru"], "Curd"),
    (["toor dal", "arhar dal", "tuvar dal"], "Toor dal"),
    (["rice", "akki", "chawal"], "Rice"),
    (["coffee", "kaapi"], "Coffee"),
    (["tea", "chai"], "Tea"),
    (["noodles", "noodle"], "Instant noodles"),
    (["biscuit", "biscuits"], "Biscuits"),
    (["detergent", "washing powder"], "Detergent"),
    (["shampoo"], "Shampoo"),
    (["soap"], "Soap"),
]
CATEGORY_RULES = {
    "Dairy & Beverages": ["milk", "haalu", "doodh", "curd", "dahi", "coffee", "tea", "bru"],
    "Staples & Grains": ["atta", "aata", "flour", "rice", "akki", "dal", "oil", "sugar", "salt"],
    "Snacks & Instant": ["maggi", "biscuit", "parle", "chips", "noodles", "britannia"],
    "Home & Personal Care": ["soap", "detergent", "surf", "shampoo", "dove", "toothpaste"],
}
STOP_WORDS = {"do","you","have","bhaiya","hai","kya","chahiye","milega","ondu","kodi","ideya",
              "aur","wala","please","give","me","want","need","is","there","any","packet","pack",
              "ka","ki","ke","ko","a","the","for","rupees","rs","kilo","kg","g","gm","gram","litre","liter","l","ml"}


def _find_alias(text: str, aliases: list[str]) -> str | None:
    for alias in sorted(aliases, key=len, reverse=True):
        if re.search(r"(?<![a-z])" + re.escape(alias) + r"(?![a-z])", text):
            return alias
    return None


def extract_product_preview(transcript: str) -> ExtractedProduct:
    cleaned = transcript.strip()
    lower = re.sub(r"\s+", " ", cleaned.lower())
    brand = None
    brand_alias = None
    for canonical, aliases in BRAND_ALIASES.items():
        found = _find_alias(lower, aliases)
        if found:
            brand, brand_alias = canonical, found
            break

    pack_match = re.search(
        r"(\d+(?:\.\d+)?\s*(?:kg|kilo(?:gram)?s?|g|gm|grams?|l|litres?|liters?|ml|packets?|packs?))",
        lower,
    )
    pack_size = re.sub(r"\s+", "", pack_match.group(1)) if pack_match else None

    product_name = None
    for aliases, canonical in PRODUCT_ALIASES:
        if _find_alias(lower, aliases):
            product_name = canonical
            break

    category = "Grocery & Kirana"
    for cat_name, keywords in CATEGORY_RULES.items():
        if any(_find_alias(lower, [kw]) for kw in keywords):
            category = cat_name
            break

    if product_name:
        canonical = f"{brand} {product_name}" if brand else product_name
    else:
        tokens = re.findall(r"[a-zA-Z0-9]+", lower)
        useful = [w for w in tokens if w not in STOP_WORDS and not re.fullmatch(r"\d+(?:\.\d+)?", w)]
        if brand_alias:
            useful = [w for w in useful if w not in brand_alias.split()]
        canonical = " ".join(([brand] if brand else []) + useful[:3]).strip() or "Unclassified request"

    customer_match = re.search(r\"\\b(\\d{1,5})\\s+(?:customers?|people|shoppers?)\\b|\\b(?:customers?|people|shoppers?)\\s+(?:numbering\\s+)?(\\d{1,5})\\b\", lower)\n    customer_count = max(1, min(10000, int(customer_match.group(1) or customer_match.group(2)))) if customer_match else 1\n\n    confidence = 0.90 if product_name and brand else 0.82 if product_name or brand else 0.58\n    return ExtractedProduct(canonical_name=canonical, brand=brand, pack_size=pack_size,
        quantity=1, customer_count=customer_count, category=category, extraction_confidence=confidence)
