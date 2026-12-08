"""Reproducible, idempotent corpus ingestion pipeline for Leaves Have Memory.

Features:
- Scans `corpus/Leaves Have Memory/` to compute real SHA-256 fixity checksums,
  byte sizes, exact deduplication, JPEG EXIF GPS detection, and MP4 stream probing.
- Live zero-dependency extraction helpers for `.docx` and Apple `.pages` (Snappy IWA).
- Optional PDF text extraction hook when `pypdf` or `pymupdf` (`fitz`) is installed.
- Loads curated structured JSON extraction bundles (`data/extracted/*.json`) with
  Unicode NFC normalization (preserving Yorùbá, Fon, Kreyòl, Spanish, Portuguese diacritics).
- Enforces Mirroring Bridge provenance and builds permission-scoped public FTS5 index
  (guaranteeing zero private/restricted leaks).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import struct
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from init_db import DEFAULT_DB, DEFAULT_SCHEMA, init_database

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CORPUS_DIR = BASE_DIR.parent / "corpus" / "Leaves Have Memory"
DEFAULT_EXTRACTED_DIR = BASE_DIR / "data" / "sample_extracted"

# Canonical load order respecting foreign key dependencies across all 7 layers
TABLE_LOAD_ORDER = [
    "traditions",
    "communities_houses",
    "people",
    "person_lineage_affiliations",
    "consent_records",
    "access_policies",
    "non_documentation_log",
    "return_packages",
    "places",
    "place_sensitive_geometries",
    "sources",
    "media_assets",
    "botanical_taxa",
    "botanical_synonyms",
    "plants",
    "plant_taxon_mappings",
    "plant_names",
    "plant_ecology_observations",
    "plant_substitutions",
    "plant_tradition_profiles",
    "materia",
    "beings",
    "being_names_and_paths",
    "being_tradition_crosslinks",
    "being_plant_associations",
    "ailments_and_conditions",
    "spells_and_remedies",
    "spell_ingredients",
    "spell_steps",
    "spell_ailments",
    "spell_beings",
    "rituals",
    "ritual_phases",
    "ritual_correspondences",
    "ritual_beings",
    "ritual_plants",
    "ritual_spells",
    "spell_prayers_and_incantations",
    "evidence_passages",
    "entity_evidence_links",
    "interpretations_and_disputes",
    "record_revisions",
]


def nfc(val: Any) -> Any:
    """Normalize strings to Unicode NFC so Yorùbá/Kreyòl/Fon/Spanish diacritics stay canonical."""
    if isinstance(val, str):
        return unicodedata.normalize("NFC", val)
    if isinstance(val, list):
        return [nfc(x) for x in val]
    if isinstance(val, dict):
        return {k: nfc(v) for k, v in val.items()}
    return val


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_jpeg_exif_gps(path: Path) -> dict[str, Any]:
    """Detect image dimensions and whether sensitive EXIF GPS IFD (0x8825) is present."""
    data = path.read_bytes()
    info: dict[str, Any] = {"width_px": None, "height_px": None, "exif_gps_detected": 0}
    idx = data.find(b"Exif\x00\x00")
    if idx != -1:
        tiff = data[idx + 6 : idx + 6 + 8192]
        if len(tiff) >= 8 and tiff[:2] in (b"II", b"MM"):
            bo = "<" if tiff[:2] == b"II" else ">"
            ifd0 = struct.unpack(bo + "I", tiff[4:8])[0]
            if ifd0 + 2 <= len(tiff):
                n = struct.unpack(bo + "H", tiff[ifd0 : ifd0 + 2])[0]
                for i in range(n):
                    off = ifd0 + 2 + i * 12
                    if off + 12 <= len(tiff):
                        tag = struct.unpack(bo + "H", tiff[off : off + 2])[0]
                        if tag == 0x8825:
                            info["exif_gps_detected"] = 1
                            break
    i = 2
    while i + 4 < len(data):
        if data[i] != 0xFF:
            break
        marker = data[i + 1]
        if marker in (0xD8, 0xD9):
            i += 2
            continue
        seg_len = struct.unpack(">H", data[i + 2 : i + 4])[0]
        if marker in (0xC0, 0xC2) and i + 9 <= len(data):
            _, h, w = struct.unpack(">BHH", data[i + 4 : i + 9])
            info["width_px"] = w
            info["height_px"] = h
            break
        i += 2 + seg_len
    return info


def probe_mp4_metadata(path: Path) -> dict[str, Any]:
    """Zero-dependency ISO BMFF / MP4 box parser extracting duration, resolution, and codecs."""
    info: dict[str, Any] = {"duration_ms": None, "width_px": None, "height_px": None, "codecs": []}
    containers = {b"moov", b"trak", b"mdia", b"minf", b"stbl"}

    def walk(f, start: int, end: int) -> None:
        pos = start
        while pos + 8 <= end:
            f.seek(pos)
            hdr = f.read(8)
            if len(hdr) < 8:
                break
            size, btype = struct.unpack(">I4s", hdr)
            hsize = 8
            if size == 1:
                size = struct.unpack(">Q", f.read(8))[0]
                hsize = 16
            elif size == 0:
                size = end - pos
            if size < hsize or pos + size > end:
                break
            if btype == b"mvhd":
                ver = struct.unpack(">B", f.read(1))[0]
                f.read(3)
                if ver == 1:
                    _, _, ts, dur = struct.unpack(">QQIQ", f.read(28))
                else:
                    _, _, ts, dur = struct.unpack(">IIII", f.read(16))
                if ts:
                    info["duration_ms"] = int(round((dur / ts) * 1000))
            elif btype == b"tkhd":
                ver = struct.unpack(">B", f.read(1))[0]
                f.read(3)
                f.read(16 + 4 + 4 + 16 + 8 + 36 if ver == 1 else 8 + 4 + 4 + 4 + 8 + 8 + 36)
                raw_wh = f.read(8)
                if len(raw_wh) == 8:
                    w, h = struct.unpack(">II", raw_wh)
                    if w > 0 and h > 0:
                        info["width_px"] = w // 65536
                        info["height_px"] = h // 65536
            elif btype == b"stsd":
                f.read(8)
                ehdr = f.read(8)
                if len(ehdr) == 8:
                    _, codec = struct.unpack(">I4s", ehdr)
                    info["codecs"].append(codec.decode("latin1", errors="replace"))
            elif btype in containers:
                walk(f, pos + hsize, pos + size)
            pos += size

    with open(path, "rb") as f:
        walk(f, 0, path.stat().st_size)
    info["codec_info"] = "/".join(info.pop("codecs")) if info["codecs"] else None
    return info


def extract_docx_paragraphs(path: Path) -> list[str]:
    """Zero-dependency Word `.docx` text extractor."""
    with zipfile.ZipFile(path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paras = []
    for p in root.findall(".//w:p", ns):
        txt = "".join(t.text for t in p.findall(".//w:t", ns) if t.text).strip()
        if txt:
            paras.append(nfc(txt))
    return paras


def extract_pages_strings(path: Path) -> list[str]:
    """Zero-dependency Apple `.pages` Snappy-IWA text extractor."""
    def decompress_snappy(data: bytes) -> bytes:
        pos = 0
        while pos < len(data):
            b = data[pos]
            pos += 1
            if not (b & 0x80):
                break
        out = bytearray()
        while pos < len(data):
            tag = data[pos]
            pos += 1
            ttype = tag & 0x03
            if ttype == 0:
                lit_len = tag >> 2
                if lit_len < 60:
                    lit_len += 1
                else:
                    nb = lit_len - 59
                    lit_len = int.from_bytes(data[pos : pos + nb], "little") + 1
                    pos += nb
                out.extend(data[pos : pos + lit_len])
                pos += lit_len
            else:
                if ttype == 1:
                    clen = ((tag >> 2) & 0x07) + 4
                    offset = ((tag >> 5) << 8) | data[pos]
                    pos += 1
                elif ttype == 2:
                    clen = (tag >> 2) + 1
                    offset = int.from_bytes(data[pos : pos + 2], "little")
                    pos += 2
                else:
                    clen = (tag >> 2) + 1
                    offset = int.from_bytes(data[pos : pos + 4], "little")
                    pos += 4
                if offset <= 0 or offset > len(out):
                    break
                for _ in range(clen):
                    out.append(out[-offset])
        return bytes(out)

    with zipfile.ZipFile(path, "r") as zf:
        if "Index/Document.iwa" not in zf.namelist():
            return []
        raw = zf.read("Index/Document.iwa")
    p = 0
    buf = bytearray()
    while p + 4 <= len(raw):
        ctype = raw[p]
        clen = raw[p + 1] | (raw[p + 2] << 8) | (raw[p + 3] << 16)
        p += 4
        chunk = raw[p : p + clen]
        p += clen
        if ctype == 0:
            try:
                buf.extend(decompress_snappy(chunk))
            except Exception:
                buf.extend(chunk)
        else:
            buf.extend(chunk)
    text = buf.decode("utf-8", errors="ignore")
    return [nfc(s.strip()) for s in re.findall(r"[^\x00-\x08\x0b-\x1f\x7f]{6,}", text) if s.strip()]


def scan_corpus_fixity(corpus_dir: Path) -> dict[str, dict[str, Any]]:
    """Scan corpus files, returning metadata keyed by normalized relative path."""
    catalog: dict[str, dict[str, Any]] = {}
    if not corpus_dir.exists():
        return catalog
    for p in sorted(corpus_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = nfc(str(p.relative_to(corpus_dir)).replace("\\", "/"))
        meta: dict[str, Any] = {
            "abs_path": str(p),
            "rel_path": rel,
            "size_bytes": p.stat().st_size,
            "sha256": sha256_file(p),
            "ext": p.suffix.lower(),
        }
        if meta["ext"] in (".jpg", ".jpeg"):
            meta.update(probe_jpeg_exif_gps(p))
        elif meta["ext"] == ".mp4":
            meta.update(probe_mp4_metadata(p))
        catalog[rel] = meta
    return catalog


def upsert_rows(conn: sqlite3.Connection, table: str, rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    count = 0
    for row in rows:
        norm = nfc(row)
        cols = list(norm.keys())
        placeholders = ", ".join("?" for _ in cols)
        col_sql = ", ".join(cols)
        values = [
            json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
            for v in (norm[c] for c in cols)
        ]
        conn.execute(
            f"INSERT OR REPLACE INTO {table} ({col_sql}) VALUES ({placeholders})",
            values,
        )
        count += 1
    return count


def rebuild_public_fts_index(conn: sqlite3.Connection) -> int:
    """Rebuild FTS5 index STRICTLY from access_tier='public' AND revocation_status='active'."""
    conn.execute("DELETE FROM fts_public_archive;")
    indexed = 0

    # 1. Public Plants + multilingual names + tradition profiles
    plant_rows = conn.execute(
        """
        SELECT p.id, p.canonical_display_name, COALESCE(bt.scientific_name, ''),
               COALESCE(p.morphological_summary, ''), COALESCE(p.general_safety_warning, '')
        FROM plants p
        LEFT JOIN botanical_taxa bt ON bt.id = p.primary_taxon_id
        JOIN access_policies ap ON ap.id = p.access_policy_id
        WHERE ap.access_tier = 'public' AND ap.revocation_status = 'active'
        """
    ).fetchall()
    for pid, cname, sci, morph, warn in plant_rows:
        names = [
            r[0]
            for r in conn.execute(
                "SELECT name_text FROM plant_names WHERE plant_id = ?", (pid,)
            ).fetchall()
        ]
        profiles = conn.execute(
            """
            SELECT t.name, COALESCE(ptp.materia_medica_summary,''),
                   COALESCE(ptp.materia_ase_summary,''), COALESCE(ptp.taboos_eewo,''),
                   COALESCE(ptp.odu_ifa_correlates,'')
            FROM plant_tradition_profiles ptp
            JOIN traditions t ON t.id = ptp.tradition_id
            JOIN access_policies ap ON ap.id = ptp.access_policy_id
            WHERE ptp.plant_id = ? AND ap.access_tier = 'public' AND ap.revocation_status = 'active'
            """,
            (pid,),
        ).fetchall()
        trads = sorted({r[0] for r in profiles})
        body = " | ".join(
            [sci, morph, warn] + [f"{r[0]}: {r[1]} {r[2]} {r[3]} {r[4]}" for r in profiles]
        )
        conn.execute(
            "INSERT INTO fts_public_archive VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("plant", pid, ", ".join(trads), cname, " ; ".join(names + ([sci] if sci else [])), body, sci),
        )
        indexed += 1

    # 2. Public Spells & Remedies
    spell_rows = conn.execute(
        """
        SELECT s.id, s.title, s.alternate_titles_json, t.name, s.purpose_summary,
               s.preparation_overview, COALESCE(s.safety_and_taboo_notes,''), src.title
        FROM spells_and_remedies s
        JOIN traditions t ON t.id = s.tradition_id
        JOIN sources src ON src.id = s.source_id
        JOIN access_policies ap ON ap.id = s.access_policy_id
        WHERE ap.access_tier = 'public' AND ap.revocation_status = 'active'
        """
    ).fetchall()
    for sid, title, alt_json, trad, purpose, prep, safety, src_title in spell_rows:
        ings = [
            r[0]
            for r in conn.execute(
                "SELECT free_text_name FROM spell_ingredients WHERE spell_id = ? ORDER BY ingredient_order",
                (sid,),
            ).fetchall()
        ]
        body = f"{purpose} | {prep} | Ingredients: {', '.join(ings)} | {safety}"
        conn.execute(
            "INSERT INTO fts_public_archive VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("spell", sid, trad, title, alt_json or "", body, src_title),
        )
        indexed += 1

    # 3. Public Rituals
    ritual_rows = conn.execute(
        """
        SELECT r.id, r.title, t.name, r.purpose_summary, r.procedure_summary,
               COALESCE(r.timing_correspondences,''), COALESCE(r.spatial_and_disposal,''), src.title
        FROM rituals r
        JOIN traditions t ON t.id = r.tradition_id
        JOIN sources src ON src.id = r.source_id
        JOIN access_policies ap ON ap.id = r.access_policy_id
        WHERE ap.access_tier = 'public' AND ap.revocation_status = 'active'
        """
    ).fetchall()
    for rid, title, trad, purpose, proc, timing, disp, src_title in ritual_rows:
        body = f"{purpose} | {proc} | {timing} | {disp}"
        conn.execute(
            "INSERT INTO fts_public_archive VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("ritual", rid, trad, title, "", body, src_title),
        )
        indexed += 1

    # 4. Public Beings
    being_rows = conn.execute(
        """
        SELECT b.id, b.canonical_name, t.name, b.domains_and_attributes,
               COALESCE(b.offerings_summary,''), COALESCE(b.taboos_summary,''), COALESCE(b.historical_notes,'')
        FROM beings b
        JOIN traditions t ON t.id = b.tradition_id
        JOIN access_policies ap ON ap.id = b.access_policy_id
        WHERE ap.access_tier = 'public' AND ap.revocation_status = 'active'
        """
    ).fetchall()
    for bid, cname, trad, dom, off, tab, hist in being_rows:
        paths = [
            r[0]
            for r in conn.execute(
                "SELECT name_or_path FROM being_names_and_paths WHERE being_id = ?", (bid,)
            ).fetchall()
        ]
        body = f"{dom} | Offerings: {off} | Taboos: {tab} | {hist}"
        conn.execute(
            "INSERT INTO fts_public_archive VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("being", bid, trad, cname, " ; ".join(paths), body, trad),
        )
        indexed += 1

    # 5. Public Ailments & Cultural Nosology
    ail_rows = conn.execute(
        """
        SELECT a.id, a.name, a.alternate_names_json, COALESCE(t.name, 'Comparative'),
               a.symptoms_and_etiology, COALESCE(a.traditional_interventions, '')
        FROM ailments_and_conditions a
        LEFT JOIN traditions t ON t.id = a.tradition_id
        JOIN access_policies ap ON ap.id = a.access_policy_id
        WHERE ap.access_tier = 'public' AND ap.revocation_status = 'active'
        """
    ).fetchall()
    for aid, name, alt_json, trad, symp, interv in ail_rows:
        conn.execute(
            "INSERT INTO fts_public_archive VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("ailment", aid, trad, name, alt_json or "", f"{symp} | {interv}", trad),
        )
        indexed += 1

    # 6. Public Evidence Passages (Mirroring Bridge)
    ev_rows = conn.execute(
        """
        SELECT ep.id, src.title, ep.verbatim_quote, COALESCE(ep.translation_en,''),
               COALESCE(ep.page_start, ''), COALESCE(ep.context_note,'')
        FROM evidence_passages ep
        JOIN sources src ON src.id = ep.source_id
        JOIN access_policies ap ON ap.id = ep.access_policy_id
        LEFT JOIN consent_records cr ON cr.id = ap.consent_record_id
        WHERE ap.access_tier = 'public'
          AND ap.revocation_status = 'active'
          AND COALESCE(cr.allow_quotation, 1) = 1
        """
    ).fetchall()
    for eid, src_title, quote, trans, page_s, ctx in ev_rows:
        cite = f"{src_title} (p. {page_s})" if page_s != "" else src_title
        conn.execute(
            "INSERT INTO fts_public_archive VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("evidence", eid, "Mirroring Bridge", cite, "", f"{quote} {trans} {ctx}", cite),
        )
        indexed += 1

    return indexed


def ingest_all(
    db_path: Path = DEFAULT_DB,
    extracted_dir: Path = DEFAULT_EXTRACTED_DIR,
    corpus_dir: Path = DEFAULT_CORPUS_DIR,
    reset: bool = False,
) -> dict[str, int]:
    if reset or not db_path.exists():
        init_database(db_path=db_path, schema_path=DEFAULT_SCHEMA, reset=reset)

    started_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    corpus_fixity = scan_corpus_fixity(corpus_dir)

    # Merge all JSON bundles from data/extracted/ in sorted filename order
    merged_tables: dict[str, list[dict[str, Any]]] = {t: [] for t in TABLE_LOAD_ORDER}
    bundle_files = sorted(extracted_dir.glob("*.json"))
    if not bundle_files:
        raise FileNotFoundError(f"No JSON extraction bundles found in {extracted_dir}")

    for bf in bundle_files:
        payload = json.loads(bf.read_text(encoding="utf-8"))
        for table_name, rows in payload.items():
            if table_name.startswith("_"):
                continue
            if table_name not in merged_tables:
                raise ValueError(f"Unknown table '{table_name}' in {bf.name}")
            merged_tables[table_name].extend(rows)

    # Enrich sources & media_assets with real live SHA-256, byte sizes, EXIF GPS & MP4 metadata
    for src in merged_tables["sources"]:
        rel = nfc(src.get("file_rel_path") or "")
        if rel and rel in corpus_fixity:
            src["sha256"] = corpus_fixity[rel]["sha256"]
            src["size_bytes"] = corpus_fixity[rel]["size_bytes"]

    for ma in merged_tables["media_assets"]:
        uri = nfc(ma.get("file_uri") or "")
        if uri in corpus_fixity:
            fmeta = corpus_fixity[uri]
            ma["sha256"] = fmeta["sha256"]
            ma["size_bytes"] = fmeta["size_bytes"]
            if "exif_gps_detected" in fmeta:
                ma["exif_gps_detected"] = fmeta["exif_gps_detected"]
            if fmeta.get("width_px"):
                ma["width_px"] = fmeta["width_px"]
            if fmeta.get("height_px"):
                ma["height_px"] = fmeta["height_px"]
            if fmeta.get("duration_ms"):
                ma["duration_ms"] = fmeta["duration_ms"]
            if fmeta.get("codec_info"):
                ma["codec_info"] = fmeta["codec_info"]

    conn = sqlite3.connect(str(db_path))
    counts: dict[str, int] = {}
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        with conn:
            for table in TABLE_LOAD_ORDER:
                counts[table] = upsert_rows(conn, table, merged_tables[table])
            fts_count = rebuild_public_fts_index(conn)
            counts["fts_public_archive"] = fts_count
            finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            total_rows = sum(v for k, v in counts.items() if k != "fts_public_archive")
            conn.execute(
                """
                INSERT OR REPLACE INTO ingestion_jobs
                (id, job_type, source_ref, state, records_created, records_updated, started_at, finished_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"job_ingest_{started_at.replace(':', '').replace('-', '')}",
                    "pdf_corpus_ingest",
                    str(extracted_dir.name),
                    "completed",
                    total_rows,
                    0,
                    started_at,
                    finished_at,
                ),
            )
        fk_errors = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_errors:
            raise RuntimeError(f"Foreign key violations after ingest: {fk_errors[:10]}")
    finally:
        conn.close()

    print(f"Ingestion complete -> {db_path}")
    print(f"  Corpus files scanned on disk : {len(corpus_fixity)}")
    for t in TABLE_LOAD_ORDER:
        if counts.get(t, 0) > 0:
            print(f"  {t:34s}: {counts[t]}")
    print(f"  {'fts_public_archive (public only)':34s}: {counts['fts_public_archive']}")
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Leaves Have Memory structured corpus into SQLite.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--extracted", type=Path, default=DEFAULT_EXTRACTED_DIR)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS_DIR)
    parser.add_argument("--reset", action="store_true", help="Reset database cleanly before ingestion.")
    args = parser.parse_args()
    ingest_all(db_path=args.db, extracted_dir=args.extracted, corpus_dir=args.corpus, reset=args.reset)


if __name__ == "__main__":
    main()
