import type { DemandSummaryResponse, SchemaTableSpec, SpeechProviderInfo } from "../types/reqvia";

export const VOICE_PRESETS = [
  {
    id: "hinglish",
    label: "Hinglish",
    badge: "HI + EN",
    text: "Bhaiya Aashirvaad atta 5kg hai kya?",
    hint: "mixed" as const,
  },
  {
    id: "kannada",
    label: "Kannada + EN",
    badge: "KN + EN",
    text: "Ondu Nandini 500ml milk packet kodi",
    hint: "mixed" as const,
  },
  {
    id: "hindi",
    label: "Hindi",
    badge: "HI",
    text: "भैया 1 किलो टाटा नमक मिलेगा क्या?",
    hint: "hi" as const,
  },
  {
    id: "english",
    label: "English",
    badge: "EN",
    text: "Do you have Amul Taaza 1 litre tetra pack?",
    hint: "en" as const,
  },
  {
    id: "noisy",
    label: "Noisy Counter",
    badge: "LOW CONF",
    text: "Bru 10 rupees chota coffee pouch...",
    hint: "auto" as const,
  },
];

export const FALLBACK_PROVIDERS: SpeechProviderInfo[] = [
  {
    id: "mock",
    name: "Local Foundation Simulator",
    status: "ready_mock",
    languages_priority: ["en", "hi", "kn", "mixed"],
    cost_model: "Free (Local/Offline)",
    notes: "Validates pipeline contracts without paid APIs.",
  },
  {
    id: "whisper",
    name: "OpenAI Whisper",
    status: "unconfigured_planned",
    languages_priority: ["en", "hi", "kn (verify)"],
    cost_model: "Paid per-minute API or GPU self-host",
    notes: "Strong English/Hindi; Kannada & code-mixing require benchmark evaluation.",
  },
  {
    id: "ai4bharat",
    name: "AI4Bharat (IndicWhisper)",
    status: "unconfigured_planned",
    languages_priority: ["hi", "kn", "ta", "te", "ml", "en-IN"],
    cost_model: "Open-weights (requires GPU/high-RAM hosting)",
    notes: "Purpose-built for Indian languages; requires ML compute hosting.",
  },
  {
    id: "bhashini",
    name: "Bhashini (ULCA)",
    status: "unconfigured_planned",
    languages_priority: ["hi", "kn", "ta", "te", "ml", "en"],
    cost_model: "Free/subsidized API tier (registration & rate limits)",
    notes: "Lightweight REST integration; uptime and code-mixing accuracy must be evaluated.",
  },
];

export const FALLBACK_DEMAND_SUMMARY: DemandSummaryResponse = {
  source: "sample_foundation_data",
  store_name: "Demo Kirana Store (Foundation Preview)",
  total_unmet_requests: 43,
  groups: [
    {
      id: "dg-1",
      product_name: "Aashirvaad Select Atta (5 kg)",
      category: "Staples & Grains",
      request_count: 14,
      top_language: "hi / mixed",
      urgency: "high",
      sample_phrases: [
        "Bhaiya Aashirvaad atta 5 kilo hai kya?",
        "5kg wheat flour Aashirvaad chahiye",
      ],
    },
    {
      id: "dg-2",
      product_name: "Nandini GoodLife Milk (500 ml)",
      category: "Dairy & Beverages",
      request_count: 11,
      top_language: "kn / mixed",
      urgency: "high",
      sample_phrases: [
        "Ondu Nandini half-litre packet kodi",
        "Nandini slim milk 500ml ideya?",
      ],
    },
    {
      id: "dg-3",
      product_name: "Tata Sampann Toor Dal (1 kg)",
      category: "Staples & Grains",
      request_count: 8,
      top_language: "en",
      urgency: "medium",
      sample_phrases: [
        "Do you have Tata Sampann toor dal 1 kg?",
        "Tata unpolished toor dal 1 kilo",
      ],
    },
    {
      id: "dg-4",
      product_name: "Bru Instant Coffee (₹10 Sachet)",
      category: "Dairy & Beverages",
      request_count: 6,
      top_language: "mixed",
      urgency: "medium",
      sample_phrases: [
        "Bru 10 rupees coffee pack kodi",
        "Bru instant chota pouch milega?",
      ],
    },
    {
      id: "dg-5",
      product_name: "Surf Excel Matic Liquid (1 L)",
      category: "Home & Personal Care",
      request_count: 4,
      top_language: "en",
      urgency: "low",
      sample_phrases: ["Surf Excel liquid front load 1 litre"],
    },
  ],
};

