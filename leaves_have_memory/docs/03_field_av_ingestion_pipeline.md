# Leaves Have Memory — Field Audio-Visual Data Ingestion Pipeline Design

> **Project:** *Leaves Have Memory: Ethnobotany in Transatlantic Orisha & Vodun Traditions*  
> **Document:** `03_field_av_ingestion_pipeline.md`  
> **Companion Schema:** [field_session_manifest.schema.json](../schema/field_session_manifest.schema.json)  
> **Governance Dependency:** [02_governance_ethics_and_access_control.md](02_governance_ethics_and_access_control.md)  
> **Target Field Contexts:** Multi-site transatlantic documentary & ethnobotanical fieldwork spanning West Africa (Benin, Nigeria, Togo), the Caribbean (Haiti, Cuba, Puerto Rico), Brazil (Bahia), North American diasporic communities, and partner museums/herbaria.

---

## 1. Operational Realities Observed in Field & Legacy Media Prototyping

Before specifying the pipeline, prototype media testing against representative legacy and field-capture files surfaced four concrete production edge cases our ingestion architecture MUST handle by design:

| Sample Asset Pattern (Anonymized) | Technical Profile Observed | Failure Mode / Archival Risk Exposed | Pipeline Requirement Driven by Finding |
| :--- | :--- | :--- | :--- |
| `legacy_ritual_video_sample.mp4` | `~143 MB`, `1920×1080` H.264 (`avc1`, 30 fps), AAC (`mp4a`, 44.1 kHz, `eng`), `8m 22s`, handler `"ISO Media file produced by Google Inc."`, `ctime = 0` | **Platform Re-Encoding Metadata Loss:** File passed through cloud/platform export, stripping original camera EXIF, capture date, SMPTE timecode, speaker identity, and consent provenance. | Require **Stage 0 Field Sidecar Manifest (`session.json`)** + raw camera offload directly from SD/CFexpress cards to checksummed drives; flag legacy/re-encoded uploads as `provenance_tier = 'legacy_pending_clearance'` requiring steward review. |
| `field_photo_sample.jpg` | `~1.9 MB`, `4032×3024` smartphone HDR JPEG, **EXIF GPS IFD (`0x8825`) PRESENT** | **Accidental Location Leakage:** Mobile field photograph of painted ceremonial calabash/coconut bowls carries raw GPS coordinates embedded in EXIF. | Mandatory **Stage 1 EXIF Vault + Strip**: copy raw bytes into encrypted OAIS AIP, extract GPS into restricted `place_sensitive_geometries` ONLY if permitted, and deterministically strip all GPS/device PII from public derivatives. |
| `practitioner_note_sample.pages` | Proprietary macOS `.pages` (Snappy-compressed IWA binary) + Unicode NFD combining diacritics | **Proprietary Format & Unicode Normalization Drift:** Field contributors submit Apple Pages, WhatsApp audio (`.opus`/`.ogg`/`.m4a`), Word docs, and mixed NFC/NFD Yorùbá diacritics. | Normalize all filenames & text fields to **Unicode NFC** (preserving subdots/tone marks `ẹ ọ ṣ à á è é`); support multi-format unpackers (`.pages`, `.docx`, `.pdf`, `.opus`, `.wav`, `.braw`/`.mov`). |
| Published visual-ethnography critique (Veiga, 2020) | Scholarly critique of 1940s trance photography & misattributed nation (*Angola* vs *Ketu*) | **Visual Framing & Ritual Consent Risk:** Trance/possession footage, police-surveillance history, and cross-lineage misattribution carry severe ethical harm if published without house verification. | Capture **tradition + nation + house/lineage** at intake; gate all ritual/trance clips behind **Stage 6 Elder & Contributor Verification** with segment-level redaction (mute/blur/trim) before public release. |

---

## 2. End-to-End Pipeline Architecture

The ingestion pipeline spans **8 deterministic stages** from offline field capture through elder verification to canonical database commit and community return export.

