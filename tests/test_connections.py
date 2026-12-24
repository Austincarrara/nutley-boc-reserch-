"""Appointments, recurring names, gifts matched by name, and the land-use boards' votes. Names are made up."""
from __future__ import annotations

import csv

import boc_agent
import boc_connections as bc
import boc_landuse as bl
from boc_db import connect, sql_provenance

FORM = "2030-01-08_resolution_BOC_Resolutions_aaaaaa.pdf"


def _write(path, rows):
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def _db(tmp_path):
    conn = connect(tmp_path / "t.sqlite3")
    conn.execute("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?, 3, 'that Pat Example be appointed\nTownship Attorney', 0)", (FORM,))
    for who, vote in (("ONE", "AYE"), ("TWO", "AYE"), ("THREE", "ABSTAIN"), ("FOUR", "ABSENT")):
        conn.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, commissioner, vote, action, "
                     "roll_call_seq) VALUES (?, 3, '2030-01-08', 'RES 5-30', 'Contract with Acme Paving', ?, ?, 'adoption', 1)", (FORM, who, vote))
    for rn, giver, emp, ind, amt in ((1, "ACME PAVING INC", "", 0, 300.0), (2, "SAM OTHER", "ACME PAVING", 1, 200.0),
                                     (3, "PAT EXAMPLE", "", 1, 75.0), (4, "PATTY EXAMPLETON", "", 1, 50.0)):
        conn.execute("INSERT INTO campaign_contributions (source_file, row_number, member_key, recipient, is_individual, contributor, "
                     "contributor_key, employer, contribution_date, amount, location) VALUES ('outside_x.xlsx', ?, 'ONE', 'ONE', ?, ?, ?, "
                     "?, '2029-05-01', ?, 'NUTLEY TOWN')", (rn, ind, giver, giver, emp, amt))
    conn.commit()
    _write(tmp_path / "appointments.csv", [dict(post="Township Attorney", person="Pat Q. Example", appointed_by="Board of Commissioners",
           start="2030-01-01", ends="", measure_id="RES 5-30", meeting_date="2030-01-08", source_file=FORM, page="3",
           quote="that Pat Example be appointed Township Attorney", note="")])
    _write(tmp_path / "recurring_names.csv", [dict(name="Acme Paving", kind="contractor", vendor="key:ACMEPAV*", owner_like="Acme",
           gift_words="acme paving", measure_words="acme paving", does="paving")])
    return conn


def test_votes_payments_gifts_and_name_matches_are_joined(tmp_path):
    conn = _db(tmp_path)
    n = bc.rebuild(conn, tmp_path)
    assert n == {"appointments": 1, "quotes_not_found": 0, "recurring_names": 1, "named_person_gifts": 1}
    assert tuple(conn.execute("SELECT ayes, nays, abstentions, checked FROM appointments").fetchone()) == (2, 0, 1, 1)
    r = conn.execute("SELECT measures, ayes, abstentions, abstained, gifts, given, gift_rows FROM recurring_names").fetchone()
    assert tuple(r) == (1, 2, 1, "THREE 1", 2, 500.0, "1,2")        # an employee's gift counts through the employer ELEC prints
    assert [tuple(x) for x in conn.execute("SELECT person, sheet_row FROM named_person_gifts")] == [("Pat Q. Example", 3)]


def test_a_quote_that_left_its_page_is_reported_not_trusted(tmp_path):
    conn = _db(tmp_path)
    conn.execute("UPDATE pages SET text = 'something else'")
    assert bc.rebuild(conn, tmp_path)["quotes_not_found"] == 1
    assert conn.execute("SELECT checked FROM appointments").fetchone()[0] == 0


def test_zoning_outcomes_survive_missing_spaces():
    head = "No. 1 5 Example Road\nApplicant: A. Person\n"
    seen = [bl.read_zoning([(1, head + body)])[0] for body in (
        "Members A. One and B. Two voted in favorofthe application. Board members C. Three and D.Fourvoted no.",
        "Boardmembers voting in favor ofthe variance were: A. One, B. Two.",
        "The motion to grant the variance was approved by a vote of 6-1.")]
    assert [(e.outcome, e.yes, e.no) for e in seen] == [("approved", None, 2), ("approved", None, None), ("approved", 6, 1)]


def _one(text: str) -> bl.Entry:
    return bl.read_zoning([(1, text)])[0]


def test_a_street_range_or_an_impossible_count_is_not_a_tally():
    e = _one("No. 1 434-438 Centre Street APPROVED 5-2\nApplicant: Mr. Frank Oliver, 434 Centre Street\nApplication: to build\n")
    assert (e.outcome, e.yes, e.no, e.address) == ("approved", 5, 2, "434-438 Centre Street")
    e = _one("No. 1: 27 Pauline Drive\nApplicant: Mr. Example\nApplication: x\nThe motion was granted by a vote of z-o.")
    assert (e.outcome, e.yes, e.no) == ("approved", 7, 0)               # the scan's old-style 7


def test_a_case_with_one_request_granted_and_one_refused_is_approved_in_part():
    e = _one("No. 2: 789 Bloomfield Avenue\nApplicant: Khristopher Reina, 789 BloomfieldAvenue\nApplication: a terrace\n"
             "A motion to grant the terrace was seconded by GregoryTolveand waspassed byavote of6-1. A motion to denythe mural is "
             "made because it is not consistent with other signs.The motion to deny waspassed bya vote of7-0.")
    assert (e.outcome, e.yes, e.no, e.applicant) == ("approved in part", 6, 1, "Khristopher Reina")


def test_applicants_clients_and_lawyers_are_told_apart():
    e = _one("No. 1: 40 Rhoda Avenue - Approved 7-0\nApplicant: Mr. Thomas DiBiasi Esq.,345 Centre Street, Nutley\n"
             "Application: Your request, on behalf of your client, Edward Aversa, at the above premises\n")
    assert (e.applicant, e.client) == ("Mr. Thomas DiBiasi, Esq.", "Edward Aversa")
    from boc_names import applicants
    assert applicants(e.applicant) == [] and applicants(e.client) == ["Edward Aversa"]
    assert applicants("Mr. & Mrs. John and Jessica Nugent") == ["John Nugent", "Jessica Nugent"]
    assert applicants("Mr. and Mrs. Sen") == applicants("Summit Properties, LLC") == []


def test_every_planning_vote_and_appearance_in_the_reference_files_is_well_formed():
    votes = bl._csv("planning_votes.csv", bl.REFERENCE)
    matters = {r["matter_id"] for r in votes}
    assert len(votes) >= 100 and len({(r["source_file"], r["nth"]) for r in votes}) == len(votes)
    assert {r["matter_id"] for r in bl._csv("land_use_appearances.csv", bl.REFERENCE)} <= matters


def test_the_agent_looks_up_ties_and_labels_the_elec_side():
    queries = boc_agent.connection_sql("Who has been appointed Township Attorney?")
    assert any("FROM appointments" in s for s, _ in queries)
    assert boc_agent._CONNECTION_WORDS.search("Is there an inner circle?")
    assert not boc_agent._CONNECTION_WORDS.search("How did Evans vote on Resolution 5-30?")
    assert "outside" in sql_provenance("SELECT * FROM named_person_gifts", ()).lower()
