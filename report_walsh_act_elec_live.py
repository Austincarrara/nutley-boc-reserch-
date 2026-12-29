"""Live ELEC pull for the round-2 pay-to-play checks (reports/walsh_act/06_round2_deep_dives.md, section 1).

Reads ELEC's public search service (https://www.njelecefilesearch.com, the "Search Contribution" and "Search Expense"
pages) and writes three CSVs beside the write-up:

  elec_live_committee_expenditures.csv   every itemized expenditure of the commissioners' candidate committees
  elec_live_refund_check.csv             expenditures that are refunds/returns or are paid to a pay-to-play firm
  elec_firm_contributions_statewide.csv  every contribution ELEC lists from the firms (or people at the firms) in 03/06
  elec_people_contributions_statewide.csv  contributions by the named investors and redevelopers in 06

This is the only script in the repo that uses the network. Rerun it to refresh; ELEC data changes as filings arrive.

    python report_walsh_act_elec_live.py
"""
from __future__ import annotations

import csv
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "reports" / "walsh_act"
BASE = "https://www.njelecefilesearch.com"
CONT = [("CONTRIBUTOR", "CONTRIBUTOR"), ("Address", "STREET1"), ("EMP_NAME", "EMP_NAME"), ("EmployerAddress", "EMP_STREET1"),
        ("OccupationName", "OccupationName"), ("CAND_NAME", "CAND_NAME"), ("ContributorType", "ContributorType"),
        ("ContributionType", "ContributionType"), ("CONT_DATE", "CONT_DATE"), ("CONT_AMT", "CONT_AMT"), ("CONTRIB_S", "CONTRIB_S")]
EXP = [("PAYEE", "PAYEE"), ("Address", "STREET1"), ("CAND_NAME", "CAND_NAME"), ("EXPENSE_DESC", "EXPENSE_DESC"),
       ("PAYEE_TYPE", "PAYEE_TYPE"), ("CHECK_NUM", "CHECK_NUM"), ("CK_DATE", "CK_DATE")]

# ELEC entity ids of the commissioners' candidate committees, as in campaign_contributions.elec_eid.
COMMITTEES = {"291963": "EVANS 2012", "352369": "EVANS 2016", "389430": "EVANS 2020", "339406": "KELLY 2014",
              "343638": "KELLY 2014", "356717": "KELLY 2016", "385702": "KELLY 2020", "450907": "KELLY 2024",
              "306199": "PETRACCO 2012", "331203": "PETRACCO 2016", "379602": "PETRACCO 2020", "459613": "PETRACCO 2024",
              "320827": "SCARPELLI 2012", "361388": "SCARPELLI 2016", "406956": "SCARPELLI 2020", "459650": "SCARPELLI 2024",
              "292598": "TUCCI 2012", "322959": "TUCCI 2016", "366883": "TUCCI 2020", "414626": "TUCCI 2024",
              "466182": "TUCCI 2028"}
# (label, search field, value): the firm as contributor and people ELEC lists at the firm.
FIRM_SEARCHES = [(k, f, v) for k, v in (("Antonelli Kantor Rivera", "ANTONELLI"), ("Dassa-Haines", "DASSA"),
                                        ("O'Toole Scrivo", "SCRIVO"), ("Viridian", "VIRIDIAN"), ("Montillo Electric", "MONTILLO"),
                                        ("Prism Capital (On3)", "PRISM CAPITAL"), ("Basso", "BASSO"), ("GTBM", "GTBM"),
                                        ("Neglia", "NEGLIA"), ("Pennoni", "PENNONI"), ("Millennium Strategies", "MILLENNIUM STRATEGIES"),
                                        ("DMR Architects", "DMR ARCHITECTS"))
                 for f in ("ContributorNonIndName", "EMP_NAME")]
# People named in the 777 Bloomfield, Diamond Spring and On3 records (who_sells_to_whom.md), searched by name.
# A same-name hit is not proof of identity: compare the address column with the deeds and ownership forms.
PEOPLE = [("GROGAN", "ROBERT"), ("CANELLA", "JOHN"), ("GAMBINO", "CHARLES"), ("TUCCI", "GERARD"), ("FELDMAN", "VITALI"),
          ("REINA", "KHRISTOPHER"), ("DIAZ", "EUGENE")]
