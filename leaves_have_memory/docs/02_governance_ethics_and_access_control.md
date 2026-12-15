# Leaves Have Memory — Governance, Ethics, Consent & Access Control Specification

> **Project:** *Leaves Have Memory: Ethnobotany in Transatlantic Orisha & Vodun Traditions*  
> **Document:** `02_governance_ethics_and_access_control.md`  
> **Status:** Architecture Design Draft v1.0  
> **Primary Policy Basis:** *Leaves Have Memory Prospectus* (pp. 3–6, "Ethics, Community Governance, and Access"), CARE Principles for Indigenous Data Governance, Local Contexts TK/BC Labels, and practitioner testimony across the corpus (including Rychelmy Imbiriba Veiga's critique of historical photographic surveillance and staging in Bahian Candomblé).

---

## 1. Ethical & Epistemic Architecture Principles

*Leaves Have Memory* documents living religious, healing, and botanical knowledge across West Africa (Benin, Nigeria, Togo), the Caribbean (Haiti, Cuba, Puerto Rico), South America (Brazil), and North American diasporic communities. Historical archives of African and Afro-diasporic religions were frequently compiled under colonial extraction, police criminalization of terreiros and Vodou peristyles, or museum collecting that severed plants and ritual objects from their custodians.

Consequently, governance in this system is **not a post-hoc UI filter**—it is enforced in the **storage layer, database schema, search/embedding pipeline, and export machinery**:

1. **No Homogenization Across Traditions:** Orisha/Ifá (Yorùbáland), Vodun/Fá (Benin/Togo), Haitian Vodou, Cuban Lukumí, Palo Monte, Abakuá, Candomblé (Ketu/Nagô, Jeje, Angola), Umbanda, and diasporic Brujería/Curanderismo are modeled as distinct, historically linked traditions—never collapsed into one pan-African or pan-diasporic system.
2. **Item- and Segment-Level Granular Consent:** As mandated in the Prospectus (p. 5), *a single contributor may assign different permissions to different items*—and even to different timecoded segments within a single audio-visual recording (e.g., an herbalist authorizes a public interview on leaf harvesting but restricts an initiatory chant sung at minute `04:12–05:03`).
3. **Explicit `ai_training` Opt-Out Enforcement:** Contributors explicitly control whether any record, transcript, image, or audio clip may be used for AI/ML model training or fine-tuning. Items with `allow_ai_training = FALSE` are technically isolated from third-party cloud LLM/ASR endpoints that retain training data, excluded from fine-tuning corpora, and stamped with machine-readable `TDM-Reservation` / `robots` / C2PA assertions.
4. **Right of Refusal & Non-Documentation:** Knowing *what must not be recorded* is an archival responsibility. When an elder, priest, or community declines documentation of an initiatory rite, sacred grove, or lineage secret, the archive records a **Non-Documentation Log** entry documenting the boundary *without capturing the secret content*.
5. **Preservation of Disagreement & Lineage Authority:** Earlier identifications, contested translations, and divergent lineage rules (e.g., whether a house initiates directly into Exu, or whether a given plant is taboo in *omiero*) are preserved side-by-side in an append-only revision and interpretation ledger rather than silently overwritten.
6. **Sovereign Location Protection:** Sensitive harvest sites, sacred groves (*igbó*), shrines (*assentamentos*, *bóvedas*, *peristyles*), and endangered plant habitats are protected through mandatory coordinate separation and automatic EXIF/GPS stripping on public derivatives.
7. **Reciprocal Return-to-Community:** Every participating house (*ilé*, *terreiro*, *sosyete*), family, and contributor receives usable, offline-capable **Community Return Packages** tailored for their own internal teaching and preservation.

---

## 2. Four-Tier Access Control Model

Every governable entity—`sources`, `media_assets`, `evidence_passages`, `plants`, `plant_ecology_observations`, `spells_and_remedies`, `rituals`, `spell_prayers_and_incantations`, and `places`—binds to an `access_policy_id` carrying one of four canonical **Access Tiers** defined in the Prospectus (p. 5):

| Tier (`access_tier`) | Visibility Scope | Public Search / Web UI | Vector / FTS Index Isolation | Export / Download Policy | Typical Content Examples |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`public`** | Open educational, scholarly, and public access | Visible (subject to attribution & license) | Indexed in `public` FTS + embedding partition | Allowed with citation, TK/BC notice, and `ai_training` header | Published ethnobotanical monographs; cleared public interviews; general *Materia Medica*; authorized non-initiatory recipes |
| **`community_limited`** | Authenticated members of the originating house/lineage/partner community + designated cultural stewards | Hidden from public search; metadata stub optional ONLY if `allow_public_stub = TRUE` | Indexed ONLY in tenant-scoped community partition; never merged into public index | Allowed only for authorized community members and Return Packages | Lineage-specific *oríkì* or songs; internal oral histories; family medicinal formulas; local harvest notes shared within a *terreiro* or *sosyete* |
| **`private`** | Originating contributor(s), designated family/lineage heirs, and assigned archival custodian | Completely hidden (no public stub) | No external/shared embeddings; optional encrypted local search for owner | Owner download & Return Package only | Personal testimonies awaiting review; unpublished draft field notes; family altar photos (*bóveda* / *assentamento*) |
| **`restricted`** | Sealed archival vault; access requires explicit multi-party approval (Contributor + Lineage Elder + Project Ethics Board) | Completely hidden; returns `404` / zero rows to unauthorized roles | **Strictly excluded** from ALL embeddings, LLM pipelines, and shared FTS | Prohibited without signed time-boxed access protocol | Initiatory protocols; trance/possession footage pending review; exact GPS coordinates of sacred groves or threatened plants; contested items under review or revocation |

### 2.1 Role-Based + Attribute-Based Access Control (RBAC + ABAC)

Access decisions evaluate four attributes simultaneously:

$$\text{Permit}(u, r, a) \iff \text{TierCheck}(u.\text{role}, u.\text{community\_ids}, r.\text{access\_tier}, r.\text{owner\_community\_id}) \land \text{PermissionFlag}(r, a) \land \neg r.\text{revoked}$$

Where:
- `u.role` $\in$ `{public_visitor, authenticated_researcher, community_member, lineage_elder, field_researcher, archive_steward, ethics_board}`
- `a` is the requested action mapped directly to the **8 Granular Consent Permissions** below.

---

## 3. Eight Granular Permissions Matrix

Directly implementing Prospectus p. 5, every `consent_records` row explicitly tracks **8 independent boolean/scoped permissions** (defaulting to **deny / `0`** when unconfirmed, following least-privilege ethics):

| # | Permission Column | Meaning & Enforcement Point |
| :--- | :--- | :--- |
| 1 | `allow_recording` | Permission to capture audio, video, photography, or field notes. Required before ingestion exits Quarantine. |
| 2 | `allow_quotation` | Permission to quote verbatim testimony (`evidence_passages`) in publications, database views, or scholarly apparatus. |
| 3 | `allow_translation` | Permission to translate spoken/written terms into other languages. Overridden at term/phrase level by `do_not_translate = TRUE` for sacred lexicons. |
| 4 | `allow_publication` | Permission to publish the record or derivative excerpts in digital archive portals, books, or articles. |
| 5 | `allow_exhibition` | Permission to display images, AV clips, or specimen context in museum, gallery, or community exhibitions. |
| 6 | `allow_teaching` | Permission to include the record in educational curricula, workshops, and community teaching toolkits. |
| 7 | `allow_commercial_reuse` | Permission for commercial licensing or monetization. **Default: `FALSE` (Non-Commercial).** |
| 8 | `allow_ai_training` | Permission for inclusion in AI/ML model training, fine-tuning, voice cloning, or generative synthesis datasets. **Default: `FALSE`.** |

### 3.1 Attribution & Anonymity Preferences

Each contributor (`people` table) and each individual consent record (`consent_records` table) specifies an `attribution_mode`:

- `named_with_title`: Full name plus religious/community title (e.g., *Babalorixá [Name], [House/Terreiro]*).
- `named_plain`: Personal name without religious office.
- `pseudonym`: Contributor-chosen pseudonym linked privately in the encrypted identity vault.
- `community_attributed`: Credited to the house, lineage, or collective (e.g., *Elders of Sosyete X*) rather than an individual.
- `anonymous`: Unattributed; internal ID sealed in restricted stewardship table for provenance and revocation only.

### 3.2 Compatibility with Local Contexts TK & BC Labels

To interoperate seamlessly with museums, herbaria, and international archives, `access_policies.tk_bc_labels_json` stores standard **Local Contexts** identifiers alongside our internal flags:

- **TK Labels:** `TK A` (Attribution), `TK C` (Culturally Sensitive), `TK S` (Secret/Sacred), `TK NC` (Non-Commercial), `TK CO` (Community Use Only), `TK MC` (Men/Women Restricted where lineage-specific), `TK V` (Verified).
- **BC Labels:** `BC P` (Provenance), `BC CL` (Consent Verified), `BC R` (Research Use), `BC NC` (Non-Commercial), `BC C` (Consent Non-Verified — used for legacy museum/herbarium specimens requiring community repatriation review).

---

## 4. Technical Enforcement Architecture

```mermaid
flowchart TD
    REQ["Client / API / Export Request\n(user_role, community_ids, action)"] --> AUTH["AuthN & Policy Decision Point (PDP)"]
    AUTH --> RLS["Database Enforcement\n(PostgreSQL RLS / SQLite Views)"]
    AUTH --> SEARCH["Search & Retrieval Router"]
    AUTH --> MEDIA["Signed Media Proxy Broker"]

    RLS -->|"tier = public"| PUB_DB[("Public Read Views")]
    RLS -->|"tier = community_limited\nAND member match"| COM_DB[("Community Partition")]
    RLS -->|"tier = private/restricted\nAND steward/owner"| VAULT_DB[("Encrypted Vault Partition")]

    SEARCH -->|"Pre-filter by tier & community\nBEFORE scoring"| FTS["Permission-Scoped FTS5 / BM25"]
    SEARCH -->|"Only allow_ai_training OR\nconsent-cleared retrieval"| VEC["Segregated Vector Indexes\n(Never mix restricted into public)"]

    MEDIA -->|"Strip EXIF/GPS + apply\nsegment blur/mute redactions"| CDN["Public Derivative Storage"]
    MEDIA -->|"KMS-encrypted, no public URL"| MASTER["Archival Master Vault (AIP)"]
```

### 4.1 Database Enforcement: PostgreSQL RLS (Production) & SQLite Views (Prototype)

In **production PostgreSQL**, Row-Level Security (RLS) ensures application bugs cannot accidentally leak restricted records:

```sql
-- Example PostgreSQL Row-Level Security policy on spells_and_remedies
ALTER TABLE spells_and_remedies ENABLE ROW LEVEL SECURITY;

CREATE POLICY lhm_access_tier_select ON spells_and_remedies
FOR SELECT USING (
    EXISTS (
        SELECT 1
        FROM access_policies ap
        WHERE ap.id = spells_and_remedies.access_policy_id
          AND ap.revocation_status = 'active'
          AND (
              ap.access_tier = 'public'
              OR current_setting('app.user_role', true) IN ('archive_steward', 'ethics_board')
              OR (
                  ap.access_tier = 'community_limited'
                  AND ap.owner_community_id = ANY(
                      string_to_array(current_setting('app.community_ids', true), ',')
                  )
              )
              OR (
                  ap.access_tier = 'private'
                  AND ap.primary_contributor_id = current_setting('app.person_id', true)
              )
          )
    )
);
```

In the **SQLite prototype** (`schema/leaves_have_memory.sql`), equivalent enforcement is implemented via:
1. Dedicated read views (`v_public_plants`, `v_public_spells`, `v_public_rituals`, `v_public_beings`, `v_public_evidence_passages`, `v_ai_training_eligible_corpus`) that hard-filter `ap.access_tier = 'public' AND ap.revocation_status = 'active'` (and `cr.allow_ai_training = 1` for AI exports).
2. Application-layer policy checks in `src/query_db.py` simulating `--role public|community|researcher|steward` and verifying in `tests/verify_db.py` that `restricted` and `private` rows return **0 hits** to public callers.

### 4.2 AI / ML Training & Inference Isolation Policy

Because audio-visual ingestion uses ASR (speech-to-text), diarization, and multimodal entity extraction, the pipeline enforces strict **Compute Sovereignty Routing**:

| Record Access Tier | `allow_ai_training` | Permitted Processing Infrastructure | Index & Export Rules |
| :--- | :---: | :--- | :--- |
| `public` | `TRUE` | Cloud APIs (zero-retention preferred) or Self-Hosted | Eligible for public search, retrieval embeddings, and explicitly opted-in AI datasets |
| `public` | `FALSE` | **Zero-Data-Retention (ZDR) enterprise APIs** or **Self-Hosted / Local GPU** only | Eligible for public search & internal retrieval; **excluded** from training/fine-tuning exports; HTTP/API responses emit `X-Robots-Tag: noai, noimageai` and `TDM-Reservation: 1` |
| `community_limited` | `FALSE` (default) | **Self-Hosted / On-Premises Local Models ONLY** (e.g., local Whisper/MMS, local open-weights LLM) | Indexed only in community-encrypted partition; zero external API calls |
| `private` / `restricted` | `FALSE` (mandatory) | **Air-gapped / Local Sovereign Workstation ONLY** (or human-only transcription without ML if requested by elder) | **Zero embeddings generated**; never sent over network to third-party inference providers |

---

## 5. Protected Location Obfuscation & EXIF Sanitization

Field media prototyping demonstrates why automated geospatial sanitization is mandatory:
- **Smartphone EXIF GPS Case Study (`field_photo_sample.jpg`):** Standard mobile field photographs (e.g., `4032×3024` HDR smartphone JPEGs of ceremonial calabash vessels) routinely embed a live **EXIF GPS IFD (`0x8825`)** with precise capture coordinates.
- If uploaded raw to a web archive, exact GPS tags could expose a private practitioner's home altar, a *terreiro*, a sacred forest grove, or a rare medicinal plant stand vulnerable to commercial poaching.

### 5.1 Four Geo-Precision Policies (`places.geo_precision_policy`)

| Policy | Vaulted Precision (`place_sensitive_geometries`, restricted table) | Public Export (`places` public columns) | Use Case |
| :--- | :--- | :--- | :--- |
| `exact` | Exact lat/lon | Exact lat/lon | Public botanical gardens, museums, and university herbaria |
| `municipality_only` | Exact lat/lon (if consented) | Municipality / city centroid (e.g., *Regional Urban Center*) | Community markets, *botánicas*, neighborhood gardens |
| `region_only` | Exact lat/lon (vaulted) or not collected | State / Department / Biome (e.g., *Bahia, Brazil* or *Plateau Department, Benin*) | Wild-harvested vulnerable species (e.g., *Santalum album*, *Salvia apiana*, rare forest barks) |
| `redacted_sacred` | **Not stored in DB** (or vaulted encrypted offline only) | Region + landscape typology only (e.g., *"Sacred forest grove — West Africa"*; `public_lat = NULL, public_lon = NULL`) | Sacred groves (*igbó*), private *terreiros*/*peristyles*, initiatory shrines |

### 5.2 Media Metadata Sanitization Rule
At Stage 1 of ingestion, **every** public derivative image/video passes through deterministic metadata stripping (`exiftool -all= -tagsFromFile @ -Orientation -ColorSpace ...` / `ffmpeg -map_metadata -1`) while the untouched master is vaulted inside the encrypted OAIS Archival Information Package (AIP).

---

## 6. Right of Refusal & Non-Documentation Protocol

Drawing on Prospectus p. 5 ("decisions about what must remain unrecorded"), the database includes a dedicated `non_documentation_log` table.

**When to log an entry:**
- An elder stops a recording or asks that a specific prayer, herb preparation, or shrine room not be filmed.
- A community decides during post-field review that an already-captured segment crossed an initiatory boundary.
- A historical museum/archival item (e.g., a 1940s trance photograph as discussed by Rychelmy Imbiriba Veiga in *Exu_English_Translation.docx*) is flagged by living lineage custodians as improperly recorded.

**What IS stored:** `id`, `session_id`, `place_id` (generalized), `tradition_id`, `decided_by_person_id` (or role), `boundary_category` (`initiatory_secret`, `trance_possession`, `sacred_site_protection`, `personal_privacy`, `endangered_species`, `historical_harm_review`), `public_explanation` (e.g., *"Initiatory omiero song omitted at request of presiding Babalorixá"*), `decided_at`.

**What is NEVER stored:** No transcription, paraphrase, secret plant name, or unredacted audio snippet of the refused content. If already recorded prior to post-capture refusal, the raw segment undergoes cryptographic erasure (or sealed quarantine if contributor explicitly elects private family-only archival custody).

---

## 7. Consent Revocation, Segment Redaction & Takedown SLA

Consent in *Leaves Have Memory* is **living and revocable**. If a contributor or authorized lineage successor requests a restriction change, anonymization, or full withdrawal:

```mermaid
sequenceDiagram
    participant E as Contributor / Elder
    participant S as Archive Steward
    participant DB as Canonical Database
    participant IDX as FTS & Vector Indexes
    participant AV as Media Derivative Pipeline
    participant RET as Return Packages

    E->>S: Revocation / Restriction Request (oral or written)
    S->>DB: Append revision to consent_records + set revocation_status='revoked' (or tighten tier)
    Note over DB: Immediate RLS cut-off (< 1 sec) removes item from public/API queries
    DB->>IDX: Emit asynchronous PurgeEvent(entity_id, media_id)
    IDX->>IDX: Delete FTS rows & drop/rebuild affected vector chunks (SLA < 1 hour)
    DB->>AV: Trigger segment redaction (mute/blur/trim) or derivative purge
    AV->>AV: Invalidate CDN cache + regenerate redacted public proxy
    S->>RET: Log immutable audit receipt & send confirmation to Contributor
```

**Hard SLA Guarantees:**
1. **Immediate Visibility Cutoff (< 1 second):** Updating `access_policies.revocation_status` or `access_tier` immediately hides the record across all RLS-protected views and API endpoints.
2. **Search & Vector Purge (< 1 hour):** Automated worker deletes matching rows from FTS5/BM25 and vector collections (verified by automated regression query confirming 0 retrieval hits).
3. **Media Derivative & CDN Invalidation (< 24 hours):** Public HLS/MP4 proxies, thumbnails, and transcripts are deleted or replaced with segment-redacted proxies.
4. **Immutable Audit Trail:** The revocation event itself is logged in `record_revisions` (without exposing the revoked content) so future stewards understand why a previously referenced ID is absent.

---

## 8. Botanical Safety, Toxicity & Ecological Conservation Guardrails

Ethnobotanical texts in our corpus document plants that are **acutely toxic, hallucinogenic, abortifacient, or ecologically endangered**. Ethical stewardship requires surfacing clear, non-alarmist harm-reduction and conservation metadata alongside *Materia Medica* and *Materia Àṣẹ*:

| Risk Class (`safety_class`) | Real Corpus Examples | Mandatory UI & API Behavior |
| :--- | :--- | :--- |
| `acutely_toxic_or_lethal` | *Brugmansia spp.* (Florez p. 61; *Trombeta/Àgogó* in Umbanda), *Abrus precatorius* (*Peonía* seeds, Quiros-Moran p. 163), *Erythrophleum suaveolens* (*Epo Ọbọ* bark, Ṣàngó note), *Ricinus communis* raw seeds (Florez p. 104), *Dieffenbachia* (*Comigo-ninguém-pode*, Umbanda), *Jatropha gossypiifolia* latex/seeds (*Pinhão roxo / Tua Tua*) | Prominent **External/Ritual Only — Toxic** banner; never render as internal dosage advice; display practitioner safety notes verbatim (e.g., Florez p. 61: *"Do not consume any part of the plant or use it topically; use only as diluted botanical essence"*). |
| `contraindicated_pregnancy_or_medical` | *Dysphania ambrosioides* (*Apazote*, Florez p. 51), *Ruta graveolens* (*Ruda*, Florez p. 58), *Sassafras albidum* oil (safrole, Florez p. 139), *Carphephorus odoratissimus* (*Deer's tongue* coumarin, Florez p. 149), *Ipomoea jalapa* (*High John* purgative, Florez p. 138), *Brunfelsia grandiflora* (*Chiric sanango*, Florez p. 47) | Structured `contraindications` tag displayed before recipe steps; automatic disclaimer separating archival documentation from medical advice. |
| `ecologically_threatened` | *Santalum album* (Indian sandalwood — IUCN Vulnerable, Florez p. 54), *Salvia apiana* (white sage — overharvested, Florez p. 64), *Hydrastis canadensis* (goldenseal — CITES App. II, Florez p. 148), *Myracrodruon urundeuva* (*Aroeira-do-sertão*, Umbanda) | Surface `conservation_status`, promote documented sustainable/diasporic **substitutions** (`plant_substitutions` table), and default harvest locations to `region_only` obfuscation. |

---

## 9. Community Return Packages (`return_packages`)

To guarantee that *Leaves Have Memory* enriches participating communities rather than extracting from them:
- Every completed field campaign generates an offline-first **Community Return Bundle** (encrypted USB/SSD + static self-contained HTML viewer requiring zero internet or cloud login).
- Contents include: full-resolution authorized videos/audio, synchronized bilingual subtitles & transcripts (preserving Yorùbá/Fon/Kreyòl diacritics), printable multilingual plant cards (*Materia Medica* & *Materia Àṣẹ*), and a plain-language copy of all signed/oral consent records with simple instructions for requesting future updates or restrictions.
- All return distributions are tracked in `return_packages` (`community_id`, `delivered_at`, `delivery_medium`, `recipient_person_id`, `bundle_sha256`, `included_record_count`) so reciprocity is audited with the same rigor as technical backups.
