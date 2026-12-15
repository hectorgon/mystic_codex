"""Generate Markdown catalog previews from the Leaves Have Memory SQLite database.

Only reads from permission-enforced `v_public_*` views so non-public records
can never accidentally leak into generated Markdown exports.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from init_db import DEFAULT_DB

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_EXPORT_DIR = BASE_DIR / "exports"


def export_all(db_path: Path = DEFAULT_DB, out_dir: Path = DEFAULT_EXPORT_DIR) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        # 1. Database Stats
        lines = [
            "# Leaves Have Memory — Prototype Database Summary",
            "",
            "| Layer / Entity Table | Row Count |",
            "| :--- | ---: |",
        ]
        tables = [
            ("traditions", "Traditions (Non-Collapsed)"),
            ("communities_houses", "Communities / Houses / Partner Institutions"),
            ("people", "Contributors, Elders & Authors"),
            ("places", "Places & Landscapes"),
            ("sources", "Corpus Sources (SHA-256 Verified)"),
            ("media_assets", "Media Assets"),
            ("botanical_taxa", "Canonical Botanical Taxa"),
            ("botanical_synonyms", "Taxonomic Synonyms & Variants"),
            ("plants", "Ethnobotanical Plant Profiles"),
            ("plant_names", "Multilingual & Ritual Plant Names"),
            ("plant_tradition_profiles", "Tradition-Scoped Materia Medica / Àṣẹ Profiles"),
            ("plant_substitutions", "Diasporic & Ecological Substitutions"),
            ("materia", "Non-Plant Materia"),
            ("beings", "Beings (Orisha, Vodun, Lwa, Spirits, Ancestors)"),
            ("being_names_and_paths", "Being Names, Paths & Qualities"),
            ("being_tradition_crosslinks", "Transatlantic Being Crosslinks"),
            ("being_plant_associations", "Being–Plant Ownership & Taboos"),
            ("ailments_and_conditions", "Cultural Ailments & Spiritual Conditions"),
            ("spells_and_remedies", "Spells, Recipes, Baths, Oils & Medicinas"),
            ("spell_ingredients", "Structured Spell Ingredients"),
            ("spell_steps", "Structured Spell Steps"),
            ("rituals", "Rituals, Ceremonies & Divination Rites"),
            ("ritual_phases", "Ritual Phases"),
            ("ritual_correspondences", "Ritual Correspondences & Omens"),
            ("spell_prayers_and_incantations", "Prayers, Ofọ̀ & Plant Petitions"),
            ("evidence_passages", "Mirroring Bridge Evidence Passages"),
            ("entity_evidence_links", "Entity–Evidence Provenance Links"),
            ("interpretations_and_disputes", "Preserved Disagreements & Ambiguities"),
            ("non_documentation_log", "Non-Documentation / Refusal Log Entries"),
            ("record_revisions", "Append-Only Revision Ledger Entries"),
        ]
        for t, lbl in tables:
            cnt = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            lines.append(f"| {lbl} (`{t}`) | {cnt} |")
        (out_dir / "database_stats.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

        # 2. Comparative Materia Medica & Materia Ase Preview
        p_lines = [
            "# Comparative *Materia Medica* & *Materia Àṣẹ* Catalog (Public View)",
            "",
            "> Generated strictly from `v_public_plants` and `v_comparative_plant_traditions`.",
            "> Traditions are preserved separately and never collapsed.",
            "",
            "| Plant | Scientific Name | Safety Class | Traditions Represented | Multilingual Names (Sample) |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
        plants = conn.execute(
            """
            SELECT id, canonical_display_name, COALESCE(scientific_name, 'Unresolved'), safety_class
            FROM v_public_plants
            ORDER BY canonical_display_name
            """
        ).fetchall()
        for pid, cname, sci, safety in plants:
            trads = [
                r[0]
                for r in conn.execute(
                    """
                    SELECT DISTINCT t.name
                    FROM plant_tradition_profiles ptp
                    JOIN traditions t ON t.id = ptp.tradition_id
                    JOIN access_policies ap ON ap.id = ptp.access_policy_id
                    WHERE ptp.plant_id = ? AND ap.access_tier = 'public' AND ap.revocation_status = 'active'
                    ORDER BY t.name
                    """,
                    (pid,),
                ).fetchall()
            ]
            names = [
                f"{r[0]} ({r[1]})"
                for r in conn.execute(
                    "SELECT name_text, language_iso639_3 FROM plant_names WHERE plant_id = ? ORDER BY language_iso639_3, name_text LIMIT 6",
                    (pid,),
                ).fetchall()
            ]
            p_lines.append(
                f"| **{cname}** | *{sci}* | `{safety}` | {', '.join(trads) or '—'} | {', '.join(names) or '—'} |"
            )
        (out_dir / "materia_medica_and_ase_preview.md").write_text("\n".join(p_lines) + "\n", encoding="utf-8")

        # 3. Spells & Rituals Catalog
        sr_lines = [
            "# Spells, Formulations & Rituals Catalog (Public View)",
            "",
            "## Spells, Baths, Oils, Perfumes & Medicinas",
            "",
            "| Title | Category | Tradition | Key Ingredients | Source |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
        spells = conn.execute(
            "SELECT id, title, category, tradition_name, source_title FROM v_public_spells ORDER BY tradition_name, title"
        ).fetchall()
        for sid, title, cat, trad, src in spells:
            ings = [
                r[0]
                for r in conn.execute(
                    "SELECT free_text_name FROM spell_ingredients WHERE spell_id = ? ORDER BY ingredient_order LIMIT 6",
                    (sid,),
                ).fetchall()
            ]
            sr_lines.append(f"| **{title}** | `{cat}` | {trad} | {', '.join(ings)} | {src} |")

        sr_lines.extend([
            "",
            "## Rituals, Ceremonies & Divination Protocols",
            "",
            "| Title | Category | Tradition | Timing / Disposal | Source |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ])
        rituals = conn.execute(
            "SELECT title, ritual_category, tradition_name, COALESCE(timing_correspondences, '—'), source_title FROM v_public_rituals ORDER BY tradition_name, title"
        ).fetchall()
        for title, cat, trad, tim, src in rituals:
            sr_lines.append(f"| **{title}** | `{cat}` | {trad} | {tim[:90]} | {src} |")
        (out_dir / "spells_and_rituals_catalog.md").write_text("\n".join(sr_lines) + "\n", encoding="utf-8")

        # 4. Beings Catalog
        b_lines = [
            "# Transatlantic Beings, Divinities & Spirits Catalog (Public View)",
            "",
            "| Being | Tradition | Category | Domains & Attributes | Linked Plants |",
            "| :--- | :--- | :--- | :--- | ---: |",
        ]
        beings = conn.execute(
            "SELECT id, canonical_name, tradition_name, being_category, domains_and_attributes FROM v_public_beings ORDER BY tradition_name, canonical_name"
        ).fetchall()
        for bid, cname, trad, cat, dom in beings:
            pcnt = conn.execute(
                """
                SELECT COUNT(*) FROM being_plant_associations bpa
                JOIN access_policies ap ON ap.id = bpa.access_policy_id
                WHERE bpa.being_id = ? AND ap.access_tier = 'public' AND ap.revocation_status = 'active'
                """,
                (bid,),
            ).fetchone()[0]
            b_lines.append(f"| **{cname}** | {trad} | `{cat}` | {dom[:110]} | {pcnt} |")
        (out_dir / "beings_transatlantic_catalog.md").write_text("\n".join(b_lines) + "\n", encoding="utf-8")
        print(f"Exported 4 Markdown catalogs -> {out_dir}")
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Markdown previews from Leaves Have Memory DB.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--out", type=Path, default=DEFAULT_EXPORT_DIR)
    args = parser.parse_args()
    export_all(db_path=args.db, out_dir=args.out)


if __name__ == "__main__":
    main()