WATCH = re.compile(r"REFUND|RETURN|ANTONELLI|DASSA|HAINES|TOOLE|SCRIVO", re.I)
NUTLEY = re.compile(r"PETRACCO|TUCCI|EVANS, THOMAS|KELLY, JOHN|SCARPELLI|NUTLEY|ESSEX", re.I)


def query(kind: str, params: dict, length: int = 5000) -> list[dict]:
    cols = CONT if kind == "cont" else EXP
    url = BASE + ("/api/VWContributionDetail/GetContBitsDataByObject" if kind == "cont" else "/api/VWExpenseDetail/GetBitsDataByObject")
    d = {"draw": "1", "start": "0", "length": str(length), "search[value]": "", "search[regex]": "false",
         "order[0][column]": "0", "order[0][dir]": "asc"}
    for i, (data, name) in enumerate(cols):
        d.update({f"columns[{i}][data]": data, f"columns[{i}][name]": name, f"columns[{i}][searchable]": "true",
                  f"columns[{i}][orderable]": "true", f"columns[{i}][search][value]": "", f"columns[{i}][search][regex]": "false"})
    d.update(params)
    req = urllib.request.Request(url, data=urllib.parse.urlencode(d).encode(), headers={
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest",
        "User-Agent": "Mozilla/5.0 (research; nutley-boc-reserch)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read()).get("data", [])


def write(name: str, headers: list[str], rows: list) -> None:
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def main() -> None:
    exp_rows = []
    for eid, label in COMMITTEES.items():
        for x in query("exp", {"ENTITY_S": eid}):
            exp_rows.append([label, eid, (x.get("CK_DATE") or "")[:10], x.get("CK_AMT"), x.get("PAYEE") or "",
                             x.get("EXPENSE_DESC") or "", x.get("PAYEE_TYPE") or "", x.get("Address") or ""])
    exp_rows.sort(key=lambda r: (r[0], r[2]))
    hdr = ["committee", "elec_entity_id", "check_date", "amount", "payee", "expense_description", "payee_type", "payee_address"]
    write("elec_live_committee_expenditures.csv", hdr, exp_rows)
    write("elec_live_refund_check.csv", hdr, [r for r in exp_rows if WATCH.search(f"{r[4]} {r[5]}")])
    seen, firm_rows = set(), []
    for label, field, value in FIRM_SEARCHES:
        for x in query("cont", {field: value}):
            key = x.get("CONTRIB_S"), x.get("CONT_DATE"), x.get("CONT_AMT"), x.get("CAND_NAME")
            if key in seen:
                continue
            seen.add(key)
            firm_rows.append([label, f"{field}={value}", (x.get("CONT_DATE") or "")[:10], x.get("CONT_AMT"),
                              x.get("CONTRIBUTOR") or "", x.get("EMP_NAME") or "", x.get("ContributorType") or "",
                              x.get("CAND_NAME") or "", "yes" if NUTLEY.search(x.get("CAND_NAME") or "") else "",
                              x.get("Address") or ""])
    firm_rows.sort(key=lambda r: (r[0], r[2]))
    write("elec_firm_contributions_statewide.csv", ["firm", "elec_search", "date", "amount", "contributor", "employer",
                                                    "contributor_type", "recipient", "nutley_or_essex_recipient", "address"],
          firm_rows)
    people = []
    for last, first in PEOPLE:
        for x in query("cont", {"ContributorLastName": last, "ContributorFirstName": first}):
            people.append([f"{first} {last}", (x.get("CONT_DATE") or "")[:10], x.get("CONT_AMT"), x.get("CONTRIBUTOR") or "",
                           x.get("EMP_NAME") or "", x.get("CAND_NAME") or "",
                           "yes" if NUTLEY.search(x.get("CAND_NAME") or "") else "", x.get("Address") or ""])
    people.sort(key=lambda r: (r[0], r[1]))
    write("elec_people_contributions_statewide.csv", ["searched", "date", "amount", "contributor", "employer", "recipient",
                                                      "nutley_or_essex_recipient", "address"], people)


if __name__ == "__main__":
    main()