```mermaid
flowchart TD
    subgraph EDGE["Stage 0: Offline-First Field Capture Kit (West Africa / Caribbean / Brazil / Diaspora)"]
        S0A["Pre-Capture Oral / Written Consent\n(4 Tiers + 8 Granular Permissions + Refusal Log)"]
        S0B["Multi-Device Capture\nCinema Cam (ProRes/MXF) · Field Audio (BWF WAV 24-bit/48kHz)\nSmartphone Photos · Herbarium Voucher Barcode"]
        S0C["Field Companion App (Offline PWA)\nGenerates session.json + Local SHA-256 + GPS Policy"]
        S0A --> S0C
        S0B --> S0C
    end

    subgraph INTAKE["Stage 1: Quarantine Intake, Fixity & OAIS Packaging"]
        S1A["Ingest Dropzone (Encrypted SSD / Resumable tus.io Upload)"]
        S1B["SHA-256 Fixity & Exact Deduplication"]
        S1C["ffprobe / exiftool Tech Metadata Extraction\n+ GPS/PII Extraction & Derivative Sanitization"]
        S1D["Seal Master into BagIt OAIS AIP\n(Encrypted Sovereign Object Vault)"]
        S1A --> S1B --> S1C --> S1D
    end

    subgraph MEDIA["Stage 2: Media Normalization & Multimodal Prep"]
        S2A["FFmpeg Mezzanine & Streaming Proxies\n(HLS/MP4 720p/1080p, 16kHz Mono WAV, Waveform Peaks)"]
        S2B["Shot Boundary & Keyframe Extraction\n(Perceptual Hash Dedup for Plant/Altar Stills)"]
        S2C["Audio Routing & Optional Speech/Percussion Separation\n(Demucs / VAD — Local GPU for Restricted/No-AI)"]
    end

    subgraph ASR["Stage 3: Multilingual ASR, Diarization & Alignment"]
        S3A["Compute Sovereignty Router\n(Check access_tier & allow_ai_training)"]
        S3B["Diarization (pyannote) -> Map Speakers to people.id"]
        S3C["Language-Aware ASR + Forced Alignment\n(Kreyòl · Yorùbá · Fon · Gungbe · PT · ES · FR · EN)"]
        S3D["Timecoded Transcript JSON + WebVTT\n(Unicode NFC Diacritics + Code-Switch Tags)"]
        S3A --> S3B --> S3C --> S3D
    end

    subgraph EXTRACT["Stage 4 & 5: Multimodal Knowledge Extraction & Taxonomic Reconciliation"]
        S4A["Windowed Transcript + Keyframe Extraction\n(Candidate Plants, Spells, Rituals, Beings, Ailments, Taboos)"]
        S4B["Mirroring Bridge Anchor Enforcement\n(Every claim MUST cite media_id + [start_ms, end_ms] + verbatim quote)"]
        S5A["Botanical Taxon & Synonym Resolver\n(POWO / WFO / GBIF + Verger / Quiros-Moran Lexicon)"]
        S5B["Flag Ambiguity, Toxicity & Conservation Risk\n(e.g., Arrebenta cavalo complex, Brugmansia, Santalum album)"]
        S4A --> S4B --> S5A --> S5B
    end

    subgraph REVIEW["Stage 6: Human-in-the-Loop Collaborative Verification"]
        S6A["Track A: Linguist / Translator Review\n(Tone marks, do_not_translate sacred terms, bilingual gloss)"]
        S6B["Track B: Botanist / Ethnobotanist Review\n(Voucher match, binomial confidence, regional substitutions)"]
        S6C["Track C: Contributor & Elder Review (Audio-First UI)\n(Approve · Append Correction · Log Dispute · Redact Segment · Tighten Tier)"]
    end

    subgraph COMMIT["Stage 7: Canonical Commit, Scoped Indexing & Reciprocity"]
        S7A["Atomic Commit to Canonical DB\n+ Append-Only record_revisions Ledger"]
        S7B["Permission-Partitioned Search & Vector Indexing\n(Public / Community / Vault — Never Mix)"]
        S7C["Generate Offline Community Return Package\n(USB/SSD + Self-Contained Bilingual HTML Player)"]
        S7A --> S7B
        S7A --> S7C
    end

    EDGE --> INTAKE
    INTAKE --> MEDIA
    MEDIA --> ASR
    ASR --> EXTRACT
    EXTRACT --> REVIEW
    REVIEW -->|"Segment Redaction Requested"| MEDIA
    REVIEW -->|"Approved / Disputed-Preserved"| COMMIT
```

