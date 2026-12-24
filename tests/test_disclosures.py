"""Financial Disclosure Statements (an outside record the user downloaded from the DCA FDS search): names are stored as
printed and masked in the column reports print, organisation names are matched without filler words, and the agent's read-only queries name
commissioners only."""
import re
import sqlite3

import boc_agent
import boc_db
import boc_disclosures
from boc_disclosures import SCHEMA, Row, Statement, mask, store_file, strip_names, whose
from report_boc import member_name_forms, org_keys


def _statement() -> Statement:
    return Statement("123456", 2026, "2026-04-30", "Jane", "Q", "Doe", "", spouse=("John", "Doe"))


def test_people_named_on_a_statement_are_masked_and_businesses_kept():
    st = _statement()
    assert mask("Jane Doe", st, set()) == "[filer's own name]"
    assert mask("John Doe", st, set()) == "[spouse's name]"
    assert mask("Dr. Robert Smith", st, set()) == "[private individual]"
    assert mask("Mary Ellen Smith", st, {"MARY"}) == "[private individual]"      # a given name from the ELEC list
    # a business, even one with 'and' or a family name in it, is kept as printed
    assert mask("Newark Pool Co. DBA Nutley Pool and Spa", st, set()) == "Newark Pool Co. DBA Nutley Pool and Spa"
    assert mask("Petracco and Sons Deli", st, set()) == "Petracco and Sons Deli"
    # an entry that combines several things is checked part by part
    assert mask("Jane Doe/Garb Productions/Self-Employed", st, set()) == (
        "[filer's own name]/Garb Productions/Self-Employed")


def test_whose_column_keeps_only_the_answer():
    assert whose({"whose": "Spouse"}) == "Spouse"
    assert whose({"whose": "", "dependent": "x"}) == "Dependent"
    assert whose({"whose": "Robert"}) == ""          # a name that ran into the column is not kept


def test_organisation_keys_ignore_filler_punctuation_and_trading_names():
    assert org_keys("Bruno & Ferraro LLP") == org_keys("BRUNO AND FERRARO ESQUIRES") == {"BRUNOFERRARO"}
    assert org_keys("Newark Pool Co. DBA Nutley Pool and Spa") == {"NEWARKPOOL", "NUTLEYPOOLSPA"}
    assert org_keys("NEWARK POOLS LLC") == {"NEWARKPOOL"}
    assert org_keys("O'TOOLE SCRIVO") == org_keys("OTOOLE SCRIVO LLC") == {"OTOOLESCRIVO"}
    assert org_keys("Artistic Fence Co.") == org_keys("ARTISTIC FENCE COMPANY")


def test_bill_list_forms_of_a_members_name():
    assert {"MAURO TUCCI", "MAURO G TUCCI"} <= member_name_forms("Mauro G. Tucci")
    assert "TOM EVANS" in member_name_forms("Thomas J. Evans")
    assert {"JOHN KELLY", "JOHN KELLY III"} <= member_name_forms("John V. Kelly, III")
    assert not any(f.startswith("DR ") for f in member_name_forms("Joseph P. Scarpelli"))


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO disclosure_statements VALUES (?,?,?,?,?,?,?,?,?,?,?)", [
        ("100", 2026, "2026-04-30", "2026-04-29", "Ann B Commissioner", "TUCCI", "f.pdf", "x", 1, 2, "Pat Commissioner"),
        ("200", 2026, "2026-04-30", "2026-04-29", "Private Q Person", None, "f.pdf", "x", 3, 4, "")])
    conn.executemany("INSERT INTO disclosure_positions VALUES (?,?,?,?,?,?,?)", [
        ("100", 1, "Nutley Township - County of Essex", "Township of Nutley", "Commissioner", "", 1),
        ("200", 1, "Nutley Township - County of Essex", "Zoning Board of Adjustment", "Member", "", 3)])
    conn.executemany("INSERT INTO disclosure_items VALUES (?,?,?,?,?,?,?,?,?)", [
        ("100", "D", 1, "Example Pool Co.", "Self", "", 0, 2, "Example Pool Co."),
        ("200", "A", 1, "Example Fence Co.", "Self", "", 0, 4, "Example Fence Co.")])
    return conn


