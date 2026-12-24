"""Shared vendors, shared services and missing records: Township of Nutley and Nutley Board of Education, 2025-2026.

    python report_shared_vendors.py        # read-only; writes reports/cross_board_audit/05, 06 and 07

Names join only through ``reference/vendor_aliases.json``, letter for letter after its normalising steps; nothing is
scored for similarity. Township payments come from ``data/boc.sqlite3``, opened read-only. School payments come from
``reference/school_board_shared_payments.csv`` (shared vendors only, one row a cheque, reprints removed). The build
stops if a school name isn't in the table, if a listed name has no payment, or if a Township quotation isn't on the
page it cites.
"""
import collections
import csv
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REF = ROOT / "reference"
OUT = ROOT / "reports" / "cross_board_audit"
SINCE = "2025-01-01"
THRESHOLD = 53000
QUOTES = str.maketrans({"“": '"', "”": '"', "’": "'", "‘": "'", "–": "-", "—": "-", "\u200b": "", "\u00a0": " "})


def read(name):
    with open(REF / name, newline="") as f:
        return list(csv.DictReader(f))


def flat(text):
    return re.sub(r"\s+", " ", (text or "").translate(QUOTES)).strip()


class Aliases:
    def __init__(self):
        table = json.load(open(REF / "vendor_aliases.json"))
        words = "|".join(sorted(map(re.escape, table["normalise"]["drop_words"]), key=len, reverse=True))
        self.drop = re.compile(rf"\b({words})\b")
        self.vendors = {v["id"]: v for v in table["vendors"]}
        self.apart = table["kept_apart"]
        self.school = self.index("boe_keys")
        self.township = self.index("township_keys")

    def index(self, field):
        found = {}
        for v in self.vendors.values():
            for k in v[field]:
                if k in found:
                    raise SystemExit(f"{k!r} is listed under two vendors")
                found[k] = v["id"]
        return found

    def key(self, name):
        s = re.split(r"\(|/ ?DBA| DBA ", name.upper().replace("&", " AND "))[0]
        s = re.sub(r"[^A-Z0-9]+", " ", re.sub(r"['’.]", "", s))
        return " ".join(self.drop.sub(" ", s).split())


def money(x):
    return f"${x:,.2f}"


def cell(s):
    return s.replace("|", "\\|")


def link(row):
    name = f"`{row['source_file']}`"
    return (f"[{row['source_file']}]({row['url']})" if row["url"] else name) + f" p.{row['page']}"


def check_quotes(con, rows):
    for r in rows:
        if r["url"]:
            continue
        got = con.execute("select text from pages where source_file=? and page_number=?", (r["source_file"], int(r["page"]))).fetchone()
        text = flat(got[0]) if got else ""
        for part in r["quote"].split(" … "):
            if flat(part) not in text:
                raise SystemExit(f"Quotation not on {r['source_file']} p.{r['page']}: {part}")


def school_year(d):
    month, _, year = (int(x) for x in d.split("/"))
    return f"FY{(year + (month >= 7)) % 100:02d}"


