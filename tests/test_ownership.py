"""Businesses, the people behind them, shared addresses, importers, gap list and OPRA drafts. All names are made up."""
from __future__ import annotations

import csv
from collections import Counter, defaultdict

import pytest

import boc_names
import boc_ownership as bo
import report_boc
import report_business as rb
import report_ownership as ro
from boc_agent import Route, business_sql, connection_sql, heuristic_route
from boc_db import connect

FORM = "2030-01-08_planning_board_form_aaaaaa.pdf"
RES = "2030-02-05_resolution_BOC_Resolutions_bbbbbb.pdf"
FDS = "FDSFiles_99.pdf"


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("BOC_DATA_DIR", str(tmp_path / "data"))
    conn = connect(tmp_path / "t.sqlite3")
    conn.executescript(bo.DISCLOSURE_SCHEMA)
    yield conn
    conn.close()


def _own(book: bo.Book, biz: str, who: str, role: str, pct: float | None = None, day: str = "2030-01-08", source: str = "township_record", page: int = 2):
    eid = book.entity(biz, source)
    book.principal(eid, who, role, source, ownership_pct=pct, effective_date=day, source_file=FORM, page_number=page, verbatim_quote=f"{who} {biz}",
                   basis="hand-read")
    return eid


def _store(conn, book: bo.Book) -> None:
    bo._put(conn, "business_entities", book.entities.values())
    ids = {bo.normalize_name(e["legal_name"]): k for k, e in book.entities.items()}
    for p in book.principals:
        if p.principal_kind == "entity" and not p.principal_entity_id:
            p.principal_entity_id = ids.get(bo.normalize_name(p.person_or_parent_entity_name))
    bo._put(conn, "business_principals", [{**p.model_dump(), "checked": 1} for p in book.principals])


def test_owners_are_followed_through_parent_companies(db):
    book = bo.Book()
    a = _own(book, "Alder LLC", "Birch LLC", "owner_10pct_plus", 60)
    _own(book, "Alder LLC", "Pat Example", "owner_10pct_plus", 40)
    _own(book, "Birch LLC", "Quinn Sample", "owner_10pct_plus", 50)
    _own(book, "Birch LLC", "Cedar Holdings, Inc.", "owner_10pct_plus", 50)
    _own(book, "Cedar Holdings, Inc.", "Robin Placeholder", "owner_10pct_plus", 100)
    _store(db, book)
    got = {tuple(x.path): x.share for x in bo.owner_chains(db, a)}
    assert got == {("Alder LLC", "Birch LLC", "Quinn Sample"): 30.0, ("Alder LLC", "Birch LLC", "Cedar Holdings, Inc.", "Robin Placeholder"): 30.0,
                   ("Alder LLC", "Pat Example"): 40.0}
    assert bo.owner_status(db, a) == "known"


def test_a_loop_of_owners_ends_and_a_missing_parent_is_a_gap(db):
    book = bo.Book()
    a = _own(book, "Alder LLC", "Birch LLC", "owner_10pct_plus", 100)
    _own(book, "Birch LLC", "Alder LLC", "owner_10pct_plus", 100)
    c = _own(book, "Cedar LLC", "Dogwood Partners LP", "owner_10pct_plus", 100)
    _store(db, book)
    assert len(bo.owner_chains(db, a)) == 1
    assert bo.owner_status(db, c) == "company"


def test_status_tells_an_officer_and_an_unstated_share_from_an_owner(db):
    book = bo.Book()
    officer = _own(book, "Alder Inc.", "Pat Example", "officer")
    unstated = _own(book, "Birch Inc.", "Quinn Sample", "owner_pct_not_stated")
    nobody = _own(book, "Cedar Inc.", bo.NOBODY, "no_10pct_holder")
    unknown = book.entity("Dogwood Inc.", "township_record")
    _store(db, book)
    assert [bo.owner_status(db, e) for e in (officer, unstated, nobody, unknown)] == ["officer", "share_missing", "nobody", "unknown"]


def test_the_latest_statement_replaces_older_shares(db):
    book = bo.Book()
    a = _own(book, "Alder LLC", "Pat Example", "owner_10pct_plus", 100, day="2020-01-01")
    _own(book, "Alder LLC", "Quinn Sample", "owner_10pct_plus", 100, day="2030-01-01")
    _store(db, book)
    assert [x.path[-1] for x in bo.owner_chains(db, a)] == ["Quinn Sample"]