---

## 3. Ingestion Lifecycle State Machine

Every field session and media asset transitions through an auditable finite state machine (`media_assets.ingest_status` and `ingestion_jobs.state`):

```mermaid
stateDiagram-v2
    [*] --> FIELD_CAPTURED: session.json + raw files logged
    FIELD_CAPTURED --> QUARANTINED: uploaded to intake dropzone
    QUARANTINED --> REJECTED_NO_CONSENT: missing allow_recording consent
    QUARANTINED --> AIP_SEALED: SHA-256 verified, EXIF sanitized, BagIt sealed
    AIP_SEALED --> TRANSCODING: create proxies, WAV, keyframes
    TRANSCODING --> TRANSCRIBING: multilingual ASR + diarization
    TRANSCRIBING --> EXTRACTING_ENTITIES: candidate plants/spells/rituals/beings
    EXTRACTING_ENTITIES --> AWAITING_REVIEW: staged in review queue
    AWAITING_REVIEW --> REDACTING: elder requests segment mute/blur/trim
    REDACTING --> AWAITING_REVIEW: redacted proxy verified
    AWAITING_REVIEW --> SEALED_RESTRICTED: elder sets tier=restricted or revokes
    AWAITING_REVIEW --> PUBLISHED_CANONICAL: all required tracks signed off
    PUBLISHED_CANONICAL --> REVISION_APPENDED: subsequent correction or dispute added
    PUBLISHED_CANONICAL --> REVOKED_PURGED: consent withdrawn (SLA <1h index purge)
```

---

## 4. Detailed Stage-by-Stage Engineering Specification

### Stage 0: Pre-Capture Consent & Offline-First Field Capture Kit

Fieldwork in rural West Africa, the Caribbean, and Bahian *terreiros* frequently operates with intermittent or zero cellular connectivity, high humidity, and multi-device production crews (documentary cinema cameras + handheld digital audio recorders + ethnobotanist smartphones + physical herbarium presses).

1. **Consent-First Protocol:**
   - Before capturing any audio/video, the field team records **written OR audio-recorded oral consent** directly linked to the session ID (`consent_records`).
   - Oral consent clips are stored as separate non-public provenance files (`consent_audio_uri`) so non-literate or oral-first elders have the exact same legal and ethical agency as written signatories.
   - If an elder invokes a boundary (e.g., *"Do not film this shrine or record this chant"*), the Field Companion App logs a **`non_documentation_log`** entry immediately (recording *only* the boundary decision, never the content).
2. **Structured Field Sidecar (`session.json`):**
   - Validated against [schema/field_session_manifest.schema.json](../schema/field_session_manifest.schema.json).
   - Captures: `session_id` (ULID/UUIDv7), `campaign_code` (e.g., `LHM-SITE01-2026-01`, `LHM-SITE02-2027-04`), `tradition_ids`, `community_house_id`, `participants[]` (with role, ritual title, attribution mode), `languages_spoken[]` (ISO 639-3), `geo_precision_policy`, `default_access_tier`, `granular_permissions`, `herbarium_voucher_codes[]`, and `files[]` with pre-computed SHA-256 checksums.
