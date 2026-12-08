# Leaves Have Memory — Digital Archive Design & Prototype

> **Initiative:** *Leaves Have Memory: Ethnobotany in Transatlantic Orisha & Vodun Traditions*  
> **Scope:** Canonical 7-layer database schema design, ethical governance & access-control specification, field audio-visual ingestion pipeline architecture, and a portable, zero-dependency SQLite + FTS5 prototype populated from a **fair-use bibliographic sample dataset**.

---

## Directory Layout

```text
leaves_have_memory/
├── README.md                                        # This overview & quickstart
├── docs/
│   ├── 01_database_schema_design.md                 # Canonical 7-layer database schema & ER diagrams
│   ├── 02_governance_ethics_and_access_control.md   # 4 access tiers, 8 permissions, AI opt-out, GPS/EXIF, refusal log
│   └── 03_field_av_ingestion_pipeline.md            # 8-stage offline-first field AV/photo ingestion pipeline
├── schema/
│   ├── leaves_have_memory.sql                       # Executable SQLite 3.37+ DDL (42 domain tables + 7 views + FTS5)
│   └── field_session_manifest.schema.json           # JSON Schema (Draft 2020-12) for Stage 0 field session.json
├── data/
│   └── sample_extracted/                            # Public fair-use sample JSON bundles (00–05; quotes <= 250 chars)
│       ├── 00_governance_people_places.json         # Anonymized institutional placeholders & published authors
│       ├── 01_sources_and_media.json                # Bibliographic references & synthetic AV/GPS governance fixtures
│       ├── 02_beings_and_crosslinks.json            # Non-collapsed transatlantic beings, ailments & non-plant materia
│       ├── 03_plants_and_taxonomy.json              # 30 cross-tradition plants, taxonomic complexes & taboos
│       ├── 04_spells_rituals_prayers.json           # Representative cited formulations, rituals & governance fixtures
│       └── 05_evidence_and_revisions.json           # Concise fair-use Mirroring Bridge citations & preserved disputes
├── src/
│   ├── init_db.py                                   # Initialize/reset SQLite schema & verify integrity
│   ├── ingest_corpus.py                             # Idempotent ingestion + optional SHA-256/EXIF/MP4 probe + FTS5
│   ├── query_db.py                                  # CLI archive explorer & access-tier role simulator
│   ├── export_views.py                              # Public-view Markdown catalog exporter
│   └── pdf_extract_helper.py                        # Multi-format extractor (DOCX/Pages stdlib; PDF via pypdf/fitz)
├── tests/
│   ├── verify_db.py                                 # Automated integrity, governance isolation & Mirroring Bridge suite
│   └── audit_public_safety.py                       # Pre-PR guard verifying zero secrets, local paths, or copyright leaks
└── exports/                                         # Generated public-view Markdown previews (from sample_extracted)
    ├── database_stats.md
    ├── materia_medica_and_ase_preview.md
    ├── spells_and_rituals_catalog.md
    └── beings_transatlantic_catalog.md
```

> **Note on Copyright & Local Files:** All scripts resolve paths relatively via `Path(__file__).resolve()` and require zero external Python packages (Python 3.10+ stdlib only). Generated SQLite binaries (`data/*.db*`), local PDFs (`corpus/`), and full private extractions (`data/local_extracted/`) are gitignored so this public repository ships strictly schemas, code, anonymized architecture docs, and concise fair-use bibliographic sample fixtures.

---

## Quickstart (Cross-Platform, Zero External Dependencies)

Run from the repository root (or inside `leaves_have_memory/`):

```bash
# 1. Build & ingest the prototype SQLite database from the fair-use sample bundles
python leaves_have_memory/src/ingest_corpus.py --reset

# 2. Run automated integrity, governance, EXIF GPS & FTS5 verification checks
python leaves_have_memory/tests/verify_db.py

# 3. Run public-safety & fair-use compliance audit
python leaves_have_memory/tests/audit_public_safety.py

# 4. Explore the archive via CLI
python leaves_have_memory/src/query_db.py stats
python leaves_have_memory/src/query_db.py search "susto"
python leaves_have_memory/src/query_db.py plant "Petiveria alliacea"
python leaves_have_memory/src/query_db.py plant "Prodigiosa"
python leaves_have_memory/src/query_db.py being "Exu"
python leaves_have_memory/src/query_db.py spell "Anima Sola"
python leaves_have_memory/src/query_db.py ritual "Bóveda"
python leaves_have_memory/src/query_db.py search "Legacy" --role public
python leaves_have_memory/src/query_db.py search "Legacy" --role steward
python leaves_have_memory/src/query_db.py ai-export

# 5. Regenerate Markdown preview catalogs (strictly from v_public_* views)
python leaves_have_memory/src/export_views.py
```

If you maintain an extended private corpus in the gitignored `leaves_have_memory/data/local_extracted/` directory, ingest it locally with:

```bash
python leaves_have_memory/src/ingest_corpus.py --reset --extracted leaves_have_memory/data/local_extracted
```

---

## Fair-Use Sample Coverage

The committed `data/sample_extracted/` dataset includes strictly bibliographic citations, analytical summaries, and short fair-use snippets (<= 250 characters each) referencing published monographs and peer-reviewed scholarship across:
- **Lou Florez (2022)** — *The Modern Art of Brujería* (Ulysses Press, ISBN 978-1-64604-319-4)
- **Dalia Quiros-Moran (2003)** — *Guide to Afro-Cuban Herbalism*
- **Pierre Fatumbi Verger (1995)** — *Ewé: The Use of Plants in Yoruba Society*
- **Chief Solagbade Popoola (2015)** — *101 Medicinas de Ifá y Remedios Herbales* (ISBN 978-0-9903566-4-6)
- **Rychelmy Imbiriba Veiga (2014, 2020)** — *Pai Procópio de Ogum* (UFBA) & *Orisha or Devil* (*Revista Calundu*, DOI `10.26512/revistacalundu.v4i2.35815`)
- **Marcelo Cândido (2024)** — *Òsányìn: Origem, Mitos, Epítetos e Sincretismo* (ISBN 978-65-01-07709-3)
- **Miguel A. De La Torre (2004)** — *Santería* (Eerdmans), **J. Omosade Awolalu (1979)** — *Yoruba Beliefs and Sacrificial Rites* (Longman), and **Baba Ifa Karade (2020)** — *The Handbook of Yoruba Religious Concepts* (Weiser), plus synthetic governance fixtures modeling EXIF GPS quarantine and legacy AV consent review.