def _at(name: str, raw: str) -> dict:
    return dict(entity_id=bo.normalize_name(name), name=name, raw=raw, a=bo.normalize_address(raw), member_kind="business", source_file=RES,
                page_number=1, quote=raw, document_type="township_record")


def test_addresses_cluster_by_suite_and_more_weakly_by_building():
    rows = bo.cluster([_at("Alder LLC", "12 Main Street, Suite 4, Nutley, NJ 07110"), _at("Birch LLC", "12 Main St., Ste 4, Nutley, New Jersey 07110"),
                       _at("Cedar LLC", "12 Main Street, Suite 9, Nutley, NJ 07110"), _at("Dogwood LLC", "14 Main Street, Nutley, NJ 07110"),
                       _at("Elm LLC", "P.O. Box 77, Nutley, NJ 07110"), _at("Fir LLC", "PO Box 77, Nutley NJ 07110")])
    got = {}
    for r in rows:
        got.setdefault((r["basis"], r["normalized_address"]), set()).add(r["member_name"])
    suites = [v for (b, _), v in got.items() if b == "same suite or box"]
    assert {"Alder LLC", "Birch LLC"} in suites and {"Elm LLC", "Fir LLC"} in suites
    assert [v for (b, _), v in got.items() if b == "same street address"] == [{"Alder LLC", "Birch LLC", "Cedar LLC"}]
    assert not any("Dogwood LLC" in v for v in got.values())


def test_two_spellings_of_one_firm_are_not_a_cluster():
    assert bo.cluster([_at("Alder Contractors LLC", "1 Main Street, Nutley, NJ 07110"), _at("Alder Construction LLC", "1 Main Street, Nutley, NJ 07110")]) == []


def _csv(path, head, *rows):
    with path.open("w", newline="") as fh:
        csv.writer(fh).writerows([head, *rows])
    return path


def test_dores_export_reverse_look_up_and_shared_agent(db, tmp_path):
    f = _csv(tmp_path / "dores.csv", ["Business Name", "Entity ID", "Type", "Status", "Formation Date", "Registered Agent", "Business Address",
                                      "Principal Name", "Title", "Principal Address"],
             ["Alder LLC", "0400000001", "Domestic Limited Liability Company", "Active", "01/02/2015", "Agent Services Co", "1 Main Street, Nutley, NJ 07110",
              "Pat Example", "Member", "99 Hidden Road"],
             ["Birch LLC", "0400000002", "Domestic Limited Liability Company", "Active", "03/04/2016", "Agent Services Co", "2 Main Street, Nutley, NJ 07110",
              "Pat Example", "Manager", "99 Hidden Road"])
    assert bo.import_export(db, "dores", f)["rows"] == 2
    assert bo.import_export(db, "dores", f) == {"skipped_duplicate": 1}
    first = bo.rebuild(db)
    assert bo.rebuild(db) == first                                             # a second rebuild adds nothing
    assert {r["legal_name"] for r in bo.businesses_of(db, "Example, Pat") or bo.businesses_of(db, "Pat Example")} == {"Alder LLC", "Birch LLC"}
    assert {r["legal_name"] for r in bo.businesses_of(db, "Agent Services Co")} == {"Alder LLC", "Birch LLC"}
    assert db.execute("SELECT COUNT(*) FROM address_clusters WHERE basis = 'same registered agent'").fetchone()[0] == 2
    assert db.execute("SELECT nj_dores_id, status, formation_date FROM business_entities WHERE legal_name = 'Alder LLC'").fetchone()[:] == (
        "0400000001", "Active", "2015-01-02")
    assert "Hidden" not in "\n".join(db.iterdump())