3. **Deterministic Field Naming & Timecode Sync:**
   - Recommended filename stem: `{CAMPAIGN}_{YYYYMMDD}_{SESSION_SEQ}_{DEVICE}_{TAKE}.{ext}` (e.g., `LHM-SITE02-20270314-S04-CAM01-T02.mov`).
   - Cinema camera + external field recorder (Sound Devices / Zoom F6) jam-sync SMPTE timecode (23.976 or 29.97 fps) OR record an audible slate/clapper at take start so multi-track audio and video align automatically in Stage 2.
4. **3-2-1 Rugged Field Offload:**
   - Every evening in the field, offload camera cards using verified copy tooling (`ShotPut Pro` / `Silverstack` / open-source `xxhsum` + `sha256sum` BagIt script) to **two encrypted rugged SSDs** (LUKS/FileVault/VeraCrypt) stored separately, before formatting any SD card.

---

### Stage 1: Quarantine Intake, Fixity Verification & OAIS Archival Packaging

No raw media enters the canonical archive directly. All uploads land in a **Quarantine Zone** with zero public read access.

1. **Resumable Chunked Upload (`tus.io` / `rclone` over TLS):** Supports multi-gigabyte cinema masters over unstable connections, plus offline encrypted SSD courier intake for multi-terabyte documentary shoots.
2. **Cryptographic Fixity & Deduplication:**
   - Compute streaming SHA-256 hash; compare against `session.json` client hash (detecting bit-rot or transfer corruption) and against `media_assets.sha256` (preventing duplicate ingestion—just as our corpus manifest caught 8 exact duplicate files across root and subfolders!).
3. **Hard Gate — Consent Verification:**
   - If `consent_record_id` is missing or `allow_recording = FALSE`, the asset halts in `REJECTED_NO_CONSENT` quarantine and alerts the Archive Steward. Legacy donated files (such as `legacy_ritual_video_sample.mp4`) require an explicit steward provenance ticket (`provenance_tier = 'legacy_pending_clearance'`) and default to `access_tier = 'restricted'` until cleared.
4. **Technical Inspection & Metadata Sanitization:**
   - Run `ffprobe -v quiet -print_format json -show_format -show_streams` and `exiftool -j -G` to extract codecs, bitrates, sample rates, duration, color space, camera model, creation timestamps, and GPS tags.
   - **GPS/EXIF Firewall:**
     - If GPS tags (`0x8825` / QuickTime `©xyz`) exist and `geo_precision_policy != 'exact'`, extract coordinates into the restricted `place_sensitive_geometries` table (or discard completely if `redacted_sacred`), and **strip all location & serial-number metadata** from every derivative proxy.
5. **OAIS Archival Information Package (AIP):**
   - Package the bit-exact original master + `session.json` + technical metadata JSON + SHA-256 `manifest-sha256.txt` into a **BagIt (RFC 8493)** directory stored in immutable, KMS-encrypted archival object storage (S3 Glacier Deep Archive / Wasabi / institutional LTO-9 tape mirror).

---

### Stage 2: Media Normalization & Multimodal Preprocessing

From the vaulted master, deterministic FFmpeg workers generate standardized derivatives (stored in tier-segregated buckets):

| Derivative Artifact | Spec | Purpose |
| :--- | :--- | :--- |
| **Streaming Video Proxy** | H.264/AV1 HLS multi-bitrate (`1080p`, `720p`, `480p`), `-map_metadata -1`, burn-in optional watermark for preview review | Browser playback in Review UI & Web Portal |
| **ASR Audio Track** | `16 kHz`, 16-bit PCM mono WAV (`pcm_s16le`), EBU R128 loudness normalized (`-16 LUFS`) | Input to diarization & multilingual ASR |
| **Waveform Peaks JSON** | `audiowaveform` 100 samples/sec JSON | Interactive timeline scrubbing & segment redaction UI |
| **Extracted Keyframes** | PySceneDetect / FFmpeg shot-change + 1-frame/5s plant close-up candidates, perceptual-hash deduplicated (WebP + JPEG) | Botanical identification, altar/material culture tagging, visual search |
| **Speech/Percussion Stems (Conditional)** | Local **HTDemucs** / Silero VAD separation when field audio mixes spoken explanation with *batá*/*atabaque*/*assotor* drums, bells, market traffic, or forest insects | Dramatically reduces ASR word-error-rate without erasing ritual soundscape from the archival master |