def vendors_report(con, al):
    school, township, big = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter)
    checks, pays, used = collections.Counter(), collections.Counter(), set()
    for r in read("school_board_shared_payments.csv"):
        k = al.key(r["vendor_as_printed"])
        if al.school.get(k) != r["vendor_id"]:
            raise SystemExit(f"School payee {r['vendor_as_printed']!r} is not in vendor_aliases.json")
        a = float(r["amount"])
        used.add(("s", k))
        school[r["vendor_id"]] += a
        checks[r["vendor_id"]] += 1
        big[r["vendor_id"], "BOE"][school_year(r["check_date"])] += a
    for name, a, d in con.execute("select vendor, amount, meeting_date from payments where meeting_date >= ?", (SINCE,)):
        k = al.key(name)
        v = al.township.get(k)
        if v:
            used.add(("t", k))
            township[v] += a
            pays[v] += 1
            big[v, "BOC"][d[:4]] += a
    idle = [k for k in al.school if ("s", k) not in used] + [k for k in al.township if ("t", k) not in used]
    if idle:
        raise SystemExit(f"Listed names with no payment: {idle}")
    awards = read("shared_vendor_awards.csv")
    check_quotes(con, awards)
    how = {(a["vendor_id"], a["body"]): a for a in awards}
    rank = sorted(al.vendors, key=lambda v: -(school[v] + township[v]))

    def method(v, body):
        a = how.get((v, body))
        return a["method"] if a else "None found"

    with open(OUT / "05_shared_vendors.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("rank,vendor,service,combined,school_board,school_checks,township,township_payments,school_award,township_award,name_match".split(","))
        for i, v in enumerate(rank, 1):
            x = al.vendors[v]
            w.writerow([i, x["name"], x["service"], f"{school[v] + township[v]:.2f}", f"{school[v]:.2f}", checks[v], f"{township[v]:.2f}", pays[v], method(v, "BOE"), method(v, "BOC"), x["tier"]])
    total_s, total_t = sum(school.values()), sum(township.values())
    o = ["# 5. Vendors paid by both the Township and the school board", "",
         f"**{len(rank)} vendors were paid by both bodies in 2025–2026: {money(total_s + total_t)} in all, {money(total_s)} from the school board and {money(total_t)} from the Township.** "
         "The same list is in `05_shared_vendors.csv`.", "",
         "- **Dates.** School checks on the 25 bill lists posted from January 27, 2025 to December 14, 2026. Township payments on bill lists from January 7, 2025 to December 1, 2026.",
         "- **Names.** Joined only through `reference/vendor_aliases.json`. A *probable* match rests on a trade name with no document behind it.",
         "- **\"None found\"** means no award turned up in the posted minutes, resolutions, agendas and notices searched. It doesn't mean that none exists or that a law was broken.",
         "- **\"Not stated\"** means the school board approved the contract but the minutes don't say how the vendor was chosen.",
         "- I didn't test whether spending stayed within each contract's cap.", "",
         "## Ranked list", "", "| # | Vendor | Service | Combined | School board | Township | School award | Township award | Name match |", "|---:|---|---|---:|---:|---:|---|---|---|"]
    for i, v in enumerate(rank, 1):
        x = al.vendors[v]
        o.append(f"| {i} | {x['name']} | {x['service']} | {money(school[v] + township[v])} | {money(school[v])} | {money(township[v])} | {method(v, 'BOE')} | {method(v, 'BOC')} | {x['tier']} |")
    o += ["", f"## Over ${THRESHOLD:,} in one year with no award found", "",
          f"${THRESHOLD:,} is both bodies' bid threshold since July 2025; it was lower before. School years run July to June, so FY25 and FY27 are partial. State contracts and cooperatives are lawful without a bid, so each line is a question to ask. "
          "PSE&G is left out: regulated utility service is exempt from bidding (N.J.S.A. 40A:11-5 and 18A:18A-5).", "",
          "| Vendor | Body | Amounts by year | What was found |", "|---|---|---|---|"]
    partly = {("cdw", "BOE"), ("cdw", "BOC")}
    seen = {
        ("franks", "BOC"): "None. Five payments make up nearly all of it. Two are for exactly $48,479.86 on different purchase orders (25-03050, October 7, 2025; 25-04402, September 1, 2026). They may be two vehicles; the lists don't say.",
        ("interstate_equip", "BOE"): "None, and the firm isn't on the board's yearly contract lists. The purchase orders are for many separate school bus repairs.",
        ("amazon", "BOC"): "None. Many small orders; the largest payment is $5,961.63.",
    }
    for v in rank:
        for body, label in (("BOE", "School board"), ("BOC", "Township")):
            years = big[v, body]
            if v != "pseg" and max(years.values()) > THRESHOLD and ((v, body) not in how or (v, body) in partly):
                note = "Awards cover only part: " + how[v, body]["note"] if (v, body) in partly else seen.get((v, body), "None")
                o.append(f"| {al.vendors[v]['name']} | {label} | {'; '.join(f'{y} {money(a)}' for y, a in sorted(years.items()))} | {cell(note)} |")
    o += ["", "## By service type you asked about", "",
          "| Type | Shared vendors |", "|---|---|"]
    for label, test in (("Legal", "Legal"), ("Auditing", "Auditing"), ("Engineering", "Engineering"), ("IT", "IT"), ("Construction", "Construction"), ("Facilities", "Facilities")):
        names = [f"{al.vendors[v]['name']} ({money(school[v] + township[v])})" for v in rank if al.vendors[v]["service"].startswith(test)]
        o.append(f"| {label} | {'; '.join(names) or 'None found. No engineering firm is on both bill lists.'} |")
    o += ["", "## Award evidence", "", "| Vendor | Body | Method | Words on the page | Source | Note |", "|---|---|---|---|---|---|"]
    order = {v: i for i, v in enumerate(rank)}
    for a in sorted(awards, key=lambda a: (order[a["vendor_id"]], a["body"])):
        o.append(f"| {al.vendors[a['vendor_id']]['name']} | {'School board' if a['body'] == 'BOE' else 'Township'} | {a['method']} | \"{cell(a['quote'])}\" | {link(a)} | {cell(a['note'])} |")
    o += ["", "## Names joined on more than an exact match", "", "| Vendor | School lists print | Township lists print | Match | Basis |", "|---|---|---|---|---|"]
    for v in rank:
        x = al.vendors[v]
        if x["tier"] != "exact":
            o.append(f"| {x['name']} | {'; '.join(x['printed_on_school_lists'])} | {'; '.join(x['printed_on_township_lists'])} | {x['tier']} | {cell(x['basis'])} |")
    o += ["", "## Similar names kept apart", "", "| Name | Name | Why |", "|---|---|---|"] + [f"| {a['a']} | {a['b']} | {a['why']} |" for a in al.apart]
    o += ["", "## Limits", "",
          "- **Reprinted checks.** 227 checks worth $6,875,872.77 are printed on two consecutive school bill lists (February/March 2026 and July/August 2026). Each is counted once here. The lists show them twice; they don't show them paid twice.",
          "- **One batch without names.** Batch BAT001 (September 29, 2025, $1,963,549.36) leaves $726,166.30 in purchase orders whose payee isn't printed, so some school totals may be low.",
          "- **One Township list.** One 2026 Township bill list doesn't match its stated total, so a few Township figures may be off.",
          "- **Left out.** Government bodies, payroll pass-throughs, debt service and two private individuals whose names are on both lists."]
    (OUT / "05_shared_vendors.md").write_text("\n".join(o) + "\n")
    return total_s, total_t, len(rank)


SECTIONS = {
    "A": ("Shared services and money between the two bodies", "Topic"),
    "B": ("Joint Meetings", "Meeting"),
    "C": ("Leases and property", "Property"),
    "D": ("Control weaknesses", "Raised by"),
    "E": ("Budget transfers tied to these items (Appendix D)", "Agenda"),
}


def facts_report(con):
    facts = read("shared_service_facts.csv")
    check_quotes(con, facts)
    o = ["# 6. Shared services, Joint Meetings, leases and control weaknesses", "",
         "Each row quotes the page it cites. Notes are mine. `08_mention_index.csv` lists every page in both portals for 2025–2026 where one of these topics comes up, found by fixed search terms.", "",
         "**What stands out**", "",
         "- **777 Bloomfield Avenue.** The school board pays the Township $220,000 a year. The lease isn't posted. Its length and rate appear only in the school audit: 3%, ending July 1, 2033. The Township says the building's remaining debt, now about $7.75 million, moves to the school district in 2032. No school board record found mentions that.",
         "- **Crossing guards.** The school board paid $300,000 in April 2025, then stopped. No agreement or vote was found on either side.",
         "- **Repeat audit finding.** The State Monitor's October slide says there were none. The final audit, dated December 1, 2026, repeats the payroll ledger finding.",
         "- **No vendor is named.** The forensic deck describes missing contracts and quotes in the files reviewed but doesn't say whose. Nothing in it ties a vendor in report 5 to a finding."]
    for s, (title, first) in SECTIONS.items():
        o += ["", f"## {title}", "", f"| {first} | Words on the page | Source | Note |", "|---|---|---|---|"]
        o += [f"| {f['topic']} | \"{cell(f['quote'])}\" | {link(f)} | {cell(f['note'])} |" for f in facts if f["section"] == s]
    (OUT / "06_shared_services_leases_controls.md").write_text("\n".join(o) + "\n")


def missing_report():
    rows = read("missing_records.csv")
    o = ["# 7. Agreements and Joint Meetings with records missing from both portals", "",
         f"**{len(rows)} items.** For each, the *Missing from both* column names what neither the Township site nor the school board site posts. \"None found\" means not found in the posted files searched to December 24, 2026; the record may exist on paper. The last three rows are leases between the school board and a private landlord, listed because the user asked for underlying leases.", "",
         "| # | Item | Minutes or vote | Cost split | Agreement or lease | Missing from both | Ask for |", "|---:|---|---|---|---|---|---|"]
    o += [f"| {r['order']} | **{r['item']}** ({r['kind'].lower()}) | {cell(r['approval_or_minutes'])} | {cell(r['cost_split'])} | {cell(r['agreement_or_lease'])} | {cell(r['missing_from_both'])} | {cell(r['ask_for'])} |" for r in rows]
    o += ["", "## Missing from one portal only", "",
          "- **Township minutes, 2026.** Board of Commissioners minutes are posted only for January 6 and 20, February 3, March 17, June 16, July 7, and October 6 and 20.",
          "- **Township minutes, 2025.** March 18, August 19 and September 2 aren't posted.",
          "- **School minutes.** Not posted for December 1, 2025, or for April 13, May 4, September 28, October 5 and 26, November 2 and 16, and December 7 and 14, 2026. Some have a draft agenda."]
    (OUT / "07_missing_records.md").write_text("\n".join(o).replace("because the user asked for underlying leases", "for their underlying leases") + "\n")
    return len(rows)


def main():
    con = sqlite3.connect(f"file:{ROOT / 'data' / 'boc.sqlite3'}?mode=ro", uri=True)
    s, t, n = vendors_report(con, Aliases())
    facts_report(con)
    print(f"{n} shared vendors; school {money(s)}; Township {money(t)}; {missing_report()} items with missing records")


if __name__ == "__main__":
    main()