export const SCHEMA_TABLES: SchemaTableSpec[] = [
  {
    name: "stores",
    purpose: "Represents each retail shop (kirana or future retail category).",
    primaryKey: "id (uuid)",
    foreignKeys: ["None (root tenant table)"],
    indexes: ["Primary Key B-tree on id"],
    rlsPolicy: "SELECT / UPDATE allowed only when id = current_user_store_id().",
    columns: [
      { name: "id", type: "uuid", note: "PK" },
      { name: "name", type: "text", note: "Shop display name" },
      { name: "category", type: "text", note: "Default: grocery_kirana" },
      { name: "preferred_languages", type: "text[]", note: "e.g. {'en','hi','kn'}" },
    ],
  },
  {
    name: "user_profiles",
    purpose: "Maps Supabase auth.users to a store_id and role (owner | staff).",
    primaryKey: "id (uuid -> auth.users.id)",
    foreignKeys: ["store_id -> stores.id (ON DELETE CASCADE)"],
    indexes: ["PK on id"],
    rlsPolicy: "SELECT scoped to store_id = current_user_store_id(); UPDATE own row only.",
    columns: [
      { name: "id", type: "uuid", note: "PK & FK to auth.users" },
      { name: "store_id", type: "uuid", note: "FK to stores.id" },
      { name: "full_name", type: "text", note: "Shopkeeper name" },
      { name: "role", type: "text", note: "owner | staff" },
    ],
  },
  {
    name: "customer_requests",
    purpose: "Stores every recorded voice/text ask with immutable original_transcript.",
    primaryKey: "id (uuid)",
    foreignKeys: [
      "store_id -> stores.id",
      "recorded_by -> user_profiles.id",
      "product_id -> products.id",
      "demand_group_id -> demand_groups.id",
    ],
    indexes: [
      "(store_id, created_at DESC)",
      "Partial index (store_id, created_at DESC) WHERE needs_review = true",
    ],
    rlsPolicy: "ALL operations require store_id = current_user_store_id().",
    columns: [
      { name: "original_transcript", type: "text", note: "Immutable raw STT output" },
      { name: "corrected_transcript", type: "text", note: "Shopkeeper manual edit" },
      { name: "detected_language", type: "text", note: "en | hi | kn | mixed" },
      { name: "stt_confidence", type: "numeric(4,3)", note: "< 0.70 flags needs_review" },
    ],
  },
  {
    name: "products",
    purpose: "Canonical normalized products per store (brand + pack size).",
    primaryKey: "id (uuid)",
    foreignKeys: ["store_id -> stores.id"],
    indexes: ["Unique (store_id, lower(canonical_name), coalesce(pack_size, ''))"],
    rlsPolicy: "ALL operations require store_id = current_user_store_id().",
    columns: [
      { name: "canonical_name", type: "text", note: "Normalized product title" },
      { name: "brand", type: "text", note: "e.g. Aashirvaad, Nandini" },
      { name: "pack_size", type: "text", note: "e.g. 5 kg, 500 ml" },
      { name: "category", type: "text", note: "Retail category" },
    ],
  },
  {
    name: "demand_groups",
    purpose: "Aggregated unmet demand counts for stocking decisions.",
    primaryKey: "id (uuid)",
    foreignKeys: ["store_id -> stores.id", "product_id -> products.id"],
    indexes: ["(store_id, status, request_count DESC)"],
    rlsPolicy: "ALL operations require store_id = current_user_store_id().",
    columns: [
      { name: "group_label", type: "text", note: "Display title in dashboard" },
      { name: "request_count", type: "integer", note: "Incremented on similar asks" },
      { name: "status", type: "text", note: "open | ordered | stocked | dismissed" },
      { name: "last_requested_at", type: "timestamptz", note: "Recency sorting" },
    ],
  },
];
