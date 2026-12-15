# Leaves Have Memory — Canonical Database Schema Architecture

> **Project:** *Leaves Have Memory: Ethnobotany in Transatlantic Orisha & Vodun Traditions*  
> **Document:** `01_database_schema_design.md`  
> **Executable DDL (Prototype):** [schema/leaves_have_memory.sql](../schema/leaves_have_memory.sql)  
> **Companion Specs:** [02_governance_ethics_and_access_control.md](02_governance_ethics_and_access_control.md) · [03_field_av_ingestion_pipeline.md](03_field_av_ingestion_pipeline.md)  
> **Corpus Grounding:** Synthesized from archival architecture specifications and a multidisciplinary reference corpus of published ethnobotanical monographs, scholarly theses, and field media prototypes.

---

## 1. Architectural Vision & Design Drivers

*Leaves Have Memory* bridges **botanical science**, **living practitioner knowledge**, **oral history**, **multilingual ritual lexicons**, **audio-visual fieldwork**, and **museum/herbarium archives** across West Africa (Benin, Nigeria, Togo), the Caribbean (Haiti, Cuba, Puerto Rico), South America (Brazil), and North American diasporic communities.

Analysis of published ethnobotanical and religious studies sources uncovered **seven concrete domain realities** that standard flat databases or naive "folk medicine spreadsheets" break on—and that directly dictate our relational design:

| # | Empirical Domain Reality Found in Corpus | Source Evidence | Schema Pattern That Solves It |
| :--- | :--- | :--- | :--- |
| **1** | **Same plant, divergent ritual ownership & taboos across traditions** | *Petiveria alliacea* is Verger's prosperity leaf (*Ewé Ojúúsájú*, #332) and Umbanda's Exu defender (*Guiné*), YET prohibited in Lukumí *omiero* and taboo for Obatalá/Yemayá (*Anamú*, Quiros-Moran 2003, p. 20). *Jatropha gossypiifolia* belongs to Exu in Umbanda (*Pinhão Roxo / Ewé Bòtúje Pupa*) but to Oshún / Obatalá / Yemayá in Cuba (*Tua Tua*, pp. 91, 192). | Separate canonical `plants` from tradition-scoped **`plant_tradition_profiles`** and **`being_plant_associations`** (`owned_by`, `omiero_essential`, `taboo_forbidden`, `infuriates_deity`, `ward_or_banish_against`). |
| **2** | **Taxonomic ambiguity, multi-species complexes & historical synonyms** | *Arrebenta-cavalo / Ewé Bòbó* spans `Solanum palinacanthum`, `S. capsicoides`, and `S. aculeatissimum`. *Aroeira / Àjóbi* spans `Schinus terebinthifolia` & `Myracrodruon urundeuva`. *Prodigiosa* spans `Kalanchoe pinnata` (syn. `Bryophyllum pinnatum`), `K. daigremontiana`, and `K. crenata` (*Ewé Òdúndún*). Historical monographs also retain older binomials (`Chenopodium ambrosioides`, `Eupatorium odoratum`, `Rosmarinus officinalis`) and source orthographic variants. | Separate **`botanical_taxa`** + **`botanical_synonyms`** from **`plants`** via many-to-many **`plant_taxon_mappings`** carrying `determination_confidence` (`voucher_confirmed`, `ambiguous_complex`, `disputed`) and `voucher_specimen_code`. |
| **3** | **Non-collapsing transatlantic Beings & lineage disputes** | Yorùbá *Èṣù*, Lukumí *Elegba*, Ketu Candomblé *Exu*, Umbanda *Exu/Pombagira*, Angola *Mavambo*, and Vodou *Papa Legba* are historically related yet liturgically distinct (Veiga 2020). Ilé-Ifẹ̀ Egbéwolé *Òsányìn* lineage holds *Àrònì* as an epithet and forbids tobacco (offering gin), whereas Brazilian Candomblé offers tobacco/honey derived from Guarani *Jaxy Jaterê* (Cândido 2024). | Scope every `beings` row to a `tradition_id`, capture paths/qualities in **`being_names_and_paths`**, connect traditions explicitly via **`being_tradition_crosslinks`** (`transatlantic_correlate`, `syncretic_association`, `contested_colonial_imposition`), and preserve debates in **`interpretations_and_disputes`**. |
| **4** | **Spoken word (*Ofọ̀* / *Verbo Atuante*) & untranslatable ritual lexicons** | In Verger's *Ewé* (1995) and Popoola's *101 Medicinas de Ifá* (2015), leaves are inert without spoken *ofọ̀* whose activating verb puns phonetically on the plant's esoteric Yorùbá name (e.g., *aki-san / pápá-san* → *san* "to pay debt"; *Àjẹ́-òfòlé* → "witches cannot perch on me"). | First-class **`spell_prayers_and_incantations`** with `genre`, `original_language`, `original_text`, `do_not_translate`, and `phonetic_wordplay_notes`, plus `name_register` (`ritual_esoteric`, `liturgical_orisha`) on `plant_names`. |
| **5** | **Age ≠ Ritual Seniority & Lineage Attribution** | *Olúwo bàbálósányìn* Àsápèòlá in Ilé-Ifẹ̀ is 46 years old yet initiated at age 5 (**41 years ritual seniority**, Cândido 2024). Archival authority modeling explicitly distinguishes chronological age from ritual seniority and attribution preferences. | Dedicated `age_cohort`, `ritual_seniority_years`, `ritual_seniority_note`, `authority_basis`, and `attribution_mode` columns in **`people`** + **`person_lineage_affiliations`**. |
| **6** | **Mirroring Bridge Provenance (Text + AV Timecodes)** | Every synthesis claim must link back to verbatim source text with exact page numbers or AV `[start_ms, end_ms]` timecodes (*PRESERVE_LINEAGE.MD* + Layer 5 provenance). | Polymorphic **`evidence_passages`** + **`entity_evidence_links`** anchoring plants, spells, rituals, beings, and disputes directly to verbatim quotes, pages, or video timestamps. |
| **7** | **Permissions, `ai_training` Opt-Out, Refusals & Protected Coordinates** | Governance requires 4 access tiers, 8 granular permissions per item/segment, non-documentation refusal logs, protected location obfuscation (stripping smartphone EXIF GPS tag `0x8825` on public derivatives), and append-only revision preservation. | First-class **`consent_records`**, **`access_policies`**, **`non_documentation_log`**, **`place_sensitive_geometries`**, **`return_packages`**, and append-only **`record_revisions`**. |