def test_elec_be_trade_name_and_licence_exports(db, tmp_path):
    be = _csv(tmp_path / "be.csv", ["Business Name", "Year", "Public Entity", "Officer Name", "Title", "Contribution Amount"],
              ["Alder LLC", "2029", "Nutley Township", "Pat Example", "Owner", "500"], ["Faraway LLC", "2029", "Cape May", "Sam Other", "Owner", "500"])
    dba = _csv(tmp_path / "dba.csv", ["Trade Name", "Owner Name", "Filing Date"], ["Corner Cafe", "Quinn Sample", "05/06/2020"])
    abc = _csv(tmp_path / "abc.csv", ["License Number", "Licensee Name", "Trade Name", "Address", "City"],
               ["0716-33-001-001", "Birch Tavern LLC", "The Birch", "5 Main Street", "Nutley"], ["0701-33-001-001", "Else LLC", "Else", "6 Main Street", "Belleville"])
    bo.import_export(db, "elec_be", be)
    bo.import_export(db, "dba", dba)
    assert bo.import_export(db, "abc", abc) == {"rows": 1, "another town": 1}
    bo.rebuild(db)
    names = {r[0] for r in db.execute("SELECT legal_name FROM business_entities")}
    assert {"Alder LLC", "Corner Cafe", "Birch Tavern LLC", "Faraway LLC"} <= names and "Else LLC" not in names
    roles = {tuple(r) for r in db.execute("SELECT person_or_parent_entity_name, role, document_type FROM business_principals")}
    assert ("Quinn Sample", "dba_filer", "outside_record") in roles and ("Birch Tavern LLC", "liquor_licensee", "outside_record") in roles


def test_property_list_keeps_a_private_owners_name_but_not_the_address(db, tmp_path):
    f = _csv(tmp_path / "modiv.csv", ["District", "Block", "Lot", "Class", "Owner Name", "Owner Street", "City", "Zip"],
             ["0716", "10", "1", "2", "EXAMPLE, PAT & JAMIE", "99 Hidden Road", "Nutley NJ", "07110"], ["0716", "11", "2", "4A", "Alder LLC", "1 Main Street", "Nutley NJ", "07110"],
             ["0716", "10", "2", "2", "SAMPLE QUINN & ROBIN", "98 Hidden Road", "Nutley NJ", "07110"], ["0702", "12", "3", "2", "OTHER, SAM", "7 Else Road", "Bloomfield NJ", "07003"])
    assert bo.import_export(db, "modiv", f) == {"rows": 3, "another town": 1, "private owners (name and parcel only)": 2}
    bo.rebuild(db)
    kept = str([tuple(r) for t in ("pages", "ownership_imports", "people_names", "business_entities") for r in db.execute(f"SELECT * FROM {t}")])
    assert "Hidden Road" not in kept and "OTHER, SAM" not in kept
    assert [tuple(r) for r in db.execute("SELECT person_key, capacity, detail FROM people_names WHERE last_name = 'example' ORDER BY 1")] == [
        ("jamie example", "property owner", "block 10 lot 1"), ("pat example", "property owner", "block 10 lot 1")]
    assert db.execute("SELECT mailing_address FROM business_entities WHERE legal_name = 'Alder LLC'").fetchone()[0].startswith("1 Main Street")


def test_couples_are_two_people_and_firms_are_not():
    assert bo.owners_listed("Pat & Jamie Example") == ["Pat Example", "Jamie Example"]
    assert bo.owners_listed("Example & Sons Realty") == ["Example & Sons Realty"]


def test_an_export_without_the_needed_columns_says_which(tmp_path, db):
    with pytest.raises(ValueError, match="data/outside/README.md"):
        bo.import_export(db, "dba", _csv(tmp_path / "x.csv", ["Colour", "Size"], ["red", "2"]))


def _town(db) -> None:
    """A paid vendor, its owner's gift, an official with an interest in it, and a vote."""
    db.execute("INSERT INTO vendor_totals (vendor, kind, sells, payments, paid, first_payment, last_payment, measure_id, source_file, page_number, quote, "
               "vendor_keys, set_aside, note) VALUES ('Alder Paving, Inc.', 'seller', 'paving', 3, 9000, '2029-01-01', '2030-01-01', '', ?, 1, '', 'ALDERPAVING', '', '')", (RES,))
    db.execute("INSERT INTO agenda_items (source_file, page_number, meeting_date, measure_id, item_type, description) VALUES (?, 1, '2030-02-05', "
               "'RES 9-30', 'resolution', 'Award contract to Alder Paving, Inc.')", (RES,))
    db.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, commissioner, vote, action, roll_call_seq) "
               "VALUES (?, 1, '2030-02-05', 'RES 9-30', 'Alder Paving', 'EVANS', 'ABSTAIN', 'adoption', 1)", (RES,))
    for rn, giver, emp, amount in ((5, "PAT EXAMPLE", "", 400.0), (6, "SAM OTHER", "ALDER PAVING", 100.0), (7, "JAMIE SAMPLE", "", 50.0)):
        db.execute("INSERT INTO campaign_contributions (source_file, row_number, member_key, recipient, is_individual, contributor, contributor_key, "
                   "employer, contribution_date, amount) VALUES ('outside_x.xlsx', ?, 'EVANS', 'EVANS', 1, ?, ?, ?, '2029-12-01', ?)",
                   (rn, giver, giver, emp, amount))
    db.execute("INSERT INTO disclosure_statements (fds_id, year_of_service, filer, member_key, file_name, sha256, page_start, page_end, spouse_name) "
               "VALUES ('1', 2029, 'Taylor Evans', 'EVANS', ?, 'x', 1, 2, 'Jamie Sample')", (FDS,))
    db.execute("INSERT INTO disclosure_items (fds_id, section, line_no, name, whose, pct_own, none_reported, page_number, public_name) VALUES "
               "('1', 'D', 1, 'Alder Paving, Inc.', 'Self', '', 0, 2, 'Alder Paving, Inc.')")
    book = bo.Book()
    _own(book, "Alder Paving, Inc.", "Pat Example", "officer")
    _store(db, book)
    db.commit()