def test_agent_disclosure_queries_cover_commissioners_and_other_filers():
    conn = _db()
    named = boc_agent.disclosure_sql("What business interests did Tucci disclose?", ["TUCCI"], [])
    assert named
    for sql, params in named:
        rows = conn.execute(sql, params).fetchall()
        assert rows and all(r[0] == "TUCCI" for r in rows)    # only the named commissioner's statement
        assert "outside record" in sql
    items = conn.execute(*named[0]).fetchall()
    assert [(r[3], r[5]) for r in items] == [("D", "Example Pool Co.")]
    unnamed = boc_agent.disclosure_sql("Who filed financial disclosure statements in 2026?", [], ["2026"])
    commissioners, others = (conn.execute(s, p).fetchall() for s, p in unnamed)
    assert [r[0] for r in commissioners] == ["TUCCI"]
    assert [(r[0], r[3], r[4]) for r in others] == [
        ("Private Q Person", "Zoning Board of Adjustment: Member", "A Self: Example Fence Co.")]
    assert "outside record" in others[0][-1]


def test_disclosure_questions_are_routed_and_noted():
    assert boc_agent._DISCLOSURE_WORDS.search("What did Kelly list on his financial disclosure statement?")
    assert boc_agent._DISCLOSURE_WORDS.search("Which business interests does Petracco report?")
    assert not boc_agent._DISCLOSURE_WORDS.search("How did Tucci vote on Ordinance 3575?")
    claim = boc_agent.Claim(statement="x", citations=[], sql_evidence="SELECT name FROM disclosure_items")
    assert boc_agent.uses_disclosures([claim]) and not boc_agent.uses_outside_record([claim])


def _stored(tmp_path, monkeypatch):
    st = _statement()
    st.positions = [Row(1, {"entity": "Nutley Township - County of Essex", "agency": "Planning Board",
                            "position": "Member"}, 1)]
    st.items = {"A": [Row(1, {"name": "Example Bank", "whose": "Spouse"}, 1),
                      Row(2, {"name": "Mary Ellen Smith", "whose": "Self"}, 1),
                      Row(3, {"name": "Robert Doe", "whose": "Dependent", "dependent": "Minor Childname",
                              "address": "1 Hidden Street"}, 1)],
                "D": [Row(1, {"name": "Doe Holdings LLC", "whose": "Joint", "address": "1 Hidden Street"}, 2)]}
    monkeypatch.setattr(boc_disclosures, "pdf_pages", lambda p: [])
    monkeypatch.setattr(boc_disclosures, "parse_statements", lambda pages: [st])
    f = tmp_path / "a.pdf"
    f.write_bytes(b"one")
    conn = sqlite3.connect(":memory:")
    store_file(conn, f)
    return conn, tmp_path


def test_spouse_employer_business_and_income_names_are_stored_but_dependents_and_addresses_are_not(tmp_path, monkeypatch):
    conn, _ = _stored(tmp_path, monkeypatch)
    assert conn.execute("SELECT spouse_name FROM disclosure_statements").fetchone() == ("John Doe",)
    got = conn.execute("SELECT section, name, whose, public_name FROM disclosure_items ORDER BY section, line_no").fetchall()
    assert got == [("A", "Example Bank", "Spouse", "Example Bank"),
                   ("A", "Mary Ellen Smith", "Self", "[private individual]"),
                   ("A", "[private individual]", "Dependent", "[private individual]"),
                   ("D", "Doe Holdings LLC", "Joint", "Doe Holdings LLC")]
    dump = "\n".join(conn.iterdump())
    assert "Childname" not in dump and "Hidden Street" not in dump and "Robert Doe" not in dump


def test_a_copy_that_is_shared_holds_masked_names_only(tmp_path, monkeypatch):
    conn, _ = _stored(tmp_path, monkeypatch)
    strip_names(conn)
    dump = "\n".join(conn.iterdump())
    assert "John Doe" not in dump and "Mary Ellen" not in dump and "Example Bank" in dump