**Segment-Level Redaction Engine:** When an elder in Stage 6 flags `[start_ms, end_ms]` as restricted (e.g., an initiatory chant or unintended face/shrine in frame), Stage 2 re-renders ONLY the public/community proxy using FFmpeg filtergraphs (`volume=enable='between(t,252.0,303.0)':volume=0`, `boxblur` ROI mask, or hard segment trim with a clean title card *"Segment omitted per community protocol"*). The vaulted master remains untouched unless cryptographic erasure is requested.

---

### Stage 3: Multilingual ASR, Diarization & Timecoded Alignment

This is the hardest technical challenge of *Leaves Have Memory*. Field recordings will regularly feature **intra-sentence code-switching** (e.g., a Haitian Vodou priestess shifting between Haitian Kreyòl, French, English, and *Langaj*; a Babaláwo in Bahia shifting between Brazilian Portuguese and Yorùbá ritual verses; an elder in southern Benin shifting between Gungbe, Fon, Yorùbá, and French).

#### 3.1 Compute Sovereignty Routing (Mandatory Pre-Check)
Before sending ANY audio buffer to a model, the Stage 3 router reads `access_tier` and `allow_ai_training`:
- **`restricted` or `private`:** Never leaves self-hosted/local sovereign GPU hardware (or bypasses automated ASR entirely if contributor requests human-only transcription).
- **`community_limited` or `allow_ai_training = FALSE`:** Routes strictly to **local self-hosted open-weights models** (zero external telemetry/retention).
- **`public` with `allow_ai_training = TRUE`:** May use zero-data-retention enterprise endpoints or self-hosted GPU cluster.

#### 3.2 Language-Tiered ASR Strategy

| Language Group in Project | Primary ASR / Alignment Stack | Domain Adaptation Strategy |
| :--- | :--- | :--- |
| **English, Spanish, Portuguese, French** | Self-hosted `Whisper-large-v3` + `WhisperX` (wav2vec2 forced alignment) | Custom prompt glossary seeded from `plant_names` & `beings` tables (e.g., *omiero, bóveda, despojo, siguaraya, rompe saraguey, terreiro, assentamento*) to prevent phonemic mangling. |
| **Haitian Kreyòl (`hat`), Yorùbá (`yor`)** | Fine-tuned **Meta MMS (`mms-1b-all`)** / **Omnilingual ASR** / **Whisper-v3-Yorùbá** + `WhisperX` alignment | **Strict Unicode NFC Diacritic Preservation:** Yorùbá tone marks (`à á è é ì í ò ó ù ú`) and subdots (`ẹ ọ ṣ`) change lexical meaning (e.g., *ewé* leaf vs *èwè*; *ọṣẹ* soap vs *òṣè*). Auto-flag segments with low acoustic confidence (`< 0.65`) for native linguist review. |
| **Fon (`fon`), Gungbe (`guw`), Ewe (`ewe`), Ritual *Langaj* / *Lukumí* / *Kikongo*** | **Meta MMS (`fon`/`ewe`)** for draft timestamps + **Human-in-the-Loop Forced Alignment (ELAN `.eaf` / WebVTT)** | Never let an LLM "auto-correct" ritual *Langaj*, *Lukumí*, or *ofọ̀* into modern French/Spanish/English! Tag ritual utterances as `register = 'ritual_liturgical'` and `do_not_translate = TRUE` until cleared by a ritual specialist. |

#### 3.3 Speaker Diarization & Structured Output
- Run local `pyannote.audio` speaker diarization to label `SPEAKER_00`, `SPEAKER_01`, then map clusters to `people.id` from `session.json` (recording both chronological age and ritual seniority!).
- Emit dual archival transcript formats:
  1. **Canonical JSON** (`transcript.json`): word-level `[start_ms, end_ms]`, `speaker_person_id`, `language_iso639_3`, `verbatim_text`, `confidence`, `register` (`conversational`, `ritual_chant`, `prayer_ofo`, `plant_naming`).
  2. **Archival Interchange Formats:** **ELAN `.eaf`** (the gold standard in linguistic & ethnobotanical archiving) + **WebVTT (`.vtt`)** for multi-track video captions.