---

## 2. Mapping the Seven Prospectus Record Layers to Database Tables

Every table in [schema/leaves_have_memory.sql](../schema/leaves_have_memory.sql) maps transparently to the **7 canonical record layers** defined in the Prospectus (pp. 3–4):

```mermaid
flowchart TB
    subgraph L1["Layer 1: Identity & Language"]
        BT["botanical_taxa\n+ botanical_synonyms"]
        PL["plants"]
        PTM["plant_taxon_mappings"]
        PN["plant_names\n(multilingual, IPA, do_not_translate)"]
        PL --- PTM --- BT
        PL --- PN
    end

    subgraph L2["Layer 2: People & Authority"]
        TR["traditions"]
        CH["communities_houses\n(ilé, terreiro, sosyete, museum)"]
        PE["people\n(age vs ritual seniority)"]
        PA["person_lineage_affiliations"]
        TR --- CH --- PA --- PE
    end

    subgraph L3["Layer 3: Place & Ecology"]
        PLC["places\n(geo_precision_policy)"]
        PSG["place_sensitive_geometries\n(vaulted exact GPS)"]
        PEO["plant_ecology_observations"]
        PSUB["plant_substitutions"]
        PLC --- PSG
        PL --- PEO --- PLC
        PL --- PSUB
    end

    subgraph L4["Layer 4: Practice & Meaning (Materia Medica & Materia Àṣẹ)"]
        PTP["plant_tradition_profiles"]
        MAT["materia (non-plant)"]
        BNG["beings + being_names_and_paths\n+ being_tradition_crosslinks"]
        BPA["being_plant_associations"]
        AIL["ailments_and_conditions"]
        SPL["spells_and_remedies\n+ spell_ingredients + spell_steps"]
        RIT["rituals + ritual_phases\n+ ritual_correspondences"]
        PRY["spell_prayers_and_incantations\n(ofọ̀, oríkì, petitions)"]
    end

    subgraph L5["Layer 5: Media & Sources (Mirroring Bridge)"]
        SRC["sources (SHA-256)"]
        MA["media_assets (EXIF/AV)"]
        EP["evidence_passages\n(pages & [start_ms, end_ms])"]
        EEL["entity_evidence_links"]
        SRC --- MA --- EP --- EEL
    end

    subgraph L6["Layer 6: Permissions & Governance"]
        CR["consent_records\n(8 granular permissions + ai_training)"]
        AP["access_policies\n(4 tiers + TK/BC labels)"]
        NDL["non_documentation_log"]
        RP["return_packages"]
        CR --- AP
    end

    subgraph L7["Layer 7: Review & Revision"]
        REV["record_revisions\n(append-only snapshots)"]
        DIS["interpretations_and_disputes\n(coexisting lineage views)"]
        JOB["ingestion_jobs"]
    end

    L6 -.->|"Governs every entity & view"| L1
    L6 -.-> L3
    L6 -.-> L4
    L6 -.-> L5
    L5 -.->|"Mirroring Bridge anchors"| L4
    L7 -.->|"Audits & preserves history"| L4
```