def test_reimporting_a_second_file_with_the_same_statement_keeps_the_first_citation(tmp_path, monkeypatch):
    conn, folder = _stored(tmp_path, monkeypatch)
    other = folder / "b.pdf"
    other.write_bytes(b"two")
    store_file(conn, other, force=True)
    assert conn.execute("SELECT file_name FROM disclosure_statements").fetchall() == [("a.pdf",)]


def test_an_old_table_gains_the_new_columns():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""CREATE TABLE disclosure_statements (fds_id TEXT PRIMARY KEY, member_key TEXT, year_of_service INT);
        CREATE TABLE disclosure_items (fds_id TEXT, section TEXT, line_no INT, name TEXT, whose TEXT, pct_own TEXT,
        none_reported INT, page_number INT, PRIMARY KEY (fds_id, section, line_no));""")
    conn.execute("INSERT INTO disclosure_items VALUES ('1','A',1,'[private individual]','Self','',0,1)")
    boc_disclosures.init_schema(conn)
    assert conn.execute("SELECT public_name FROM disclosure_items").fetchone() == ("[private individual]",)


def test_joins_across_township_and_outside_tables_run_and_carry_their_provenance():
    sql = ("SELECT v.commissioner, COUNT(DISTINCT s.fds_id) AS n FROM votes v JOIN disclosure_statements s ON "
           "s.member_key = v.commissioner GROUP BY 1")
    boc_db.run_readonly_select(sql)
    label = boc_db.sql_provenance(sql)
    assert "official Township record (votes)" in label and "outside record (DCA financial disclosure" in label
    assert boc_db.sql_provenance("SELECT vote FROM votes") == "official Township record"
    # an alias or a subquery can't hide the table
    assert "ELEC" in boc_db.sql_provenance("WITH x AS (SELECT amount FROM campaign_contributions) SELECT * FROM x")
    assert "outside record" in boc_db.sql_provenance("SELECT source_file FROM pages", (), [{"source_file": "outside_a.xlsx"}])
    note = boc_agent.provenance_note([
        boc_agent.Claim(statement="a", citations=[], sql_evidence="SELECT vote FROM votes"),
        boc_agent.Claim(statement="b", citations=[], sql_evidence="SELECT amount FROM campaign_contributions")])
    assert note.startswith("Provenance: claim 2: outside record") and "claim 1" not in note


def test_the_agent_keeps_its_evidence_rules():
    rules = " ".join(boc_agent.SYSTEM_RULES.split())
    for kept in ("source_file + page_number + a quote copied EXACTLY", "Never guess dates", "insufficient_evidence=true",
                 "Rows from vote_exceptions are NOT votes", "AYE/NAY/ABSTAIN/ABSENT only"):
        assert kept in rules


def test_an_empty_or_none_spouse_box_is_not_a_name():
    st = _statement()
    for box in (("", "Suffix:"), ("none", "Suffix:"), ("N/A", "N/A"), ("na", "na"), ("None", "None")):
        st.spouse = box
        assert st.spouse_name == ""
    st.spouse = ("Pat", "Example Suffix: Jr")
    assert st.spouse_name == "Pat Example"


def test_every_template_query_passes_the_read_only_guard():
    """A template using SQLite's replace() was refused by the guard, and its rows silently went missing."""
    for q in ("Did Commissioner Tucci abstain on any bill list item on December 16, 2025?",
              "What business interests did Kelly disclose?", "Which vendors also gave to Petracco's campaign?",
              "How did Evans vote on Ordinance 3574?", "Who sold 777 Bloomfield Avenue to the Township?"):
        for sql, _ in boc_agent.template_sql(q):
            boc_db.validate_select(sql)


def test_a_gift_matched_on_an_exact_and_a_similar_name_is_listed_once_with_the_right_giver():
    """The firm's own gifts were listed twice, the second time as 'an employee of' the firm."""
    import csv
    from pathlib import Path
    with open(Path(boc_agent.__file__).parent / "reports" / "campaign_timing.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    keys = [(r["sheet_row"], r["resolution"], r["resolution_date"]) for r in rows]
    assert len(keys) == len(set(keys))
    firm = [r["giver_is"] for r in rows if r["name_in_elec"] == "ANTONELLI KANTOR RIVERA"]
    assert firm and set(firm) == {"the giver"}