def test_cross_links_cite_both_ends_with_their_provenance(db):
    _town(db)
    links = rb.donor_links(db)
    assert {(x.kind, x.business) for x in links} == {("principal gave", "Alder Paving, Inc."), ("employees gave", "Alder Paving, Inc.")}
    for x in links:
        assert any("official Township record" in s for s in x.sources) and any("outside record" in s and "rows" in s for s in x.sources)
    assert any("Sam Other" in x.who for x in links)                               # givers are named
    hit = rb.official_overlaps(db)[0]
    assert (hit.business, hit.member) == ("Alder Paving, Inc.", "EVANS") and "Taylor Evans" in hit.who
    assert rb.entity_votes(db, hit.entity_id, "EVANS") == [("RES 9-30", "2030-02-05", "ABSTAIN", f"`{RES}` p.1")]


def test_the_same_name_in_two_roles_is_found(db):
    _town(db)
    bo._put(db, "people_names", bo._people(db, bo.Book()))
    over = {(r["overlap"], r["capacity"]) for r in bo.name_overlaps(db)}
    assert over == {("jamie sample", "campaign donor"), ("jamie sample", "official's spouse")}


def test_gaps_are_ranked_and_each_gets_a_request(db, tmp_path, monkeypatch):
    _town(db)
    book = bo.Book()
    _own(book, "Settled LLC", "Quinn Sample", "owner_10pct_plus", 100)
    renewal = book.entity("Elm Street Urban Renewal, LLC", "township_record")
    settled = bo.normalize_name("Settled LLC")
    _store(db, book)
    db.execute("INSERT INTO ownership_filings SELECT entity_id, 'land_use_form', '2030-01-08', NULL, ?, 2, 'x' FROM business_entities WHERE "
               "normalized_name = ?", (FORM, settled))
    db.commit()
    rows = ro.gaps(db)
    assert [(g.name, g.group, g.settled) for g in rows] == [("Alder Paving, Inc.", "vendor", False), ("Elm Street Urban Renewal, LLC", "redevelopment", False),
                                                          ("Settled LLC", "applicant", True)]
    text = ro.draft(rows[0])
    assert "52:25-24.2" in text and "19:44A-20.26" in text and "48.1" not in text and "RES 9-30 (2030-02-05)" in text
    assert "Custodian of Records" in text and "[Your name]" in text
    text = ro.draft(rows[1])
    assert "40:55D-48.1" in text and "40A:20-5" in text and "52:25" not in text
    for m in (ro, report_boc):
        monkeypatch.setattr(m, "OUT_DIR", tmp_path)
    assert ro.build(db) == {"businesses": 3, "open": 2}
    drafts = (tmp_path / "opra_requests.md").read_text()
    assert "### Alder Paving, Inc." in drafts and "### Settled LLC" not in drafts
    assert renewal and "official Township record" in (tmp_path / "ownership_links.md").read_text()


def test_the_agent_reads_the_people_and_their_provenance(db):
    _town(db)
    sql, args = business_sql("Who is behind Alder Paving?", [])[0]
    row = dict(db.execute(sql, args).fetchone())
    assert row["person_or_parent_entity_name"] == "Pat Example" and row["provenance"] == "official Township record"
    assert "people_names" in " ".join(s for s, _ in connection_sql("What are the ties of Pat Example?"))


