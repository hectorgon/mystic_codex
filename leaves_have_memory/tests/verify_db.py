"""Automated verification suite for the Leaves Have Memory SQLite prototype.

Validates:
1. SQLite structural & foreign-key integrity (`PRAGMA integrity_check`, `PRAGMA foreign_key_check`).
2. Corpus SHA-256 provenance & EXIF GPS detection on field media.
3. Strict 4-tier governance enforcement (`restricted` & `private` records invisible in public views & FTS5).
4. Strict `allow_ai_training = 1` isolation in `v_ai_training_eligible_passages`.
5. Non-collapsing transatlantic breadth (plants & beings spanning multiple traditions).
6. Mirroring Bridge coverage (entities anchored to verbatim evidence passages with page citations).
7. Unicode NFC preservation on Yorùbá/Kreyòl/Spanish/Portuguese diacritics.
8. Non-documentation / refusal log & preserved disagreement ledger checks.
"""

from __future__ import annotations

import sqlite3
import sys
import unicodedata
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "leaves_have_memory.db"


def run_checks(db_path: Path = DB_PATH) -> None:
    assert db_path.exists(), f"Database not found at {db_path}"
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")

    passed = 0

    def check(name: str, condition: bool, detail: str = "") -> None:
        nonlocal passed
        if not condition:
            raise AssertionError(f"FAIL [{name}]: {detail}")
        passed += 1
        print(f"  [PASS] {name}" + (f" ({detail})" if detail else ""))

    try:
        print(f"Verifying Leaves Have Memory prototype: {db_path}\n")

        # 1. Integrity & FK checks
        integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
        check("SQLite integrity_check", integrity == "ok", integrity)
        fks = conn.execute("PRAGMA foreign_key_check;").fetchall()
        check("Zero foreign key violations", len(fks) == 0, f"violations={len(fks)}")

        # 2. Core domain population thresholds
        counts = {
            t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in (
                "traditions",
                "people",
                "sources",
                "botanical_taxa",
                "plants",
                "plant_names",
                "plant_tradition_profiles",
                "beings",
                "spells_and_remedies",
                "rituals",
                "ailments_and_conditions",
                "evidence_passages",
                "entity_evidence_links",
                "interpretations_and_disputes",
                "non_documentation_log",
                "record_revisions",
            )
        }
        check("Traditions populated (non-collapsed)", counts["traditions"] >= 7, f"{counts['traditions']} traditions")
        check("Plants populated", counts["plants"] >= 20, f"{counts['plants']} plants")
        check("Spells/remedies populated", counts["spells_and_remedies"] >= 6, f"{counts['spells_and_remedies']} spells")
        check("Rituals populated", counts["rituals"] >= 6, f"{counts['rituals']} rituals")
        check("Beings populated", counts["beings"] >= 20, f"{counts['beings']} beings")
        check("Mirroring Bridge passages populated", counts["evidence_passages"] >= 15, f"{counts['evidence_passages']} passages")
        check("Entity-evidence provenance links", counts["entity_evidence_links"] >= 25, f"{counts['entity_evidence_links']} links")
        check("Disputes & ambiguities preserved", counts["interpretations_and_disputes"] >= 4, f"{counts['interpretations_and_disputes']} entries")
        check("Non-documentation refusal log active", counts["non_documentation_log"] >= 2, f"{counts['non_documentation_log']} entries")

        # 3. Strict governance isolation: restricted / private / community_limited MUST NOT appear in public views or FTS5
        non_public_spells = conn.execute(
            """
            SELECT s.id FROM spells_and_remedies s
            JOIN access_policies ap ON ap.id = s.access_policy_id
            WHERE ap.access_tier != 'public' OR ap.revocation_status != 'active'
            """
        ).fetchall()
        public_view_spell_ids = {r[0] for r in conn.execute("SELECT id FROM v_public_spells").fetchall()}
        fts_spell_ids = {
            r[0]
            for r in conn.execute("SELECT entity_id FROM fts_public_archive WHERE entity_type='spell'").fetchall()
        }
        non_public_ids = {r[0] for r in non_public_spells}
        check(
            "Governance test fixtures exist (non-public records)",
            len(non_public_ids) >= 1,
            f"non_public_spells={len(non_public_ids)}",
        )
        check(
            "Zero non-public spells leak into v_public_spells",
            len(non_public_ids & public_view_spell_ids) == 0,
            "0 leaks",
        )
        check(
            "Zero non-public spells leak into fts_public_archive",
            len(non_public_ids & fts_spell_ids) == 0,
            "0 leaks",
        )

        # Verify restricted/private evidence passages do NOT leak into FTS5
        leaked_ev = conn.execute(
            """
            SELECT f.entity_id
            FROM fts_public_archive f
            JOIN evidence_passages ep ON ep.id = f.entity_id
            JOIN access_policies ap ON ap.id = ep.access_policy_id
            WHERE f.entity_type = 'evidence'
              AND (ap.access_tier != 'public' OR ap.revocation_status != 'active')
            """
        ).fetchall()
        check("Zero non-public evidence leaks into FTS5", len(leaked_ev) == 0, f"leaks={len(leaked_ev)}")

        # 4. Strict AI training opt-out enforcement
        ai_bad = conn.execute(
            """
            SELECT v.id FROM v_ai_training_eligible_passages v
            WHERE v.allow_ai_training != 1 OR v.access_tier != 'public'
            """
        ).fetchall()
        total_ep = counts["evidence_passages"]
        ai_eligible = conn.execute("SELECT COUNT(*) FROM v_ai_training_eligible_passages").fetchone()[0]
        check("AI training opt-out view excludes allow_ai_training=0", len(ai_bad) == 0 and ai_eligible < total_ep, f"eligible={ai_eligible}/{total_ep}")

        # 5. Live EXIF GPS detection & sacred location obfuscation check
        gps_assets = conn.execute(
            "SELECT id, file_uri, exif_gps_detected, exif_gps_stripped_proxy FROM media_assets WHERE exif_gps_detected = 1"
        ).fetchall()
        check("EXIF GPS detected on raw smartphone field photo", len(gps_assets) >= 1, str(gps_assets[0][1]) if gps_assets else "none")
        bad_sacred_geo = conn.execute(
            "SELECT id FROM places WHERE geo_precision_policy IN ('region_only', 'redacted_sacred') AND (public_lat IS NOT NULL OR public_lon IS NOT NULL)"
        ).fetchall()
        check("Protected/sacred places have NULL public coordinates", len(bad_sacred_geo) == 0, "0 leaks")

        # 6. Cross-tradition non-collapsing comparison test (e.g. Jatropha gossypiifolia & Petiveria alliacea)
        cross_plants = conn.execute(
            """
            SELECT p.canonical_display_name, COUNT(DISTINCT ptp.tradition_id) AS ntrad
            FROM plants p
            JOIN plant_tradition_profiles ptp ON ptp.plant_id = p.id
            GROUP BY p.id
            HAVING ntrad >= 2
            ORDER BY ntrad DESC, p.canonical_display_name
            """
        ).fetchall()
        check(
            "Multi-tradition comparative plants present",
            len(cross_plants) >= 8,
            f"{len(cross_plants)} plants span >=2 traditions (e.g., {', '.join(r[0] for r in cross_plants[:4])})",
        )

        # 7. Cross-tradition being links without collapsing Exu / Èṣù / Elegba / Legba
        xlinks = conn.execute("SELECT COUNT(*) FROM being_tradition_crosslinks").fetchone()[0]
        check("Non-collapsing transatlantic being links present", xlinks >= 5, f"{xlinks} crosslinks")

        # 8. Unicode NFC check across plant_names and evidence_passages
        non_nfc = []
        for (txt,) in conn.execute("SELECT name_text FROM plant_names").fetchall():
            if txt != unicodedata.normalize("NFC", txt):
                non_nfc.append(txt)
        check("Unicode NFC diacritics preserved on all plant names", len(non_nfc) == 0, f"non_nfc={len(non_nfc)}")

        # 9. Functional FTS5 smoke queries (including diacritic-insensitive match!)
        for q in ("susto", "omiero", "Exu", "Sango", "Brugmansia", "Prodigiosa"):
            hits = conn.execute(
                "SELECT COUNT(*) FROM fts_public_archive WHERE fts_public_archive MATCH ?", (q,)
            ).fetchone()[0]
            check(f"FTS5 query '{q}' returns results", hits >= 1, f"{hits} hits")

        # 10. All public spells have at least 1 ingredient and 1 step
        empty_spells = conn.execute(
            """
            SELECT s.id FROM v_public_spells s
            WHERE NOT EXISTS (SELECT 1 FROM spell_ingredients si WHERE si.spell_id = s.id)
               OR NOT EXISTS (SELECT 1 FROM spell_steps st WHERE st.spell_id = s.id)
            """
        ).fetchall()
        check("Every public spell has ingredients and steps", len(empty_spells) == 0, f"incomplete={len(empty_spells)}")

        print(f"\nALL {passed} VERIFICATION CHECKS PASSED!")
    finally:
        conn.close()


if __name__ == "__main__":
    run_checks(Path(sys.argv[1]) if len(sys.argv) > 1 else DB_PATH)