---

### Stage 4: Multimodal Entity & Knowledge Extraction (Staging Layer)

Raw transcripts and keyframes are NOT written directly into canonical tables. Instead, an extraction worker generates **staged candidate records** (`extraction_candidates` table) linked by mandatory **Mirroring Bridge** citations:

1. **Transcript Windowing (Sliding 90-second windows with 15-second overlap):**
   - Local/sovereign structured-output LLM extracts candidate JSON payloads conforming to the canonical database schema:
     - **Plant mentions:** vernacular/ritual name spoken, language, plant part (*leaf/ewé*, *bark/epo*, *root/egbò*, *seed*, *resin*), harvest protocol, medicinal use (*Materia Medica*), ritual function (*Materia Àṣẹ*), taboos (*èèwọ̀*), substitutions.
     - **Spell / Remedy mentions:** preparation type (bath/*baño*, infusion, *omiero*, oil, smoke/*limpia*, *akose*), ingredients + quantities, preparation steps, verbatim prayer/chant.
     - **Ritual mentions:** ceremony type, timing (dawn/midnight/lunar), disposal rules (crossroads, river, ocean, tree base), participants.
     - **Being / Spirit mentions:** exact name/path spoken (preserving tradition specificity: *Èṣù*, *Exu*, *Elegba*, *Legba*, *Mavambo*, *Ṣàngó*, *Anima Sola*, *Ìyáàmì*, *Egún*).
     - **Ailment / Condition mentions:** cultural nosology (*susto*, *mal ojo*, *mal aire*, *ajogún*) and biomedical symptoms.
2. **Visual Keyframe Enrichment:**
   - Vision-Language Model (self-hosted Qwen2.5-VL / LLaVA or botanist-assisted **Pl@ntNet / iNaturalist** local classifier on *public* leaf frames only) tags keyframes showing:
     - Fresh plant morphology (leaf venation, flower, bark, fruit) → linked to physical **herbarium voucher ID** if collected in `session.json`.
     - Material culture objects (e.g., painted ceremonial calabash bowls, clay pots, altar vessels, *cascarilla*, market bundles) → tagged with museum-compatible **AAT / CIDOC-CRM** object types.
3. **Hard Mirroring Bridge Invariant:**
   - The extraction schema rejects any candidate record lacking `evidence_passages[]` with `{media_asset_id, start_ms, end_ms, verbatim_quote, speaker_person_id}`. Zero ungrounded hallucinations can enter the review queue.

---

### Stage 5: Automated Botanical & Taxonomic Reconciliation

Before human review, every extracted plant mention runs through the **Taxonomic Resolver** against a locally cached snapshot of **POWO (Plants of the World Online) / WFO (World Flora Online) / GBIF Backbone** plus the project's growing multilingual synonym table (bootstrapped from Verger *Ewé*, Quiros-Moran, Florez, and comparative Umbanda/Candomblé references):

1. **Synonym Normalization:** Maps historical or misspelled names (e.g., `Chenopodium ambrosioides` → accepted `Dysphania ambrosioides`; `Eupatorium odoratum` → `Chromolaena odorata`; `Rosmarinus officinalis` → `Salvia rosmarinus`; `Bryophyllum pinnatum` → `Kalanchoe pinnata`) **while keeping the original source spelling intact** in `evidence_passages` and `plant_names`!
2. **Regional Complex & Ambiguity Detection:** Flags common names known to span multiple species across regions (e.g., *Arrebenta cavalo / Ewé Bòbó* → `Solanum palinacanthum` / `S. capsicoides` / `S. aculeatissimum`; *Aroeira / Àjóbi* → `Schinus terebinthifolia` vs `Myracrodruon urundeuva`; *Prodigiosa* → `Kalanchoe pinnata` vs `K. daigremontiana`) with `determination_confidence = 'ambiguous_complex'` so a botanist must verify against the video frame or herbarium voucher.
3. **Automated Safety & Conservation Tagging:** Cross-references resolved binomials against a curated toxicology/CITES/IUCN lookup table, automatically attaching review warnings for toxic species (*Brugmansia*, *Abrus precatorius*, *Erythrophleum suaveolens*, *Ricinus communis*) and threatened species (*Santalum album*, *Hydrastis canadensis*, *Salvia apiana*).

---

### Stage 6: Human-in-the-Loop Collaborative Verification (3-Track Review)

No field record transitions to `PUBLISHED_CANONICAL` without completing its required verification tracks:

| Track | Reviewer Role | Specific Verification Tasks |
| :--- | :--- | :--- |
| **Track A: Linguistic & Cultural Translation** | Native speaker / linguist (Kreyòl, Yorùbá, Fon, Gungbe, Portuguese, Spanish) | Verify tone marks/subdots, code-switching boundaries, idiomatic glosses, and mark sacred/untranslatable phrases `do_not_translate = TRUE`. |
| **Track B: Botanical & Taxonomic Determination** | Partner botanist / regional herbarium curator | Inspect plant keyframes & physical herbarium voucher; confirm `botanical_taxa` link, `determination_method` (`voucher_specimen`, `photo_expert`, `informant_report_only`), and conservation flags. |
| **Track C: Contributor & Elder Stewardship Review** | Originating contributor, presiding priest/priestess, or designated house elder | **Audio-first review interface** (plays back video/audio clips with spoken summaries rather than assuming desktop text literacy!). Reviewer can: **(1) Approve**, **(2) Append Correction** (preserved alongside draft), **(3) Record Lineage Disagreement** (inserted into `interpretations_and_disputes`), **(4) Request Segment Redaction** (triggers Stage 2 mute/blur/trim), or **(5) Tighten Access Tier / Revoke**. |

---

### Stage 7: Canonical Commit, Permission-Gated Indexing & Return Packages

1. **Atomic Canonical Commit:** Verified staged entities are promoted into `plants`, `plant_names`, `plant_taxon_mappings`, `spells_and_remedies`, `rituals`, `beings`, `evidence_passages`, and linked `access_policies`. An immutable JSON snapshot is appended to `record_revisions`.
2. **Permission-Partitioned Indexing:**
   - Public records feed the `public` FTS5/OpenSearch index + public multilingual vector index (`e5-multilingual` / `BGE-M3` self-hosted).
   - `community_limited` records feed only their house's isolated index namespace.
   - `private`/`restricted` records are **never** pushed to shared search/vector stores.
3. **Automated Community Return Package Generation:**
   - A CLI builder (`export_return_package.py`) compiles an offline static bundle (HTML + JS player + subtitled MP4 proxies + JSON/PDF bilingual plant cards + consent receipts) encrypted for delivery via USB/SSD to the contributing house (*ilé*, *terreiro*, *sosyete*).

---

## 5. Multi-Format Ingestion Support (Bridging Today's PDFs to Tomorrow's Field AV)

Because *Leaves Have Memory* unites **legacy textual/archival sources** (PDFs, monographs, `.docx`, `.pages`, museum catalogs, herbarium sheets) with **new field AV collections**, both share the exact same canonical schema and Mirroring Bridge provenance model:

| Input Modality | Stage 1–3 Extractor | Mirroring Bridge Anchor (`evidence_passages`) | Prototype Status |
| :--- | :--- | :--- | :--- |
| **Digital PDFs (text-selectable)** | `pypdf` / `pymupdf` (`fitz`) page-by-page extraction + OCR fallback (`tesseract` / `tools/ocr_pdf.py` for scanned books like *101 Medicinas de Ifá*) | `source_id` + `page_start` / `page_end` + `verbatim_quote` | **Active in Prototype** (`src/ingest_corpus.py`) |
| **DOCX / Apple Pages (`.pages`)** | Pure-Python XML (`word/document.xml`) & Snappy-IWA text unpacker + preview rendering | `source_id` + `paragraph_index` + `verbatim_quote` | **Active in Prototype** (`src/pdf_extract_helper.py` stdlib unpacker) |
| **Field Video & Audio (`.mp4`, `.mov`, `.wav`, `.opus`)** | FFmpeg proxy + `WhisperX` / Meta MMS + `pyannote` + Keyframe VLM | `source_id` + `media_asset_id` + `start_ms` / `end_ms` + `speaker_person_id` + `verbatim_quote` | **Schema & Manifest Ready** (`field_session_manifest.schema.json`) |
| **Field & Museum Photography (`.jpg`, `.tiff`, `.dng`)** | EXIF/XMP vault & GPS sanitizer + visual annotation bounding boxes + museum catalog crosswalk (CIDOC-CRM / Darwin Core) | `source_id` + `media_asset_id` + `bbox_json` + `specimen_catalog_number` | **Schema & Probe Ready** (EXIF GPS `0x8825` detector in `src/ingest_corpus.py`) |

---

## 6. Storage, Throughput & Infrastructure Sizing (Phase 1–2 Planning)

Estimating from typical documentary ethnobotany fieldwork (e.g., 40 hours of 4K cinema footage + 80 hours of 24-bit WAV field interviews + 3,000 RAW/JPEG photographs per country phase):

| Storage Tier | Raw Volume / Country Phase | Archival Technology | Governance Scope |
| :--- | :--- | :--- | :--- |
| **Master Vault (OAIS AIP)** | ~8–12 TB (ProRes/MXF masters + RAW photos + BWF WAV) | Encrypted cold object storage (2 geo-regions) + offline LTO-9 / mirrored institutional NAS | Immutable, zero public access, KMS per-tier keys |
| **Working Derivatives & Proxies** | ~400–600 GB (HLS 1080p/720p, 16kHz WAV, WebP keyframes) | Hot object storage behind signed-URL policy broker | Strict separation of `public` vs `community_limited` buckets |
| **Canonical Database + Indexes** | < 5 GB (PostgreSQL 16 + PostGIS + `pgvector` + FTS) | Managed or university-hosted PostgreSQL with automated encrypted WAL backups | PostgreSQL Row-Level Security (RLS) enforced |
| **Compute (ASR + Separation + VLM)** | 1× dedicated sovereign GPU workstation (e.g., 24–48 GB VRAM RTX 4090 / L40S) | Runs `HTDemucs`, `pyannote`, `Whisper-large-v3`, `MMS-1B`, local Qwen/Llama | Ensures `restricted`, `private`, and `allow_ai_training = FALSE` media **never touches external clouds** |

---

## 7. Failure Modes, Dead-Letter Handling & Quality Telemetry

1. **Corrupt Transfer / Hash Mismatch:** Halts in Quarantine; auto-notifies field technician with exact missing/corrupted filename before SD cards are cleared.
2. **Low-SNR Audio / Heavy Percussion Overlap:** Auto-detects SNR `< 5 dB` or high ASR perplexity; automatically queues `HTDemucs` vocal-isolation pass and routes to human transcription rather than emitting garbled text.
3. **Diacritic / Tone-Mark Stripping Regression:** CI/CD validation asserts NFC Unicode preservation on Yorùbá (`ẹ ọ ṣ à á`), Fon (`ɖ ɛ ɔ`), Haitian Kreyòl (`è ò`), and Spanish/Portuguese accents across every JSON/SQL round-trip.
4. **Dead-Letter Queue (DLQ):** Any failed transcode, ASR timeout, or schema validation error persists full stack trace and input pointer in `ingestion_jobs` (`status = 'failed_dlq'`) for deterministic idempotent replay without re-uploading raw gigabytes.