def test_questions_about_owners_and_ties_always_reach_the_database():
    for q in ("Who owns Alder Paving, Inc.?", "What ties does Pat Example have on record?", "Who is behind Birch LLC?"):
        assert heuristic_route(q) == Route.BOTH


def test_a_numbered_bidder_list_does_not_lend_one_bidders_address_to_another(db):
    db.execute("INSERT INTO processed_files (sha256, source_file, meeting_date, document_type, title, page_count, ocr_pages) VALUES ('h', ?, "
               "'2030-02-05', 'resolution', 'x', 1, 0)", (RES,))
    db.execute("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?, 1, ?, 0)", (RES, "Resolution No. 9-30\n4. Alder Carting, Inc\n75 County "
               "Avenue, Newark, NJ\n5. Birch Sanitation, Inc\n155 Michigan Avenue, Paterson, NJ 07503\n6. Cedar Waste, Inc\n155 Michigan Avenue, Paterson, NJ 07503"))
    bo.rebuild(db)
    assert {r[0] for r in db.execute("SELECT member_name FROM address_clusters")} == {"Birch Sanitation, Inc", "Cedar Waste, Inc"}


# ---------------------------------------------------------------- names read from the documents' text
def test_a_name_is_taken_only_with_a_stated_role():
    roles = lambda text, kind="minutes": [(n, c) for n, c, _ in boc_names.roles_on(text, kind)]
    assert roles("Appearances: Robert Sample, Esq. spoke first.") == [("Robert Sample", "lawyer")]
    assert roles("MS. SAMPLE: Good evening. My name is Linda Sample, and I live at 12 Oak Street.") == [("Linda Sample", "speaker at a public meeting")]
    assert roles("Karen Sample walked down Franklin Avenue.") == []
    assert boc_names.full_name("Xylona Sample") == "Xylona Sample"   # a given name the Census list lacks
    assert roles("Tax Collector Karen Sample reported.") == [("Karen Sample", "Township officer or employee")]
    assert roles("Belleville Police Chief Karen Sample spoke.") == [("Karen Sample", "person with a title, employer not stated")]
    assert roles("Belleville Man of the Year, Police Chief Robert Sample; Nutley Woman of the Year, Linda Trial") == [
        ("Robert Sample", "person with a title, employer not stated")]
    assert roles("Karen Sample, Engineer, testified.", "planning_board") == [("Karen Sample", "person with a title, employer not stated")]
    assert roles("PRESENT: Robert Sample, Linda Trial, Chairman Peter Proof EXCUSED: Karen Example * *", "other_board") == [
        (n, "member of a Township board") for n in ("Robert Sample", "Linda Trial", "Peter Proof")]


def test_children_are_never_listed():
    for text in ("My name is Robert Sample, I live on Oak Street. I'm 11 years old and I like parks.",
                 "I'm Linda Sample. I'm also a senior in high school.",
                 "The members of the sixth grade basketball team, coached by Officer Robert Sample, are honored."):
        assert boc_names.roles_on(text, "minutes") == []


def test_a_speakers_home_address_is_not_kept():
    (_, _, words), = boc_names.roles_on("My name is Linda Sample, 12 Oak Street.", "minutes")
    assert words == ""


def test_misspellings_point_to_the_commoner_name_and_ambiguous_short_forms_do_not():
    counts = Counter({"robert petrocelli": 40, "robert petrucelli": 1, "robert smith": 9, "bob smith": 1, "christine vogt": 3, "christopher vogt": 3, "chris vogt": 1})
    last, first = defaultdict(set), defaultdict(set)
    for k in counts:
        first[k.split()[0]].add(k)
        last[k.split()[1]].add(k)
    same = lambda k: boc_names.probably(k, counts, last, first)
    assert same("robert petrucelli") == "robert petrocelli" and same("bob smith") == "robert smith"
    assert same("chris vogt") == same("christine vogt") == same("robert petrocelli") == ""


def test_an_index_made_before_the_new_column_is_upgraded(db):
    db.execute("DROP TABLE IF EXISTS people_names")
    db.execute("CREATE TABLE people_names (name TEXT, last_name TEXT, person_key TEXT, capacity TEXT, detail TEXT, source_file TEXT, page_number INTEGER, document_type TEXT)")
    bo.rebuild(db)
    assert "variant_of" in {r[1] for r in db.execute("PRAGMA table_info(people_names)")}
