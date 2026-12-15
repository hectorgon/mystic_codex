-- =============================================================================
-- Leaves Have Memory: Ethnobotany in Transatlantic Orisha & Vodun Traditions
-- Canonical Relational & FTS5 Database Schema (SQLite 3.37+ Prototype)
-- Portable to PostgreSQL 16 + PostGIS + pgvector + Row-Level Security (RLS)
--
-- Implements all 7 Prospectus Record Layers:
--   1. Identity & Language          (botanical_taxa, plants, plant_names, mappings)
--   2. People & Authority           (traditions, communities_houses, people, affiliations)
--   3. Place & Ecology              (places, place_sensitive_geometries, ecology, substitutions)
--   4. Practice & Meaning           (plant_tradition_profiles, materia, beings, spells, rituals)
--   5. Media & Sources              (sources, media_assets, evidence_passages, links)
--   6. Permissions & Access         (consent_records, access_policies, non_documentation_log, return_packages)
--   7. Review & Revision            (record_revisions, interpretations_and_disputes, ingestion_jobs)
-- =============================================================================

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA encoding = 'UTF-8';

-- =============================================================================
-- LAYER 2: TRADITIONS, COMMUNITIES/HOUSES, PEOPLE & AUTHORITY
-- =============================================================================

CREATE TABLE IF NOT EXISTS traditions (
    id                  TEXT PRIMARY KEY,
    name                TEXT NOT NULL UNIQUE,
    native_name         TEXT,
    region_origin       TEXT NOT NULL,
    tradition_family    TEXT NOT NULL CHECK (tradition_family IN (
                            'west_african_indigenous',
                            'central_african_indigenous',
                            'afro_caribbean',
                            'afro_brazilian',
                            'afro_diasporic_syncretic',
                            'indigenous_americas',
                            'comparative_multi_tradition'
                        )),
    primary_languages   TEXT NOT NULL, -- JSON array of ISO 639-3 codes
    description         TEXT NOT NULL,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS communities_houses (
    id                  TEXT PRIMARY KEY,
    name                TEXT NOT NULL,
    house_type          TEXT NOT NULL CHECK (house_type IN (
                            'ile', 'terreiro', 'sosyete', 'temple',
                            'family_lineage', 'botanical_garden', 'herbarium',
                            'museum', 'university_lab', 'market', 'community_org'
                        )),
    tradition_id        TEXT REFERENCES traditions(id),
    nation_or_lineage   TEXT, -- e.g. Ketu/Nagô, Jeje, Angola, Oyo, Arada, Rada, Petwo
    country_iso2        TEXT,
    region_name         TEXT,
    description         TEXT,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS people (
    id                      TEXT PRIMARY KEY,
    display_name            TEXT NOT NULL,
    religious_title         TEXT, -- e.g. Babaláwo, Babalorixá, Iyalorixá, Manbo, Houngan, Curandera, Tata
    roles_json              TEXT NOT NULL DEFAULT '[]', -- JSON array of roles
    age_cohort              TEXT, -- e.g. elder, adult, youth, unspecified (distinct from ritual seniority)
    ritual_seniority_years  INTEGER,
    ritual_seniority_note   TEXT, -- distinguishes chronological age vs initiation/apprenticeship seniority
    authority_basis         TEXT, -- initiation, family lineage, apprenticeship, botanical science, community recognition
    attribution_mode        TEXT NOT NULL DEFAULT 'named_with_title' CHECK (attribution_mode IN (
                                'named_with_title', 'named_plain', 'pseudonym',
                                'community_attributed', 'anonymous'
                            )),
    affiliation_summary     TEXT,
    biography               TEXT,
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS person_lineage_affiliations (
    id                  TEXT PRIMARY KEY,
    person_id           TEXT NOT NULL REFERENCES people(id) ON DELETE CASCADE,
    community_id        TEXT NOT NULL REFERENCES communities_houses(id) ON DELETE CASCADE,
    tradition_id        TEXT REFERENCES traditions(id),
    role_in_house       TEXT NOT NULL,
    start_year          INTEGER,
    end_year            INTEGER,
    notes               TEXT,
    UNIQUE(person_id, community_id, role_in_house)
);

-- =============================================================================
-- LAYER 6: PERMISSIONS, CONSENT, ACCESS TIERS, REFUSAL & RETURN PACKAGES
-- =============================================================================

CREATE TABLE IF NOT EXISTS consent_records (
    id                      TEXT PRIMARY KEY,
    contributor_person_id   TEXT REFERENCES people(id),
    community_id            TEXT REFERENCES communities_houses(id),
    consent_mode            TEXT NOT NULL CHECK (consent_mode IN (
                                'written_signed', 'oral_audio_recorded', 'oral_video_recorded',
                                'institutional_mou', 'published_text_citation', 'legacy_pending_clearance'
                            )),
    consent_date            TEXT,
    consent_artifact_uri    TEXT,
    -- 8 Granular Permissions from Prospectus p. 5 (default 0 = deny)
    allow_recording         INTEGER NOT NULL DEFAULT 0 CHECK (allow_recording IN (0, 1)),
    allow_quotation         INTEGER NOT NULL DEFAULT 0 CHECK (allow_quotation IN (0, 1)),
    allow_translation       INTEGER NOT NULL DEFAULT 0 CHECK (allow_translation IN (0, 1)),
    allow_publication       INTEGER NOT NULL DEFAULT 0 CHECK (allow_publication IN (0, 1)),
    allow_exhibition        INTEGER NOT NULL DEFAULT 0 CHECK (allow_exhibition IN (0, 1)),
    allow_teaching          INTEGER NOT NULL DEFAULT 0 CHECK (allow_teaching IN (0, 1)),
    allow_commercial_reuse  INTEGER NOT NULL DEFAULT 0 CHECK (allow_commercial_reuse IN (0, 1)),
    allow_ai_training       INTEGER NOT NULL DEFAULT 0 CHECK (allow_ai_training IN (0, 1)),
    attribution_mode        TEXT NOT NULL DEFAULT 'named_with_title' CHECK (attribution_mode IN (
                                'named_with_title', 'named_plain', 'pseudonym',
                                'community_attributed', 'anonymous'
                            )),
    status                  TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'amended', 'revoked')),
    notes                   TEXT,
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS access_policies (
    id                      TEXT PRIMARY KEY,
    policy_label            TEXT NOT NULL,
    access_tier             TEXT NOT NULL CHECK (access_tier IN (
                                'public', 'community_limited', 'private', 'restricted'
                            )),
    consent_record_id       TEXT REFERENCES consent_records(id),
    owner_community_id      TEXT REFERENCES communities_houses(id),
    primary_contributor_id  TEXT REFERENCES people(id),
    allow_public_stub       INTEGER NOT NULL DEFAULT 0 CHECK (allow_public_stub IN (0, 1)),
    tk_bc_labels_json       TEXT NOT NULL DEFAULT '[]', -- Local Contexts TK/BC Labels e.g. ["TK A","TK NC","BC P"]
    revocation_status       TEXT NOT NULL DEFAULT 'active' CHECK (revocation_status IN ('active', 'under_review', 'revoked')),
    rationale               TEXT,
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS non_documentation_log (
    id                      TEXT PRIMARY KEY,
    session_ref             TEXT,
    tradition_id            TEXT REFERENCES traditions(id),
    community_id            TEXT REFERENCES communities_houses(id),
    decided_by_person_id    TEXT REFERENCES people(id),
    decided_by_role         TEXT NOT NULL,
    boundary_category       TEXT NOT NULL CHECK (boundary_category IN (
                                'initiatory_secret', 'trance_possession', 'sacred_site_protection',
                                'personal_privacy', 'endangered_species', 'historical_harm_review'
                            )),
    -- Records ONLY the boundary rationale, NEVER the secret content itself
    public_explanation      TEXT NOT NULL,
    decided_at              TEXT NOT NULL,
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS return_packages (
    id                      TEXT PRIMARY KEY,
    community_id            TEXT NOT NULL REFERENCES communities_houses(id),
    recipient_person_id     TEXT REFERENCES people(id),
    package_title           TEXT NOT NULL,
    delivery_medium         TEXT NOT NULL CHECK (delivery_medium IN ('encrypted_usb', 'encrypted_ssd', 'offline_web_bundle', 'printed_handbook', 'institutional_deposit')),
    included_record_count   INTEGER NOT NULL DEFAULT 0,
    bundle_sha256           TEXT,
    delivered_at            TEXT,
    status                  TEXT NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'assembled', 'delivered', 'verified')),
    notes                   TEXT
);

-- =============================================================================
-- LAYER 3: PLACES, LANDSCAPES & PROTECTED LOCATION OBFUSCATION
-- =============================================================================

CREATE TABLE IF NOT EXISTS places (
    id                      TEXT PRIMARY KEY,
    name                    TEXT NOT NULL,
    country_iso2            TEXT,
    region_name             TEXT,
    municipality_name       TEXT,
    landscape_type          TEXT NOT NULL CHECK (landscape_type IN (
                                'home_garden', 'sacred_grove', 'forest', 'herb_market',
                                'farm', 'botanica_pharmacy', 'religious_compound',
                                'river_waterway', 'coastal', 'community_space',
                                'museum_herbarium', 'urban_diaspora', 'region_macro'
                            )),
    geo_precision_policy    TEXT NOT NULL DEFAULT 'municipality_only' CHECK (geo_precision_policy IN (
                                'exact', 'municipality_only', 'region_only', 'redacted_sacred'
                            )),
    public_lat              REAL, -- NULL whenever geo_precision_policy IN ('region_only', 'redacted_sacred')
    public_lon              REAL,
    ecological_notes        TEXT,
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- Restricted vault table: in production PostgreSQL, isolated in separate schema/KMS encryption
CREATE TABLE IF NOT EXISTS place_sensitive_geometries (
    place_id                TEXT PRIMARY KEY REFERENCES places(id) ON DELETE CASCADE,
    exact_lat               REAL,
    exact_lon               REAL,
    elevation_m             REAL,
    source_exif_stripped    INTEGER NOT NULL DEFAULT 1 CHECK (source_exif_stripped IN (0, 1)),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    custodian_notes         TEXT
);

-- =============================================================================
-- LAYER 5: SOURCES, MEDIA ASSETS & MIRRORING BRIDGE PROVENANCE
-- =============================================================================

CREATE TABLE IF NOT EXISTS sources (
    id                      TEXT PRIMARY KEY,
    title                   TEXT NOT NULL,
    source_type             TEXT NOT NULL CHECK (source_type IN (
                                'published_book', 'academic_article', 'thesis',
                                'practitioner_note', 'field_video', 'field_audio',
                                'field_photograph', 'herbarium_specimen', 'museum_object',
                                'project_prospectus', 'reading_list'
                            )),
    authors_text            TEXT NOT NULL,
    publication_year        INTEGER,
    publisher_or_venue      TEXT,
    isbn_doi_catalog_id     TEXT,
    primary_language        TEXT NOT NULL, -- ISO 639-3
    tradition_id            TEXT REFERENCES traditions(id),
    file_rel_path           TEXT,
    sha256                  TEXT UNIQUE,
    size_bytes              INTEGER,
    provenance_tier         TEXT NOT NULL DEFAULT 'published_reference' CHECK (provenance_tier IN (
                                'published_reference', 'field_primary_consented',
                                'institutional_archive', 'legacy_pending_clearance'
                            )),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    citation_apa            TEXT NOT NULL,
    notes                   TEXT,
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS media_assets (
    id                      TEXT PRIMARY KEY,
    source_id               TEXT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    media_kind              TEXT NOT NULL CHECK (media_kind IN (
                                'pdf_document', 'docx_document', 'pages_document',
                                'video_master', 'audio_master', 'photo_master',
                                'video_proxy', 'audio_asr_wav', 'keyframe_image', 'herbarium_scan'
                            )),
    file_uri                TEXT NOT NULL,
    sha256                  TEXT NOT NULL,
    size_bytes              INTEGER,
    mime_type               TEXT,
    duration_ms             INTEGER,
    width_px                INTEGER,
    height_px               INTEGER,
    codec_info              TEXT,
    exif_gps_detected       INTEGER NOT NULL DEFAULT 0 CHECK (exif_gps_detected IN (0, 1)),
    exif_gps_stripped_proxy INTEGER NOT NULL DEFAULT 1 CHECK (exif_gps_stripped_proxy IN (0, 1)),
    ingest_status           TEXT NOT NULL DEFAULT 'PUBLISHED_CANONICAL' CHECK (ingest_status IN (
                                'FIELD_CAPTURED', 'QUARANTINED', 'REJECTED_NO_CONSENT',
                                'AIP_SEALED', 'TRANSCODING', 'TRANSCRIBING',
                                'EXTRACTING_ENTITIES', 'AWAITING_REVIEW', 'REDACTING',
                                'SEALED_RESTRICTED', 'PUBLISHED_CANONICAL', 'REVOKED_PURGED'
                            )),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    technical_metadata_json TEXT,
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- Mirroring Bridge: verbatim anchored passages from PDFs, DOCX, Pages, or AV timecodes
CREATE TABLE IF NOT EXISTS evidence_passages (
    id                      TEXT PRIMARY KEY,
    source_id               TEXT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    media_asset_id          TEXT REFERENCES media_assets(id),
    speaker_person_id       TEXT REFERENCES people(id),
    locator_type            TEXT NOT NULL CHECK (locator_type IN (
                                'page_range', 'paragraph_index', 'av_timecode', 'image_region', 'voucher_label'
                            )),
    page_start              INTEGER,
    page_end                INTEGER,
    start_ms                INTEGER,
    end_ms                  INTEGER,
    language_iso639_3       TEXT NOT NULL DEFAULT 'eng',
    verbatim_quote          TEXT NOT NULL,
    translation_en          TEXT,
    do_not_translate        INTEGER NOT NULL DEFAULT 0 CHECK (do_not_translate IN (0, 1)),
    context_note            TEXT,
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- =============================================================================
-- LAYER 1: BOTANICAL TAXONOMY, MULTILINGUAL PLANT IDENTITY & ECOLOGY
-- =============================================================================

CREATE TABLE IF NOT EXISTS botanical_taxa (
    id                      TEXT PRIMARY KEY,
    scientific_name         TEXT NOT NULL UNIQUE, -- Accepted binomial or genus sp. (Unicode NFC)
    author_citation         TEXT,
    family                  TEXT,
    taxon_rank              TEXT NOT NULL DEFAULT 'species' CHECK (taxon_rank IN ('species', 'subspecies', 'variety', 'genus', 'family', 'species_complex')),
    powo_wfo_id             TEXT,
    gbif_taxon_key          INTEGER,
    native_range            TEXT,
    conservation_status     TEXT DEFAULT 'not_evaluated' CHECK (conservation_status IN (
                                'least_concern', 'near_threatened', 'vulnerable',
                                'endangered', 'critically_endangered', 'cites_listed',
                                'regionally_overharvested', 'not_evaluated'
                            )),
    safety_class            TEXT NOT NULL DEFAULT 'standard' CHECK (safety_class IN (
                                'standard', 'caution_topical_or_dosage',
                                'contraindicated_pregnancy_or_medical',
                                'acutely_toxic_or_lethal'
                            )),
    toxicity_and_safety_note TEXT,
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS botanical_synonyms (
    id                      TEXT PRIMARY KEY,
    taxon_id                TEXT NOT NULL REFERENCES botanical_taxa(id) ON DELETE CASCADE,
    synonym_name            TEXT NOT NULL,
    synonym_kind            TEXT NOT NULL CHECK (synonym_kind IN ('taxonomic_synonym', 'older_classification', 'source_orthographic_variant')),
    notes                   TEXT,
    UNIQUE(taxon_id, synonym_name)
);

-- Canonical ethnobotanical plant concept (may map to 1 taxon or an ambiguous regional complex)
CREATE TABLE IF NOT EXISTS plants (
    id                      TEXT PRIMARY KEY,
    canonical_display_name  TEXT NOT NULL,
    primary_taxon_id        TEXT REFERENCES botanical_taxa(id),
    taxonomic_ambiguity_flag INTEGER NOT NULL DEFAULT 0 CHECK (taxonomic_ambiguity_flag IN (0, 1)),
    morphological_summary   TEXT,
    general_safety_warning  TEXT,
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- Many-to-many plant <-> botanical_taxa mapping (handles regional complexes & contested IDs)
CREATE TABLE IF NOT EXISTS plant_taxon_mappings (
    id                      TEXT PRIMARY KEY,
    plant_id                TEXT NOT NULL REFERENCES plants(id) ON DELETE CASCADE,
    taxon_id                TEXT NOT NULL REFERENCES botanical_taxa(id) ON DELETE CASCADE,
    tradition_id            TEXT REFERENCES traditions(id),
    region_context          TEXT,
    determination_confidence TEXT NOT NULL DEFAULT 'high' CHECK (determination_confidence IN (
                                'voucher_confirmed', 'high', 'moderate', 'ambiguous_complex', 'disputed'
                            )),
    determination_method    TEXT NOT NULL DEFAULT 'literature_botanical' CHECK (determination_method IN (
                                'voucher_specimen', 'photo_expert', 'literature_botanical',
                                'informant_report_only', 'inferred_synonym'
                            )),
    voucher_specimen_code   TEXT,
    source_id               TEXT REFERENCES sources(id),
    notes                   TEXT,
    UNIQUE(plant_id, taxon_id, region_context)
);

-- Multilingual vernacular, ritual/esoteric, and regional names (Layer 1)
CREATE TABLE IF NOT EXISTS plant_names (
    id                      TEXT PRIMARY KEY,
    plant_id                TEXT NOT NULL REFERENCES plants(id) ON DELETE CASCADE,
    name_text               TEXT NOT NULL, -- Preserves exact Unicode NFC diacritics/tone marks
    language_iso639_3       TEXT NOT NULL, -- e.g. yor, hat, fon, guw, spa, por, eng, fra, kon
    tradition_id            TEXT REFERENCES traditions(id),
    region                  TEXT,
    name_register           TEXT NOT NULL DEFAULT 'common' CHECK (name_register IN (
                                'common', 'ritual_esoteric', 'liturgical_orisha',
                                'trade_botanica', 'historical_archival'
                            )),
    ipa_pronunciation       TEXT,
    literal_translation_en  TEXT,
    do_not_translate        INTEGER NOT NULL DEFAULT 0 CHECK (do_not_translate IN (0, 1)),
    source_id               TEXT REFERENCES sources(id),
    UNIQUE(plant_id, name_text, language_iso639_3, region)
);

-- Ecology, cultivation, seasonality, and habitat observations (Layer 3)
CREATE TABLE IF NOT EXISTS plant_ecology_observations (
    id                      TEXT PRIMARY KEY,
    plant_id                TEXT NOT NULL REFERENCES plants(id) ON DELETE CASCADE,
    place_id                TEXT REFERENCES places(id),
    habitat_description     TEXT,
    cultivation_status      TEXT CHECK (cultivation_status IN ('wild_harvested', 'home_cultivated', 'market_purchased', 'botanica_dried', 'sacred_grove_tended', 'mixed')),
    seasonality             TEXT,
    availability_trend      TEXT CHECK (availability_trend IN ('abundant', 'seasonal', 'scarce', 'declining_endangered', 'diasporic_unavailable', 'unknown')),
    ecological_change_notes TEXT,
    source_id               TEXT REFERENCES sources(id),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id)
);

-- Diasporic & ecological substitutions (Layer 4)
CREATE TABLE IF NOT EXISTS plant_substitutions (
    id                      TEXT PRIMARY KEY,
    original_plant_id       TEXT NOT NULL REFERENCES plants(id) ON DELETE CASCADE,
    substitute_plant_id     TEXT NOT NULL REFERENCES plants(id) ON DELETE CASCADE,
    tradition_id            TEXT REFERENCES traditions(id),
    context_scope           TEXT NOT NULL, -- e.g. "Essential 5 Omiero plants", "Andean PTSD limpia in US diaspora"
    conditions_and_limits   TEXT NOT NULL,
    authority_person_id     TEXT REFERENCES people(id),
    source_id               TEXT REFERENCES sources(id),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id)
);

-- =============================================================================
-- LAYER 4: PRACTICE & MEANING — MATERIA MEDICA, MATERIA ASE, BEINGS, SPELLS, RITUALS
-- =============================================================================

-- Tradition-scoped plant profile (prevents collapsing Lukumí, Umbanda, Yorùbá, Vodou, Brujería)
CREATE TABLE IF NOT EXISTS plant_tradition_profiles (
    id                      TEXT PRIMARY KEY,
    plant_id                TEXT NOT NULL REFERENCES plants(id) ON DELETE CASCADE,
    tradition_id            TEXT NOT NULL REFERENCES traditions(id),
    region_context          TEXT,
    materia_medica_summary  TEXT, -- Authorized medicinal uses
    materia_ase_summary     TEXT, -- Spiritual / ritual powers & functions
    energetic_quality       TEXT, -- e.g. cool_ero, hot_gun, bitter_cleansing, sweet_attracting, fiery, grounding
    morphological_signature TEXT, -- e.g. eye-shaped leaf, heart-shaped leaf, mucilaginous
    plant_parts_used        TEXT, -- e.g. leaf (ewé), bark (epo), root (egbò), flower, seed, resin, whole plant
    harvest_and_consent_protocol TEXT, -- prayers, offerings, time of day, sex of plant (male/female rue)
    omiero_status           TEXT DEFAULT 'not_applicable' CHECK (omiero_status IN (
                                'essential_base', 'permitted', 'conditional', 'prohibited', 'not_applicable'
                            )),
    taboos_eewo             TEXT, -- Taboos, exclusions, "infuriates deity" warnings
    odu_ifa_correlates      TEXT, -- Correlating Odù Ifá (e.g. "Odi Meji", "Ogbe")
    source_id               TEXT REFERENCES sources(id),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    UNIQUE(plant_id, tradition_id, region_context)
);

-- Non-plant materia (minerals, waters, salts, oils, soaps, candles, vessels, animal/commercial items)
CREATE TABLE IF NOT EXISTS materia (
    id                      TEXT PRIMARY KEY,
    name                    TEXT NOT NULL,
    alternate_names_json    TEXT NOT NULL DEFAULT '[]',
    category                TEXT NOT NULL CHECK (category IN (
                                'mineral_clay_chalk', 'water_liquid', 'salt', 'oil_fat',
                                'alcohol_cologne', 'soap', 'wax_candle', 'resin_incense',
                                'vessel_tool', 'zoological_feather_bone', 'food_offering', 'other'
                            )),
    description             TEXT NOT NULL,
    ritual_functions        TEXT,
    substitutions_note      TEXT,
    safety_note             TEXT,
    source_id               TEXT REFERENCES sources(id),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id)
);

-- Beings: Orisha, Lwa, Vodun, Nkisi, Ancestors (Egún), Spirits, Cultural/Folk Entities
CREATE TABLE IF NOT EXISTS beings (
    id                      TEXT PRIMARY KEY,
    canonical_name          TEXT NOT NULL,
    tradition_id            TEXT NOT NULL REFERENCES traditions(id),
    being_category          TEXT NOT NULL CHECK (being_category IN (
                                'supreme_creator', 'orisha', 'vodun', 'lwa', 'nkisi_mpungo',
                                'ancestor_egun', 'indwelling_destiny_ori', 'folk_saint_spirit',
                                'elemental_land_spirit', 'adverse_force_ajogun',
                                'mothers_iyaami', 'plant_or_archetypal_spirit', 'angelic_celestial'
                            )),
    domains_and_attributes  TEXT NOT NULL,
    colors_and_numbers      TEXT,
    sacred_days             TEXT,
    offerings_summary       TEXT,
    taboos_summary          TEXT,
    iconography_notes       TEXT,
    historical_notes        TEXT,
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- Paths / Caminos / Qualities / Regional Names of a Being within its tradition
CREATE TABLE IF NOT EXISTS being_names_and_paths (
    id                      TEXT PRIMARY KEY,
    being_id                TEXT NOT NULL REFERENCES beings(id) ON DELETE CASCADE,
    name_or_path            TEXT NOT NULL,
    entry_kind              TEXT NOT NULL CHECK (entry_kind IN ('primary_name', 'orthographic_variant', 'path_camino_quality', 'praise_epithet', 'pombagira_counterpart')),
    language_iso639_3       TEXT,
    description             TEXT,
    source_id               TEXT REFERENCES sources(id),
    UNIQUE(being_id, name_or_path)
);

-- Explicit non-collapsing cross-tradition links between beings
CREATE TABLE IF NOT EXISTS being_tradition_crosslinks (
    id                      TEXT PRIMARY KEY,
    being_id_a              TEXT NOT NULL REFERENCES beings(id) ON DELETE CASCADE,
    being_id_b              TEXT NOT NULL REFERENCES beings(id) ON DELETE CASCADE,
    relationship_type       TEXT NOT NULL CHECK (relationship_type IN (
                                'transatlantic_correlate', 'syncretic_association',
                                'contested_colonial_imposition', 'mythic_kinship', 'ritual_accompaniment'
                            )),
    explanation             TEXT NOT NULL,
    source_id               TEXT REFERENCES sources(id),
    UNIQUE(being_id_a, being_id_b, relationship_type)
);

-- Being <-> Plant ownership, sacredness, and taboo relationships
CREATE TABLE IF NOT EXISTS being_plant_associations (
    id                      TEXT PRIMARY KEY,
    being_id                TEXT NOT NULL REFERENCES beings(id) ON DELETE CASCADE,
    plant_id                TEXT NOT NULL REFERENCES plants(id) ON DELETE CASCADE,
    tradition_id            TEXT NOT NULL REFERENCES traditions(id),
    association_type        TEXT NOT NULL CHECK (association_type IN (
                                'owned_by', 'sacred_to', 'omiero_essential',
                                'preferred_offering_bath', 'taboo_forbidden',
                                'infuriates_deity', 'ward_or_banish_against'
                            )),
    notes                   TEXT,
    source_id               TEXT REFERENCES sources(id),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    UNIQUE(being_id, plant_id, tradition_id, association_type)
);

-- Cultural nosology (susto, mal ojo, bilis, mal aire, ajogún) + biomedical & spiritual conditions
CREATE TABLE IF NOT EXISTS ailments_and_conditions (
    id                      TEXT PRIMARY KEY,
    name                    TEXT NOT NULL,
    alternate_names_json    TEXT NOT NULL DEFAULT '[]',
    nosology_domain         TEXT NOT NULL CHECK (nosology_domain IN (
                                'cultural_folk_ailment', 'spiritual_condition',
                                'biomedical_somatic', 'emotional_trauma_mental', 'social_justice_protection'
                            )),
    tradition_id            TEXT REFERENCES traditions(id),
    symptoms_and_etiology   TEXT NOT NULL,
    traditional_interventions TEXT,
    source_id               TEXT REFERENCES sources(id),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id)
);

-- Spells, Formulations, Remedies, Baths, Oils, Perfumes, Lamps, Akose
CREATE TABLE IF NOT EXISTS spells_and_remedies (
    id                      TEXT PRIMARY KEY,
    title                   TEXT NOT NULL,
    alternate_titles_json   TEXT NOT NULL DEFAULT '[]',
    category                TEXT NOT NULL CHECK (category IN (
                                'spiritual_cologne_agua', 'cleansing_bath_despojo',
                                'sweetening_attraction_bath', 'floor_business_wash',
                                'condition_oil', 'spiritual_perfume', 'botanical_essence',
                                'candle_working', 'oil_lamp', 'smoke_limpia',
                                'ifa_akose_medicina', 'yoruba_oogun_remedy',
                                'protective_ward_idaabobo', 'amulet_resguardo',
                                'herbal_remedy_tea', 'powder_polvo', 'other_working'
                            )),
    tradition_id            TEXT NOT NULL REFERENCES traditions(id),
    region_context          TEXT,
    purpose_summary         TEXT NOT NULL,
    preparation_overview    TEXT NOT NULL,
    maceration_or_timing    TEXT, -- e.g. "10–14 days dark cabinet", "Full moon", "3 consecutive nights"
    disposal_protocol       TEXT, -- e.g. "Crossroads", "Running river", "Base of tree", "Trash away from home"
    safety_and_taboo_notes  TEXT,
    odu_ifa_correlate       TEXT,
    lineage_author_person_id TEXT REFERENCES people(id),
    source_id               TEXT NOT NULL REFERENCES sources(id),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS spell_ingredients (
    id                      TEXT PRIMARY KEY,
    spell_id                TEXT NOT NULL REFERENCES spells_and_remedies(id) ON DELETE CASCADE,
    ingredient_order        INTEGER NOT NULL,
    plant_id                TEXT REFERENCES plants(id),
    materia_id              TEXT REFERENCES materia(id),
    free_text_name          TEXT NOT NULL, -- Exact wording from source (Mirroring Bridge)
    plant_part              TEXT, -- leaf, root, flower, bark, resin, essential_oil, co2_extract, absolute, whole
    preparation_form        TEXT, -- fresh, dried, powdered, essential_oil, tincture, mother_essence, decoction
    quantity_text           TEXT,
    ingredient_role         TEXT, -- base_note, heart_note, top_note, carrier, primary_active, catalyst, optional_substitute
    is_optional             INTEGER NOT NULL DEFAULT 0 CHECK (is_optional IN (0, 1)),
    notes                   TEXT,
    CHECK (plant_id IS NOT NULL OR materia_id IS NOT NULL OR free_text_name IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS spell_steps (
    id                      TEXT PRIMARY KEY,
    spell_id                TEXT NOT NULL REFERENCES spells_and_remedies(id) ON DELETE CASCADE,
    step_number             INTEGER NOT NULL,
    phase_label             TEXT, -- e.g. Preparation, Consecration, Application, Disposal
    instruction             TEXT NOT NULL,
    UNIQUE(spell_id, step_number)
);

CREATE TABLE IF NOT EXISTS spell_ailments (
    spell_id                TEXT NOT NULL REFERENCES spells_and_remedies(id) ON DELETE CASCADE,
    ailment_id              TEXT NOT NULL REFERENCES ailments_and_conditions(id) ON DELETE CASCADE,
    relationship_note       TEXT,
    PRIMARY KEY (spell_id, ailment_id)
);

CREATE TABLE IF NOT EXISTS spell_beings (
    spell_id                TEXT NOT NULL REFERENCES spells_and_remedies(id) ON DELETE CASCADE,
    being_id                TEXT NOT NULL REFERENCES beings(id) ON DELETE CASCADE,
    invocation_role         TEXT, -- e.g. petitioned, opening_crossroads, witness, ancestor_blessing
    PRIMARY KEY (spell_id, being_id)
);

-- Rituals, Ceremonies, Divination & Liturgical Practices
CREATE TABLE IF NOT EXISTS rituals (
    id                      TEXT PRIMARY KEY,
    title                   TEXT NOT NULL,
    ritual_category         TEXT NOT NULL CHECK (ritual_category IN (
                                'libation_opening', 'altar_boveda_service', 'energetic_breathing_prep',
                                'spiritual_cleansing_limpia', 'bath_ceremony', 'space_clearing_protection',
                                'candle_fixing_divination', 'petition_writing', 'omiero_herb_consecration',
                                'harvest_gathering_protocol', 'public_festivity_xire', 'divination_rite',
                                'offering_ebo_adimu', 'initiation_lifecycle', 'funeral_ancestor_rite'
                            )),
    tradition_id            TEXT NOT NULL REFERENCES traditions(id),
    region_context          TEXT,
    purpose_summary         TEXT NOT NULL,
    procedure_summary       TEXT NOT NULL,
    timing_correspondences  TEXT, -- Day of week, hour, lunar phase, seasonal / New Year timing
    spatial_and_disposal    TEXT, -- Directions, head-to-toe vs toe-to-head, ocean waves, crossroads
    participants_required   TEXT, -- Solo, practitioner + client, community/house, initiated priest only
    safety_and_taboos       TEXT,
    source_id               TEXT NOT NULL REFERENCES sources(id),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS spell_prayers_and_incantations (
    id                      TEXT PRIMARY KEY,
    spell_id                TEXT REFERENCES spells_and_remedies(id) ON DELETE CASCADE,
    ritual_id               TEXT REFERENCES rituals(id) ON DELETE CASCADE,
    plant_id                TEXT REFERENCES plants(id),
    being_id                TEXT REFERENCES beings(id),
    title                   TEXT NOT NULL,
    genre                   TEXT NOT NULL CHECK (genre IN (
                                'prayer', 'ofo_incantation', 'oriki_praise', 'song_cantiga',
                                'plant_activation_petition', 'libation_invocation', 'petition_script'
                            )),
    original_language       TEXT NOT NULL DEFAULT 'eng',
    original_text           TEXT NOT NULL,
    translation_en          TEXT,
    do_not_translate        INTEGER NOT NULL DEFAULT 0 CHECK (do_not_translate IN (0, 1)),
    phonetic_wordplay_notes TEXT, -- Especially for Yorùbá ofọ̀ syllable-punning (Verger Ewé)
    source_id               TEXT REFERENCES sources(id),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id)
);

CREATE TABLE IF NOT EXISTS ritual_phases (
    id                      TEXT PRIMARY KEY,
    ritual_id               TEXT NOT NULL REFERENCES rituals(id) ON DELETE CASCADE,
    phase_order             INTEGER NOT NULL,
    phase_name              TEXT NOT NULL,
    description             TEXT NOT NULL,
    UNIQUE(ritual_id, phase_order)
);

CREATE TABLE IF NOT EXISTS ritual_correspondences (
    id                      TEXT PRIMARY KEY,
    ritual_id               TEXT NOT NULL REFERENCES rituals(id) ON DELETE CASCADE,
    correspondence_type     TEXT NOT NULL CHECK (correspondence_type IN (
                                'candle_color', 'candle_burn_omen', 'day_of_week',
                                'lunar_phase', 'time_of_day', 'direction', 'number',
                                'water_source', 'altar_flower', 'offering', 'odu_ifa'
                            )),
    key_label               TEXT NOT NULL,
    meaning_and_rule        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ritual_beings (
    ritual_id               TEXT NOT NULL REFERENCES rituals(id) ON DELETE CASCADE,
    being_id                TEXT NOT NULL REFERENCES beings(id) ON DELETE CASCADE,
    role_in_ritual          TEXT,
    PRIMARY KEY (ritual_id, being_id)
);

CREATE TABLE IF NOT EXISTS ritual_plants (
    ritual_id               TEXT NOT NULL REFERENCES rituals(id) ON DELETE CASCADE,
    plant_id                TEXT NOT NULL REFERENCES plants(id) ON DELETE CASCADE,
    role_in_ritual          TEXT,
    PRIMARY KEY (ritual_id, plant_id)
);

CREATE TABLE IF NOT EXISTS ritual_spells (
    ritual_id               TEXT NOT NULL REFERENCES rituals(id) ON DELETE CASCADE,
    spell_id                TEXT NOT NULL REFERENCES spells_and_remedies(id) ON DELETE CASCADE,
    relationship_note       TEXT,
    PRIMARY KEY (ritual_id, spell_id)
);

-- Polymorphic Mirroring Bridge join linking any entity to its verbatim evidence_passages
CREATE TABLE IF NOT EXISTS entity_evidence_links (
    id                      TEXT PRIMARY KEY,
    entity_type             TEXT NOT NULL CHECK (entity_type IN (
                                'plant', 'plant_tradition_profile', 'spell', 'ritual',
                                'being', 'ailment', 'materia', 'prayer', 'substitution', 'dispute'
                            )),
    entity_id               TEXT NOT NULL,
    evidence_passage_id     TEXT NOT NULL REFERENCES evidence_passages(id) ON DELETE CASCADE,
    claim_aspect            TEXT, -- e.g. taxonomy, materia_medica, materia_ase, taboo, recipe, prayer, safety
    UNIQUE(entity_type, entity_id, evidence_passage_id, claim_aspect)
);

-- =============================================================================
-- LAYER 7: APPEND-ONLY REVIEW, REVISION & DISPUTED INTERPRETATION LEDGER
-- =============================================================================

CREATE TABLE IF NOT EXISTS record_revisions (
    id                      TEXT PRIMARY KEY,
    entity_type             TEXT NOT NULL,
    entity_id               TEXT NOT NULL,
    version_number          INTEGER NOT NULL,
    change_type             TEXT NOT NULL CHECK (change_type IN (
                                'initial_ingest', 'correction_appended', 'botanical_redetermination',
                                'translation_update', 'elder_verification', 'access_tier_change', 'revocation'
                            )),
    snapshot_json           TEXT NOT NULL, -- Immutable JSON snapshot preserving earlier descriptions
    changed_by_person_id    TEXT REFERENCES people(id),
    rationale               TEXT NOT NULL,
    review_status           TEXT NOT NULL DEFAULT 'verified' CHECK (review_status IN ('draft', 'awaiting_elder_review', 'verified', 'superseded_retained')),
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE(entity_type, entity_id, version_number)
);

-- Preserves disagreements, contested identifications, and lineage variations side-by-side
CREATE TABLE IF NOT EXISTS interpretations_and_disputes (
    id                      TEXT PRIMARY KEY,
    entity_type             TEXT NOT NULL,
    entity_id               TEXT NOT NULL,
    topic                   TEXT NOT NULL,
    position_summary        TEXT NOT NULL,
    tradition_id            TEXT REFERENCES traditions(id),
    authority_person_id     TEXT REFERENCES people(id),
    source_id               TEXT REFERENCES sources(id),
    dispute_status          TEXT NOT NULL DEFAULT 'coexisting_lineage_views' CHECK (dispute_status IN (
                                'coexisting_lineage_views', 'taxonomic_ambiguity_open',
                                'historical_critique', 'pending_elder_consultation', 'resolved_both_retained'
                            )),
    access_policy_id        TEXT NOT NULL REFERENCES access_policies(id),
    created_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS ingestion_jobs (
    id                      TEXT PRIMARY KEY,
    job_type                TEXT NOT NULL CHECK (job_type IN ('pdf_corpus_ingest', 'docx_pages_ingest', 'field_av_session', 'herbarium_batch')),
    source_ref              TEXT NOT NULL,
    state                   TEXT NOT NULL CHECK (state IN ('queued', 'running', 'completed', 'failed_dlq')),
    records_created         INTEGER NOT NULL DEFAULT 0,
    records_updated         INTEGER NOT NULL DEFAULT 0,
    error_message           TEXT,
    started_at              TEXT NOT NULL,
    finished_at             TEXT
);

-- =============================================================================
-- PERFORMANCE INDEXES
-- =============================================================================

CREATE INDEX IF NOT EXISTS idx_plant_names_text ON plant_names(name_text);
CREATE INDEX IF NOT EXISTS idx_plant_names_plant ON plant_names(plant_id);
CREATE INDEX IF NOT EXISTS idx_plant_taxon_plant ON plant_taxon_mappings(plant_id);
CREATE INDEX IF NOT EXISTS idx_plant_taxon_taxon ON plant_taxon_mappings(taxon_id);
CREATE INDEX IF NOT EXISTS idx_plant_profiles_plant ON plant_tradition_profiles(plant_id);
CREATE INDEX IF NOT EXISTS idx_plant_profiles_tradition ON plant_tradition_profiles(tradition_id);
CREATE INDEX IF NOT EXISTS idx_being_plant_being ON being_plant_associations(being_id);
CREATE INDEX IF NOT EXISTS idx_being_plant_plant ON being_plant_associations(plant_id);
CREATE INDEX IF NOT EXISTS idx_spell_ingredients_spell ON spell_ingredients(spell_id);
CREATE INDEX IF NOT EXISTS idx_spell_ingredients_plant ON spell_ingredients(plant_id);
CREATE INDEX IF NOT EXISTS idx_evidence_source ON evidence_passages(source_id);
CREATE INDEX IF NOT EXISTS idx_entity_evidence_lookup ON entity_evidence_links(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_access_tier ON access_policies(access_tier, revocation_status);

-- =============================================================================
-- PERMISSION-ENFORCED PUBLIC & AI-TRAINING VIEWS (SQLite RLS Equivalent)
-- =============================================================================

CREATE VIEW IF NOT EXISTS v_public_plants AS
SELECT
    p.id,
    p.canonical_display_name,
    bt.scientific_name,
    bt.family,
    bt.conservation_status,
    bt.safety_class,
    bt.toxicity_and_safety_note,
    p.taxonomic_ambiguity_flag,
    p.morphological_summary,
    p.general_safety_warning,
    ap.access_tier,
    ap.tk_bc_labels_json
FROM plants p
LEFT JOIN botanical_taxa bt ON bt.id = p.primary_taxon_id
JOIN access_policies ap ON ap.id = p.access_policy_id
WHERE ap.access_tier = 'public'
  AND ap.revocation_status = 'active';

CREATE VIEW IF NOT EXISTS v_public_spells AS
SELECT
    s.id,
    s.title,
    s.category,
    t.name AS tradition_name,
    s.region_context,
    s.purpose_summary,
    s.preparation_overview,
    s.maceration_or_timing,
    s.disposal_protocol,
    s.safety_and_taboo_notes,
    s.odu_ifa_correlate,
    src.title AS source_title,
    ap.access_tier,
    cr.allow_ai_training
FROM spells_and_remedies s
JOIN traditions t ON t.id = s.tradition_id
JOIN sources src ON src.id = s.source_id
JOIN access_policies ap ON ap.id = s.access_policy_id
LEFT JOIN consent_records cr ON cr.id = ap.consent_record_id
WHERE ap.access_tier = 'public'
  AND ap.revocation_status = 'active';

CREATE VIEW IF NOT EXISTS v_public_rituals AS
SELECT
    r.id,
    r.title,
    r.ritual_category,
    t.name AS tradition_name,
    r.region_context,
    r.purpose_summary,
    r.procedure_summary,
    r.timing_correspondences,
    r.spatial_and_disposal,
    r.safety_and_taboos,
    src.title AS source_title,
    ap.access_tier
FROM rituals r
JOIN traditions t ON t.id = r.tradition_id
JOIN sources src ON src.id = r.source_id
JOIN access_policies ap ON ap.id = r.access_policy_id
WHERE ap.access_tier = 'public'
  AND ap.revocation_status = 'active';

CREATE VIEW IF NOT EXISTS v_public_beings AS
SELECT
    b.id,
    b.canonical_name,
    t.name AS tradition_name,
    b.being_category,
    b.domains_and_attributes,
    b.colors_and_numbers,
    b.sacred_days,
    b.offerings_summary,
    b.taboos_summary,
    ap.access_tier
FROM beings b
JOIN traditions t ON t.id = b.tradition_id
JOIN access_policies ap ON ap.id = b.access_policy_id
WHERE ap.access_tier = 'public'
  AND ap.revocation_status = 'active';

CREATE VIEW IF NOT EXISTS v_public_evidence_passages AS
SELECT
    ep.id,
    ep.source_id,
    src.title AS source_title,
    ep.locator_type,
    ep.page_start,
    ep.page_end,
    ep.start_ms,
    ep.end_ms,
    ep.language_iso639_3,
    ep.verbatim_quote,
    ep.translation_en,
    ep.do_not_translate,
    cr.allow_quotation,
    cr.allow_ai_training
FROM evidence_passages ep
JOIN sources src ON src.id = ep.source_id
JOIN access_policies ap ON ap.id = ep.access_policy_id
LEFT JOIN consent_records cr ON cr.id = ap.consent_record_id
WHERE ap.access_tier = 'public'
  AND ap.revocation_status = 'active'
  AND COALESCE(cr.allow_quotation, 1) = 1;

-- Strict AI-training opt-in export view: ONLY returns passages explicitly marked allow_ai_training = 1
CREATE VIEW IF NOT EXISTS v_ai_training_eligible_passages AS
SELECT
    ep.id,
    ep.source_id,
    ep.language_iso639_3,
    ep.verbatim_quote,
    ep.translation_en,
    ap.access_tier,
    cr.allow_ai_training
FROM evidence_passages ep
JOIN access_policies ap ON ap.id = ep.access_policy_id
JOIN consent_records cr ON cr.id = ap.consent_record_id
WHERE ap.access_tier = 'public'
  AND ap.revocation_status = 'active'
  AND cr.status = 'active'
  AND cr.allow_ai_training = 1;

-- Comparative Transatlantic Plant View (Materia Medica + Materia Ase side-by-side without collapsing)
CREATE VIEW IF NOT EXISTS v_comparative_plant_traditions AS
SELECT
    p.id AS plant_id,
    p.canonical_display_name,
    bt.scientific_name,
    bt.safety_class,
    t.name AS tradition_name,
    ptp.region_context,
    ptp.materia_medica_summary,
    ptp.materia_ase_summary,
    ptp.energetic_quality,
    ptp.omiero_status,
    ptp.taboos_eewo,
    ptp.odu_ifa_correlates,
    src.title AS source_title
FROM plant_tradition_profiles ptp
JOIN plants p ON p.id = ptp.plant_id
LEFT JOIN botanical_taxa bt ON bt.id = p.primary_taxon_id
JOIN traditions t ON t.id = ptp.tradition_id
LEFT JOIN sources src ON src.id = ptp.source_id
JOIN access_policies ap ON ap.id = ptp.access_policy_id
WHERE ap.access_tier = 'public'
  AND ap.revocation_status = 'active';

-- =============================================================================
-- PERMISSION-SCOPED FTS5 FULL-TEXT SEARCH INDEX (PUBLIC PARTITION ONLY)
-- Never populated with private or restricted records!
-- =============================================================================

CREATE VIRTUAL TABLE IF NOT EXISTS fts_public_archive USING fts5(
    entity_type UNINDEXED,
    entity_id UNINDEXED,
    tradition_name,
    title,
    alt_names,
    body_text,
    citation_text,
    tokenize = 'unicode61 remove_diacritics 2'
);