---

## 3. Core Entity-Relationship Diagram (Domain Core)

```mermaid
erDiagram
    traditions ||--o{ communities_houses : "anchors"
    traditions ||--o{ beings : "scopes"
    traditions ||--o{ plant_tradition_profiles : "scopes"
    traditions ||--o{ spells_and_remedies : "scopes"
    traditions ||--o{ rituals : "scopes"

    consent_records ||--o{ access_policies : "authorizes"
    access_policies ||--o{ plants : "governs"
    access_policies ||--o{ spells_and_remedies : "governs"
    access_policies ||--o{ rituals : "governs"
    access_policies ||--o{ evidence_passages : "governs"
    access_policies ||--o{ places : "governs"

    botanical_taxa ||--o{ botanical_synonyms : "has_synonyms"
    botanical_taxa ||--o{ plant_taxon_mappings : "determines"
    plants ||--o{ plant_taxon_mappings : "maps_to"
    plants ||--o{ plant_names : "named_in_languages"
    plants ||--o{ plant_tradition_profiles : "practiced_in"
    plants ||--o{ plant_ecology_observations : "observed_at"
    plants ||--o{ plant_substitutions : "substituted_by"
    places ||--o| place_sensitive_geometries : "vaults_exact_gps"
    places ||--o{ plant_ecology_observations : "hosts"

    beings ||--o{ being_names_and_paths : "manifests_as"
    beings ||--o{ being_tradition_crosslinks : "correlates_without_collapsing"
    beings ||--o{ being_plant_associations : "owns_or_forbids"
    plants ||--o{ being_plant_associations : "associated_with"

    spells_and_remedies ||--o{ spell_ingredients : "contains"
    plants ||--o{ spell_ingredients : "used_in"
    materia ||--o{ spell_ingredients : "used_in"
    spells_and_remedies ||--o{ spell_steps : "executes"
    spells_and_remedies ||--o{ spell_prayers_and_incantations : "activated_by"
    spells_and_remedies ||--o{ spell_ailments : "addresses"
    ailments_and_conditions ||--o{ spell_ailments : "treated_by"
    spells_and_remedies ||--o{ spell_beings : "invokes"
    beings ||--o{ spell_beings : "invoked_in"

    rituals ||--o{ ritual_phases : "structured_into"
    rituals ||--o{ ritual_correspondences : "governed_by"
    rituals ||--o{ ritual_beings : "honors"
    rituals ||--o{ ritual_plants : "employs"
    rituals ||--o{ ritual_spells : "incorporates"
    rituals ||--o{ spell_prayers_and_incantations : "recites"

    sources ||--o{ media_assets : "stored_as"
    sources ||--o{ evidence_passages : "cited_via"
    evidence_passages ||--o{ entity_evidence_links : "grounds"
```

---

## 4. Detailed Entity Reference by Layer

