"""Financial Disclosure Statements (an outside record the user downloaded from the DCA FDS search): people named on a
statement are masked, organisation names are matched without filler words, and the agent's read-only queries name
commissioners only."""
import re
import sqlite3

import boc_agent
from boc_disclosures import SCHEMA, Statement, mask, whose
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
    conn.executemany("INSERT INTO disclosure_statements VALUES (?,?,?,?,?,?,?,?,?,?)", [
        ("100", 2026, "2026-04-30", "2026-04-29", "Ann B Commissioner", "TUCCI", "f.pdf", "x", 1, 2),
        ("200", 2026, "2026-04-30", "2026-04-29", "Private Q Person", None, "f.pdf", "x", 3, 4)])
    conn.executemany("INSERT INTO disclosure_positions VALUES (?,?,?,?,?,?,?)", [
        ("100", 1, "Nutley Township - County of Essex", "Township of Nutley", "Commissioner", "", 1),
        ("200", 1, "Nutley Township - County of Essex", "Zoning Board of Adjustment", "Member", "", 3)])
    conn.executemany("INSERT INTO disclosure_items VALUES (?,?,?,?,?,?,?,?)", [
        ("100", "D", 1, "Example Pool Co.", "Self", "", 0, 2),
        ("200", "A", 1, "Example Fence Co.", "Self", "", 0, 4)])
    return conn


def test_agent_disclosure_queries_name_commissioners_only():
    conn = _db()
    named = boc_agent.disclosure_sql("What business interests did Tucci disclose?", ["TUCCI"], [])
    assert named
    for sql, params in named:
        assert not re.search(r"\bfiler\b", sql)               # the filer's printed name is never selected
        rows = conn.execute(sql, params).fetchall()
        assert rows and all(r[0] == "TUCCI" for r in rows)    # only the named commissioner's statement
        assert "outside record" in sql
    items = conn.execute(*named[0]).fetchall()
    assert [(r[3], r[5]) for r in items] == [("D", "Example Pool Co.")]
    unnamed = boc_agent.disclosure_sql("Who filed financial disclosure statements in 2026?", [], ["2026"])
    commissioners, others = (conn.execute(s, p).fetchall() for s, p in unnamed)
    assert [r[0] for r in commissioners] == ["TUCCI"]
    assert others == [(2026, 1, "Zoning Board of Adjustment: Member", "other filers are shown by position only")]


def test_disclosure_questions_are_routed_and_noted():
    assert boc_agent._DISCLOSURE_WORDS.search("What did Kelly list on his financial disclosure statement?")
    assert boc_agent._DISCLOSURE_WORDS.search("Which business interests does Petracco report?")
    assert not boc_agent._DISCLOSURE_WORDS.search("How did Tucci vote on Ordinance 3575?")
    claim = boc_agent.Claim(statement="x", citations=[], sql_evidence="SELECT name FROM disclosure_items")
    assert boc_agent.uses_disclosures([claim]) and not boc_agent.uses_outside_record([claim])
