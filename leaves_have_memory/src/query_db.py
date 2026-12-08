"""CLI explorer and access-tier query simulator for Leaves Have Memory.

Examples:
    python src/query_db.py stats
    python src/query_db.py search "susto"
    python src/query_db.py search "omiero" --role public
    python src/query_db.py plant "Jatropha gossypiifolia"
    python src/query_db.py plant "Prodigiosa"
    python src/query_db.py being "Exu"
    python src/query_db.py spell "Anima Sola"
    python src/query_db.py ritual "Bóveda"
    python src/query_db.py ai-export
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from init_db import DEFAULT_DB

# Ensure UTF-8 printing on Windows terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def allowed_tiers(role: str) -> tuple[str, ...]:
    if role == "public":
        return ("public",)
    if role == "community":
        return ("public", "community_limited")
    if role == "researcher":
        return ("public", "community_limited")
    if role == "steward":
        return ("public", "community_limited", "private", "restricted")
    raise ValueError(f"Unknown role: {role}")


def tier_filter_sql(role: str, alias: str = "ap") -> tuple[str, list[str]]:
    tiers = allowed_tiers(role)
    placeholders = ",".join("?" for _ in tiers)
    if role == "steward":
        return f"{alias}.access_tier IN ({placeholders})", list(tiers)
    return f"{alias}.access_tier IN ({placeholders}) AND {alias}.revocation_status = 'active'", list(tiers)


def cmd_stats(conn: sqlite3.Connection) -> None:
    print("=== Leaves Have Memory — Prototype Database Statistics ===\n")
    core_tables = [
        ("traditions", "Traditions (non-collapsed)"),
        ("communities_houses", "Communities / Houses / Partner Institutions"),
        ("people", "Contributors, Elders & Authors"),
        ("places", "Places & Landscapes"),
        ("sources", "Registered Corpus Sources"),
        ("media_assets", "Media Assets (PDF/DOCX/Pages/AV/Photo)"),
        ("botanical_taxa", "Canonical Botanical Taxa"),
        ("botanical_synonyms", "Taxonomic Synonyms & Source Variants"),
        ("plants", "Ethnobotanical Plant Profiles"),
        ("plant_names", "Multilingual & Ritual Plant Names"),
        ("plant_tradition_profiles", "Tradition-Scoped Materia Medica / Àṣẹ Profiles"),
        ("plant_substitutions", "Diasporic & Ecological Substitutions"),
        ("materia", "Non-Plant Materia"),
        ("beings", "Beings (Orisha, Vodun, Lwa, Spirits, Ancestors)"),
        ("being_names_and_paths", "Being Names, Paths & Qualities"),
        ("being_tradition_crosslinks", "Non-Collapsing Transatlantic Being Links"),
        ("being_plant_associations", "Being <-> Plant Ownership & Taboos"),
        ("ailments_and_conditions", "Cultural Ailments & Spiritual Conditions"),
        ("spells_and_remedies", "Spells, Recipes, Oils, Baths & Medicinas"),
        ("spell_ingredients", "Structured Spell Ingredients"),
        ("spell_steps", "Structured Spell Steps"),
        ("rituals", "Rituals, Ceremonies & Divination Rites"),
        ("ritual_phases", "Structured Ritual Phases"),
        ("ritual_correspondences", "Ritual Correspondences & Omens"),
        ("spell_prayers_and_incantations", "Verbatim Prayers, Ofọ̀ & Plant Petitions"),
        ("evidence_passages", "Mirroring Bridge Verbatim Passages"),
        ("entity_evidence_links", "Entity <-> Evidence Provenance Links"),
        ("interpretations_and_disputes", "Preserved Disagreements & Ambiguities"),
        ("non_documentation_log", "Refusal / Non-Documentation Log Entries"),
        ("record_revisions", "Append-Only Revision Ledger Entries"),
    ]
    for tbl, label in core_tables:
        cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        print(f"  {label:52s}: {cnt:>4}")

    print("\n--- Access Policy Breakdown ---")
    for tier, rev, cnt in conn.execute(
        "SELECT access_tier, revocation_status, COUNT(*) FROM access_policies GROUP BY 1, 2 ORDER BY 1"
    ).fetchall():
        print(f"  tier={tier:18s} status={rev:12s} : {cnt}")

    print("\n--- Botanical Safety Classes ---")
    for sc, cnt in conn.execute(
        "SELECT safety_class, COUNT(*) FROM botanical_taxa GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall():
        print(f"  {sc:38s}: {cnt}")


def cmd_search(conn: sqlite3.Connection, query: str, role: str, limit: int) -> None:
    print(f"=== Search: '{query}' (role={role}) ===\n")
    # Public FTS5 partition
    rows = conn.execute(
        """
        SELECT entity_type, entity_id, tradition_name, title,
               snippet(fts_public_archive, 5, '[', ']', '...', 18) AS snip
        FROM fts_public_archive
        WHERE fts_public_archive MATCH ?
        ORDER BY bm25(fts_public_archive)
        LIMIT ?
        """,
        (query, limit),
    ).fetchall()
    if not rows:
        print("  No public FTS matches.")
    for etype, eid, trad, title, snip in rows:
        print(f"  [{etype:8s}] {title} ({trad}) -> id={eid}")
        print(f"             {snip}\n")

    if role == "steward":
        like_q = f"%{query}%"
        restricted_hits = conn.execute(
            """
            SELECT 'spell' AS etype, s.id, s.title, ap.access_tier
            FROM spells_and_remedies s
            JOIN access_policies ap ON ap.id = s.access_policy_id
            WHERE ap.access_tier != 'public' AND (s.title LIKE ? OR s.purpose_summary LIKE ?)
            UNION ALL
            SELECT 'ritual', r.id, r.title, ap.access_tier
            FROM rituals r
            JOIN access_policies ap ON ap.id = r.access_policy_id
            WHERE ap.access_tier != 'public' AND (r.title LIKE ? OR r.purpose_summary LIKE ?)
            UNION ALL
            SELECT 'evidence', ep.id, substr(ep.verbatim_quote, 1, 60), ap.access_tier
            FROM evidence_passages ep
            JOIN access_policies ap ON ap.id = ep.access_policy_id
            WHERE ap.access_tier != 'public' AND ep.verbatim_quote LIKE ?
            """,
            (like_q, like_q, like_q, like_q, like_q),
        ).fetchall()
        if restricted_hits:
            print("--- Steward-Only Non-Public Matches ---")
            for etype, eid, title, tier in restricted_hits:
                print(f"  [{tier.upper()} | {etype}] {title} (id={eid})")


def cmd_plant(conn: sqlite3.Connection, term: str, role: str) -> None:
    tfilt, tparams = tier_filter_sql(role, "ap")
    like = f"%{term}%"
    matches = conn.execute(
        f"""
        SELECT DISTINCT p.id, p.canonical_display_name, bt.scientific_name, bt.family,
               bt.conservation_status, bt.safety_class, bt.toxicity_and_safety_note,
               p.taxonomic_ambiguity_flag, p.general_safety_warning, ap.access_tier
        FROM plants p
        LEFT JOIN botanical_taxa bt ON bt.id = p.primary_taxon_id
        JOIN access_policies ap ON ap.id = p.access_policy_id
        LEFT JOIN plant_names pn ON pn.plant_id = p.id
        LEFT JOIN botanical_synonyms bs ON bs.taxon_id = bt.id
        WHERE ({tfilt})
          AND (p.id = ? OR p.canonical_display_name LIKE ? OR bt.scientific_name LIKE ?
               OR pn.name_text LIKE ? OR bs.synonym_name LIKE ?)
        ORDER BY p.canonical_display_name
        """,
        (*tparams, term, like, like, like, like),
    ).fetchall()
    if not matches:
        print(f"No accessible plants matching '{term}' for role='{role}'.")
        return

    for row in matches:
        pid, cname, sci, fam, cons, safety, tox, ambig, warn, tier = row
        print("=" * 78)
        print(f"PLANT: {cname}  |  Scientific: {sci or 'Unresolved'} ({fam or 'Unknown family'})")
        print(f"ID: {pid}  |  Tier: {tier}  |  Safety: {safety}  |  Conservation: {cons}  |  Ambiguous complex: {bool(ambig)}")
        if tox or warn:
            safety_msg = tox if (tox and (not warn or tox == warn)) else (f"{tox} {warn}".strip() if tox else warn)
            print(f"SAFETY / TOXICITY: {safety_msg}")

        # Taxon mappings
        tmaps = conn.execute(
            """
            SELECT bt.scientific_name, ptm.region_context, ptm.determination_confidence, ptm.notes
            FROM plant_taxon_mappings ptm
            JOIN botanical_taxa bt ON bt.id = ptm.taxon_id
            WHERE ptm.plant_id = ?
            """,
            (pid,),
        ).fetchall()
        if tmaps:
            print("\nTaxonomic Mappings:")
            for sname, reg, conf, notes in tmaps:
                print(f"  - {sname} [{reg or 'general'}] confidence={conf} {f'({notes})' if notes else ''}")

        # Multilingual Names
        pnames = conn.execute(
            """
            SELECT name_text, language_iso639_3, region, name_register, literal_translation_en, do_not_translate
            FROM plant_names WHERE plant_id = ? ORDER BY language_iso639_3, name_text
            """,
            (pid,),
        ).fetchall()
        if pnames:
            print("\nMultilingual & Ritual Names:")
            for nt, lang, reg, regis, lit, dnt in pnames:
                extra = []
                if reg:
                    extra.append(reg)
                if regis != "common":
                    extra.append(regis)
                if lit:
                    extra.append(f"lit. '{lit}'")
                if dnt:
                    extra.append("DO_NOT_TRANSLATE")
                print(f"  - {nt} ({lang}) {'[' + ', '.join(extra) + ']' if extra else ''}")

        # Per-Tradition Profiles (non-collapsed!)
        profs = conn.execute(
            f"""
            SELECT t.name, ptp.region_context, ptp.materia_medica_summary, ptp.materia_ase_summary,
                   ptp.energetic_quality, ptp.omiero_status, ptp.taboos_eewo, ptp.odu_ifa_correlates, src.title
            FROM plant_tradition_profiles ptp
            JOIN traditions t ON t.id = ptp.tradition_id
            JOIN access_policies ap ON ap.id = ptp.access_policy_id
            LEFT JOIN sources src ON src.id = ptp.source_id
            WHERE ptp.plant_id = ? AND ({tfilt})
            """,
            (pid, *tparams),
        ).fetchall()
        if profs:
            print("\nTradition-Specific Profiles (Materia Medica & Materia Àṣẹ):")
            for tname, reg, mm, ma, eq, om, tab, odu, stitle in profs:
                print(f"  * {tname} ({reg or 'general'}) [Source: {stitle}]")
                if mm:
                    print(f"      Materia Medica : {mm}")
                if ma:
                    print(f"      Materia Àṣẹ    : {ma}")
                if eq or om != "not_applicable":
                    print(f"      Quality/Omiero : quality={eq or 'n/a'} | omiero={om}")
                if tab:
                    print(f"      Taboos (Èèwọ̀) : {tab}")
                if odu:
                    print(f"      Odù Ifá        : {odu}")

        # Beings associated
        beings = conn.execute(
            f"""
            SELECT b.canonical_name, t.name, bpa.association_type, bpa.notes
            FROM being_plant_associations bpa
            JOIN beings b ON b.id = bpa.being_id
            JOIN traditions t ON t.id = bpa.tradition_id
            JOIN access_policies ap ON ap.id = bpa.access_policy_id
            WHERE bpa.plant_id = ? AND ({tfilt})
            """,
            (pid, *tparams),
        ).fetchall()
        if beings:
            print("\nAssociated Beings & Taboos:")
            for bname, tname, atype, notes in beings:
                print(f"  - {bname} ({tname}): {atype} {f'— {notes}' if notes else ''}")

        # Spells using this plant
        spells = conn.execute(
            f"""
            SELECT DISTINCT s.id, s.title, s.category, si.preparation_form, si.quantity_text
            FROM spell_ingredients si
            JOIN spells_and_remedies s ON s.id = si.spell_id
            JOIN access_policies ap ON ap.id = s.access_policy_id
            WHERE si.plant_id = ? AND ({tfilt})
            """,
            (pid, *tparams),
        ).fetchall()
        if spells:
            print("\nUsed in Spells & Remedies:")
            for sid, stitle, cat, form, qty in spells:
                print(f"  - {stitle} [{cat}] ({form or 'herb'}, {qty or 'as specified'}) [id={sid}]")

        # Mirroring Bridge Evidence
        evs = conn.execute(
            f"""
            SELECT src.title, ep.page_start, ep.page_end, ep.verbatim_quote
            FROM entity_evidence_links eel
            JOIN evidence_passages ep ON ep.id = eel.evidence_passage_id
            JOIN sources src ON src.id = ep.source_id
            JOIN access_policies ap ON ap.id = ep.access_policy_id
            WHERE eel.entity_type IN ('plant', 'plant_tradition_profile')
              AND eel.entity_id = ? AND ({tfilt})
            """,
            (pid, *tparams),
        ).fetchall()
        if evs:
            print("\nMirroring Bridge Citations:")
            for stitle, p1, p2, quote in evs:
                pages = f"pp. {p1}-{p2}" if p2 and p2 != p1 else (f"p. {p1}" if p1 else "unpaged")
                print(f'  > "{quote}" — {stitle} ({pages})')
        print()


def cmd_being(conn: sqlite3.Connection, term: str, role: str) -> None:
    tfilt, tparams = tier_filter_sql(role, "ap")
    like = f"%{term}%"
    rows = conn.execute(
        f"""
        SELECT DISTINCT b.id, b.canonical_name, t.name, b.being_category, b.domains_and_attributes,
               b.colors_and_numbers, b.sacred_days, b.offerings_summary, b.taboos_summary, b.historical_notes
        FROM beings b
        JOIN traditions t ON t.id = b.tradition_id
        JOIN access_policies ap ON ap.id = b.access_policy_id
        LEFT JOIN being_names_and_paths bnp ON bnp.being_id = b.id
        WHERE ({tfilt})
          AND (b.id = ? OR b.canonical_name LIKE ? OR bnp.name_or_path LIKE ?)
        ORDER BY b.canonical_name
        """,
        (*tparams, term, like, like),
    ).fetchall()
    if not rows:
        print(f"No accessible beings matching '{term}' for role='{role}'.")
        return
    for bid, cname, tname, cat, dom, col, days, off, tab, hist in rows:
        print("=" * 78)
        print(f"BEING: {cname}  |  Tradition: {tname}  |  Category: {cat}  (id={bid})")
        print(f"Domains   : {dom}")
        if col:
            print(f"Colors/#  : {col}")
        if days:
            print(f"Days      : {days}")
        if off:
            print(f"Offerings : {off}")
        if tab:
            print(f"Taboos    : {tab}")
        if hist:
            print(f"History   : {hist}")

        paths = conn.execute(
            "SELECT name_or_path, entry_kind, description FROM being_names_and_paths WHERE being_id = ?",
            (bid,),
        ).fetchall()
        if paths:
            print("\nNames, Paths & Qualities:")
            for np, ek, desc in paths:
                print(f"  - {np} [{ek}] {f'— {desc}' if desc else ''}")

        xlinks = conn.execute(
            """
            SELECT b2.canonical_name, t2.name, x.relationship_type, x.explanation
            FROM being_tradition_crosslinks x
            JOIN beings b2 ON b2.id = CASE WHEN x.being_id_a = ? THEN x.being_id_b ELSE x.being_id_a END
            JOIN traditions t2 ON t2.id = b2.tradition_id
            WHERE x.being_id_a = ? OR x.being_id_b = ?
            """,
            (bid, bid, bid),
        ).fetchall()
        if xlinks:
            print("\nNon-Collapsing Cross-Tradition Links:")
            for b2, t2, rtype, expl in xlinks:
                print(f"  - <-> {b2} ({t2}) [{rtype}]: {expl}")

        plants = conn.execute(
            f"""
            SELECT p.canonical_display_name, bt.scientific_name, bpa.association_type, bpa.notes
            FROM being_plant_associations bpa
            JOIN plants p ON p.id = bpa.plant_id
            LEFT JOIN botanical_taxa bt ON bt.id = p.primary_taxon_id
            JOIN access_policies ap ON ap.id = bpa.access_policy_id
            WHERE bpa.being_id = ? AND ({tfilt})
            ORDER BY bpa.association_type, p.canonical_display_name
            """,
            (bid, *tparams),
        ).fetchall()
        if plants:
            print(f"\nAssociated Plants ({len(plants)}):")
            for pname, sci, atype, notes in plants:
                print(f"  - {pname} ({sci or 'n/a'}) [{atype}] {f'— {notes}' if notes else ''}")
        print()


def cmd_spell(conn: sqlite3.Connection, term: str, role: str) -> None:
    tfilt, tparams = tier_filter_sql(role, "ap")
    like = f"%{term}%"
    rows = conn.execute(
        f"""
        SELECT s.id, s.title, s.category, t.name, s.region_context, s.purpose_summary,
               s.preparation_overview, s.maceration_or_timing, s.disposal_protocol,
               s.safety_and_taboo_notes, s.odu_ifa_correlate, src.title, ap.access_tier
        FROM spells_and_remedies s
        JOIN traditions t ON t.id = s.tradition_id
        JOIN sources src ON src.id = s.source_id
        JOIN access_policies ap ON ap.id = s.access_policy_id
        WHERE ({tfilt}) AND (s.id = ? OR s.title LIKE ? OR s.purpose_summary LIKE ?)
        ORDER BY s.title
        """,
        (*tparams, term, like, like),
    ).fetchall()
    if not rows:
        print(f"No accessible spells matching '{term}' for role='{role}'.")
        return
    for sid, title, cat, trad, reg, purp, prep, timing, disp, safety, odu, stitle, tier in rows:
        print("=" * 78)
        print(f"SPELL / REMEDY: {title}  [{cat}]  (id={sid}, tier={tier})")
        print(f"Tradition : {trad} ({reg or 'general'})  |  Source: {stitle}")
        print(f"Purpose   : {purp}")
        print(f"Overview  : {prep}")
        if timing:
            print(f"Timing    : {timing}")
        if disp:
            print(f"Disposal  : {disp}")
        if safety:
            print(f"Safety    : {safety}")
        if odu:
            print(f"Odù Ifá   : {odu}")

        ings = conn.execute(
            """
            SELECT si.ingredient_order, si.free_text_name, si.quantity_text, si.preparation_form,
                   si.ingredient_role, bt.scientific_name
            FROM spell_ingredients si
            LEFT JOIN plants p ON p.id = si.plant_id
            LEFT JOIN botanical_taxa bt ON bt.id = p.primary_taxon_id
            WHERE si.spell_id = ?
            ORDER BY si.ingredient_order
            """,
            (sid,),
        ).fetchall()
        if ings:
            print("\nIngredients:")
            for idx, fname, qty, form, irole, sci in ings:
                sci_tag = f" ({sci})" if sci else ""
                print(f"  {idx:>2}. {fname}{sci_tag} — {qty or 'as needed'} [{form or 'standard'}{f', {irole}' if irole else ''}]")

        steps = conn.execute(
            "SELECT step_number, phase_label, instruction FROM spell_steps WHERE spell_id = ? ORDER BY step_number",
            (sid,),
        ).fetchall()
        if steps:
            print("\nSteps:")
            for sn, ph, inst in steps:
                print(f"  {sn:>2}. [{ph or 'Step'}] {inst}")

        prayers = conn.execute(
            f"""
            SELECT sp.title, sp.genre, sp.original_language, sp.original_text, sp.translation_en
            FROM spell_prayers_and_incantations sp
            JOIN access_policies ap ON ap.id = sp.access_policy_id
            WHERE sp.spell_id = ? AND ({tfilt})
            """,
            (sid, *tparams),
        ).fetchall()
        if prayers:
            print("\nPrayers / Incantations:")
            for pt, pg, lang, otxt, tr in prayers:
                print(f"  * {pt} ({pg}, {lang}): \"{otxt}\"")
                if tr:
                    print(f"    Translation: \"{tr}\"")
        print()


def cmd_ritual(conn: sqlite3.Connection, term: str, role: str) -> None:
    tfilt, tparams = tier_filter_sql(role, "ap")
    like = f"%{term}%"
    rows = conn.execute(
        f"""
        SELECT r.id, r.title, r.ritual_category, t.name, r.purpose_summary, r.procedure_summary,
               r.timing_correspondences, r.spatial_and_disposal, r.safety_and_taboos, src.title, ap.access_tier
        FROM rituals r
        JOIN traditions t ON t.id = r.tradition_id
        JOIN sources src ON src.id = r.source_id
        JOIN access_policies ap ON ap.id = r.access_policy_id
        WHERE ({tfilt}) AND (r.id = ? OR r.title LIKE ? OR r.purpose_summary LIKE ?)
        ORDER BY r.title
        """,
        (*tparams, term, like, like),
    ).fetchall()
    if not rows:
        print(f"No accessible rituals matching '{term}' for role='{role}'.")
        return
    for rid, title, cat, trad, purp, proc, tim, disp, safe, stitle, tier in rows:
        print("=" * 78)
        print(f"RITUAL: {title}  [{cat}]  (id={rid}, tier={tier})")
        print(f"Tradition : {trad}  |  Source: {stitle}")
        print(f"Purpose   : {purp}")
        print(f"Procedure : {proc}")
        if tim:
            print(f"Timing    : {tim}")
        if disp:
            print(f"Disposal  : {disp}")
        if safe:
            print(f"Taboos    : {safe}")
        phases = conn.execute(
            "SELECT phase_order, phase_name, description FROM ritual_phases WHERE ritual_id = ? ORDER BY phase_order",
            (rid,),
        ).fetchall()
        if phases:
            print("\nPhases:")
            for po, pn, desc in phases:
                print(f"  {po}. {pn}: {desc}")
        corrs = conn.execute(
            "SELECT correspondence_type, key_label, meaning_and_rule FROM ritual_correspondences WHERE ritual_id = ?",
            (rid,),
        ).fetchall()
        if corrs:
            print("\nCorrespondences:")
            for ct, kl, mr in corrs:
                print(f"  - [{ct}] {kl}: {mr}")
        print()


def cmd_ai_export(conn: sqlite3.Connection) -> None:
    rows = conn.execute("SELECT id, source_id, language_iso639_3, verbatim_quote FROM v_ai_training_eligible_passages").fetchall()
    total_ep = conn.execute("SELECT COUNT(*) FROM evidence_passages").fetchone()[0]
    print(f"=== AI Training Opt-In Export Gate ===")
    print(f"Total evidence passages in DB             : {total_ep}")
    print(f"Passages with allow_ai_training = 1 (opt-in): {len(rows)}")
    print(f"Protected passages excluded from training : {total_ep - len(rows)}")
    for eid, sid, lang, q in rows[:5]:
        print(f"  - {eid} ({sid}, {lang}): {q[:100]}...")


def main() -> None:
    parser = argparse.ArgumentParser(description="Query Leaves Have Memory SQLite prototype.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("stats")
    p_s = sub.add_parser("search")
    p_s.add_argument("query")
    p_s.add_argument("--role", default="public", choices=["public", "community", "researcher", "steward"])
    p_s.add_argument("--limit", type=int, default=15)

    for cname in ("plant", "being", "spell", "ritual"):
        pc = sub.add_parser(cname)
        pc.add_argument("term")
        pc.add_argument("--role", default="public", choices=["public", "community", "researcher", "steward"])

    sub.add_parser("ai-export")

    args = parser.parse_args()
    conn = sqlite3.connect(str(args.db))
    try:
        if args.cmd == "stats":
            cmd_stats(conn)
        elif args.cmd == "search":
            cmd_search(conn, args.query, args.role, args.limit)
        elif args.cmd == "plant":
            cmd_plant(conn, args.term, args.role)
        elif args.cmd == "being":
            cmd_being(conn, args.term, args.role)
        elif args.cmd == "spell":
            cmd_spell(conn, args.term, args.role)
        elif args.cmd == "ritual":
            cmd_ritual(conn, args.term, args.role)
        elif args.cmd == "ai-export":
            cmd_ai_export(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