### 4.1 Layer 1 — Botanical Identity & Multilingual Lexicon
- **`botanical_taxa`**: Canonical scientific taxonomy (`scientific_name`, `author_citation`, `family`, `taxon_rank`, `powo_wfo_id`, `gbif_taxon_key`, `native_range`, `conservation_status`, `safety_class`, `toxicity_and_safety_note`).
- **`botanical_synonyms`**: Retains legacy binomials (`Chenopodium ambrosioides`, `Eupatorium odoratum`, `Bryophyllum pinnatum`, `Datura suaveolens`, `Rosmarinus officinalis`) and source orthographic variants so searches match both modern POWO taxonomy and historical monographs.
- **`plants` + `plant_taxon_mappings`**: Allows a single ethnobotanical plant concept (e.g., *Arrebenta-cavalo / Ewé Bòbó*) to link to multiple candidate scientific species with regional `determination_confidence` (`voucher_confirmed`, `high`, `moderate`, `ambiguous_complex`, `disputed`) and `voucher_specimen_code` (linking directly to partner regional herbaria and botanical gardens).
- **`plant_names`**: Preserves **Unicode NFC** strings across `yor`, `hat`, `fon`, `guw`, `spa`, `por`, `eng`, `fra`, `kon`, `grn` with `name_register` (`common`, `ritual_esoteric`, `liturgical_orisha`, `trade_botanica`, `historical_archival`), `ipa_pronunciation`, `literal_translation_en`, and `do_not_translate` flag.

### 4.2 Layer 2 — Traditions, Houses & Authority
- **`traditions`**: Separates `trad_yoruba_orisha_ifa`, `trad_benin_vodun`, `trad_haitian_vodou`, `trad_lukumi_orisha`, `trad_palo_monte`, `trad_abakua`, `trad_candomble_ketu`, `trad_candomble_angola`, `trad_umbanda`, `trad_brujeria_curanderismo`, `trad_hoodoo_rootwork`, `trad_espiritismo`, and `trad_guarani_mbya`.
- **`communities_houses`**: Houses (*ilé*, *terreiro*, *sosyete*), partner museums, herbaria, and botanical gardens with `nation_or_lineage` (e.g., *Ketu/Nagô*, *Angola*, *Egbéwolé*, *Rada/Petwo*).
- **`people` + `person_lineage_affiliations`**: Separates chronological `age_cohort` from `ritual_seniority_years` & `ritual_seniority_note`, tracks `authority_basis` and `attribution_mode` (`named_with_title`, `named_plain`, `pseudonym`, `community_attributed`, `anonymous`).

### 4.3 Layer 3 — Places, Landscapes & Ecological Substitutions
- **`places` + `place_sensitive_geometries`**: Enforces `geo_precision_policy` (`exact`, `municipality_only`, `region_only`, `redacted_sacred`). Public queries never receive coordinates for `region_only` or `redacted_sacred` sites (`public_lat IS NULL AND public_lon IS NULL`).
- **`plant_ecology_observations`**: Captures habitat, cultivation status (`wild_harvested`, `home_cultivated`, `market_purchased`, `sacred_grove_tended`), seasonality, and decline/endangerment observations.
- **`plant_substitutions`**: Models authorized diasporic and ecological substitutions—e.g., Lukumí *Peonía* (`Abrus precatorius`) substituting for any of the 5 essential *omiero* plants (Quiros-Moran p. 163); *Yerba Buena* substituting for Andean *Pumín* (`Minthostachys mollis`) in Lou Florez's Ecuadorian-inspired Anima Sola working (pp. 167–168); cultivated garden sage/rosemary replacing overharvested wild white sage (p. 64).

