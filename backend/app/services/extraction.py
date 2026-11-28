"""Foundation product-extraction & sample demand-summary helpers."""

import re
from app.schemas.foundation import DemandGroupItem, DemandSummaryResponse, ExtractedProduct

KNOWN_BRANDS = [
    "Aashirvaad",
    "Amul",
    "Nandini",
    "Maggi",
    "Bru",
    "Tata",
    "Fortune",
    "Parle",
    "Britannia",
    "Surf Excel",
    "Dove",
]

CATEGORY_RULES = {
    "Dairy & Beverages": ["milk", "haalu", "taaza", "nandini", "amul", "coffee", "tea", "bru", "curd"],
    "Staples & Grains": ["atta", "aata", "flour", "rice", "dal", "oil", "fortune", "sugar", "salt"],
    "Snacks & Instant": ["maggi", "biscuit", "parle", "chips", "noodles", "britannia"],
    "Home & Personal Care": ["soap", "detergent", "surf", "shampoo", "dove", "toothpaste"],
}


def extract_product_preview(transcript: str) -> ExtractedProduct:
    """Lightweight deterministic extractor for foundation testing (no LLM cost)."""
    cleaned = transcript.strip()
    lower = cleaned.lower()

    brand = next((b for b in KNOWN_BRANDS if b.lower() in lower), None)

    pack_match = re.search(
        r"(\d+(?:\.\d+)?\s*(?:kg|kilo|g|gm|gram|l|litre|liter|ml|pack|packet|rs|rupees))",
        lower,
    )
    pack_size = pack_match.group(1) if pack_match else None

    category = "Grocery & Kirana"
    for cat_name, keywords in CATEGORY_RULES.items():
        if any(kw in lower for kw in keywords):
            category = cat_name
            break

    # Build a clean canonical label
    words = [
        w for w in re.split(r"\s+", cleaned)
        if w.lower().strip(".,?!") not in {"do", "you", "have", "bhaiya", "hai", "kya", "chahiye", "milega", "ondu", "kodi", "ideya", "aur", "wala"}
    ]
    canonical = " ".join(words[:5]).strip(".,?!") or cleaned[:40]
    confidence = 0.88 if (brand or pack_size) else 0.68

    return ExtractedProduct(
        canonical_name=canonical,
        brand=brand,
        pack_size=pack_size,
        quantity=1,
        category=category,
        extraction_confidence=confidence,
    )


def get_sample_demand_summary() -> DemandSummaryResponse:
    """Return clearly labeled sample foundation demand data for dashboard preview."""
    groups = [
        DemandGroupItem(
            id="dg-1",
            product_name="Aashirvaad Select Atta (5 kg)",
            category="Staples & Grains",
            request_count=14,
            top_language="hi / mixed",
            urgency="high",
            sample_phrases=[
                "Bhaiya Aashirvaad atta 5 kilo hai kya?",
                "5kg wheat flour Aashirvaad chahiye",
            ],
        ),
        DemandGroupItem(
            id="dg-2",
            product_name="Nandini GoodLife Milk (500 ml)",
            category="Dairy & Beverages",
            request_count=11,
            top_language="kn / mixed",
            urgency="high",
            sample_phrases=[
                "Ondu Nandini half-litre packet kodi",
                "Nandini slim milk 500ml ideya?",
            ],
        ),
        DemandGroupItem(
            id="dg-3",
            product_name="Tata Sampann Toor Dal (1 kg)",
            category="Staples & Grains",
            request_count=8,
            top_language="en",
            urgency="medium",
            sample_phrases=[
                "Do you have Tata Sampann toor dal 1 kg?",
                "Tata unpolished toor dal 1 kilo",
            ],
        ),
        DemandGroupItem(
            id="dg-4",
            product_name="Bru Instant Coffee (₹10 Sachet)",
            category="Dairy & Beverages",
            request_count=6,
            top_language="mixed",
            urgency="medium",
            sample_phrases=[
                "Bru 10 rupees coffee pack kodi",
                "Bru instant chota pouch milega?",
            ],
        ),
        DemandGroupItem(
            id="dg-5",
            product_name="Surf Excel Matic Liquid (1 L)",
            category="Home & Personal Care",
            request_count=4,
            top_language="en",
            urgency="low",
            sample_phrases=[
                "Surf Excel liquid front load 1 litre",
            ],
        ),
    ]
    return DemandSummaryResponse(
        source="sample_foundation_data",
        store_name="Demo Kirana Store (Foundation Preview)",
        total_unmet_requests=sum(g.request_count for g in groups),
        groups=groups,
    )