### 4.4 Layer 4 — Practice & Meaning (*Materia Medica*, *Materia Àṣẹ*, Beings, Spells & Rituals)
- **`plant_tradition_profiles`**: Captures per-tradition `materia_medica_summary`, `materia_ase_summary`, `energetic_quality` (*ewé èrò* cool vs *ewé gún* hot), `morphological_signature`, `plant_parts_used`, `harvest_and_consent_protocol`, `omiero_status` (`essential_base`, `permitted`, `conditional`, `prohibited`), `taboos_eewo`, and `odu_ifa_correlates`.
- **`materia`**: Models non-plant ritual ingredients (*cascarilla/efún*, *Agua Florida*, *añil*, *ọṣẹ dúdú* black soap, salts, alum, living waters, honey/molasses, candles, painted calabash bowls/*jícara*, carrier oils, sulfur/*imí ọjọ́*).
- **`beings` + `being_names_and_paths` + `being_tradition_crosslinks` + `being_plant_associations`**: Models Awolalu's 3-tier Yorùbá taxonomy alongside Afro-Caribbean Lwa/Orisha/Nkisi, folk spirits (*Anima Sola*, *Duende*, *Pombagira*), *Ìyáàmì*, *Ajogún*, *Egún*, and *Orí*.
- **`ailments_and_conditions`**: First-class cultural nosology (*susto/espanto*, *mal ojo*, *bilis*, *mal aire*, *pesar*, *embrujado*, *mal prójimo*, *duende*, *shadow depletion*) alongside somatic/maternal conditions and social-justice/trauma contexts documented in *Modern Art of Brujería*.
- **`spells_and_remedies` + `spell_ingredients` + `spell_steps` + `spell_prayers_and_incantations`**: Unifies artisanal *Agua Floridas*, cleansing/sweetening baths (*despojos*), condition oils, spiritual perfumes, candle/lamp workings, Yorùbá *oògùn*, and Ifá *àkọ́ṣẹ̀* (with Odù Ifá correlates, *verbo atuante* wordplay notes, maceration timing, disposal protocols, and safety warnings).
- **`rituals` + `ritual_phases` + `ritual_correspondences`**: Models structured ceremonies (libation, *bóveda* service, *omiero* consecration, *ossé* shrine cleansing, *Feijoada de Ogum*, *Ẹsẹ̀ntáyé*, *Olóògùn* harvest silence rite, candle reading divination, *ẹbọ* vs *adimu* typologies) with typed correspondences (`candle_color`, `candle_burn_omen`, `day_of_week`, `lunar_phase`, `direction`, `odu_ifa`).

### 4.5 Layers 5, 6 & 7 — Mirroring Bridge, Governance & Append-Only Revision Ledger
- **`sources` + `media_assets` + `evidence_passages` + `entity_evidence_links`**: Cryptographic SHA-256 fixity, EXIF GPS detection flags, and verbatim quotes linked to exact pages or AV `[start_ms, end_ms]` timestamps.
- **`consent_records` + `access_policies` + `non_documentation_log` + `return_packages`**: Full enforcement of 4 access tiers, 8 granular permissions (including `allow_ai_training`), Local Contexts TK/BC labels, refusal boundaries, and reciprocal return bundles.
- **`record_revisions` + `interpretations_and_disputes` + `ingestion_jobs`**: Immutable JSON version history and explicit side-by-side preservation of lineage disagreements and taxonomic uncertainties.

---

## 5. Search, Multilingual Indexing & Production Scaling Path

### 5.1 SQLite Prototype (Zero-Dependency Local Build)
- Runs directly on Python 3.10+ stdlib + SQLite 3.37+ (`WAL` mode, `PRAGMA foreign_keys = ON`).
- Uses **`fts_public_archive`** (`FTS5` with `unicode61 remove_diacritics 2`) so users searching ASCII `"Sango"`, `"Esu"`, or `"Boveda"` seamlessly find `"Ṣàngó"`, `"Èṣù"`, and `"Bóveda"`—while canonical tables preserve **exact Unicode NFC diacritics**.
- Enforces public/AI boundaries via hardened views (`v_public_plants`, `v_public_spells`, `v_public_rituals`, `v_public_beings`, `v_public_evidence_passages`, `v_ai_training_eligible_passages`, `v_comparative_plant_traditions`).

### 5.2 Production Migration Path (PostgreSQL 16 + PostGIS + `pgvector` + Graph)

When scaling from this PDF prototype to multi-country field AV campaigns:
1. **Relational Core + RLS:** Port DDL directly to **PostgreSQL 16** with native Row-Level Security policies on `access_policies`, `JSONB` GIN indexes, and `UUIDv7` primary keys.
2. **Geospatial Protection:** Store vaulted geometries in a separate PostGIS schema (`vault_geo.place_sensitive_geometries`) with column/table-level KMS encryption; expose only generalized administrative centroids (`municipality_only`) or `NULL` (`region_only` / `redacted_sacred`) to public APIs.
3. **Permission-Partitioned Hybrid Search:** Combine PostgreSQL/OpenSearch BM25 + self-hosted multilingual dense embeddings (**BGE-M3** / **multilingual-e5-large**) with **mandatory pre-filtering on `(access_tier, owner_community_id, revocation_status)` BEFORE vector k-NN scoring**. Items with `access_tier IN ('private', 'restricted')` are never embedded into shared indexes.
4. **Optional Knowledge Graph Projection:** Project `plants ↔ botanical_taxa ↔ beings ↔ spells ↔ rituals ↔ places ↔ traditions` into an RDF/CIDOC-CRM + Darwin Core export endpoint for interoperability with partner heritage museums, university botanical gardens, and international herbaria.
