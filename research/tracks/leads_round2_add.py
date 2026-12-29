"""Adds the leads round 2 findings (CN1-CN6) to FINDINGS.md, data/findings_index.csv and data/table_guide.csv. Run once."""
import csv, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = [
 ('CN1', "The Inglesino firm's partners gave Essex County joint-candidate committees $5,500 in 2020, $6,000 in 2021 and $3,000 in 2022, while the Board kept awarding the firm professional-service contracts under Ordinance 3403's $500 county limit", '$14,500 in gifts, 2020-2022', 'High on the gifts and awards; whether the ordinance covered these committees is open',
  'Outside + match', 'Medium', 'A county joint candidates committee may not count as a county political committee or PAC, and the firm may have been cleared by its sworn statement or a refund', "The firm's sworn statements under ORD 3403 Section 4 and any refunds under Section 5", 'Possible', 'High'),
 ('CN2', "Pennoni gave Essex County's joint-candidate committee $8,600 in 2020, and its 2021 and 2022 gifts reported only as \"Victory\" match that committee's receipts by amount, before its yearly reappointments as Township engineer", '$8,600 in 2020; $5,000 in 2021 and $4,100 in 2022 reported as Victory', 'High for 2020; medium for 2021-2022',
  'Outside + match', 'Medium', 'A county joint candidates committee may not count under the ordinance, and Pennoni may have been cleared by its sworn statement', "Pennoni's sworn statements under ORD 3403 Section 4 and any refunds", 'Possible', 'High'),
 ('CN3', "Law firms reported gifts to Tucci's committee in March 2024, but the committee dated them June 4, 2024, after the May 14 election, and first reported them in October", '$5,500 as the donors reported it', 'High on the dates; the reason is unknown',
  'Outside + match', 'Medium', 'A committee dates a gift when it receives or deposits the check, which can be later than the date the donor wrote it', "The committee's deposit records for March to June 2024", 'Possible', 'Medium'),
 ('CN4', "Two Rent Leveling Board members, Lori Ann Monaco and Stephen Tedesco, report rental income or rental property, and the code sets no landlord or tenant seats", '', 'On the record; no conflict shown',
  'Printed', 'Low', "Landlords may serve on rent boards, and no posted minutes show a matter involving a member's own property", 'Appointment resolutions and any recusal notices', 'Likely', 'Medium'),
 ('CN5', "The Essex County Democratic Committee paid the Nutley Democratic committee $2,500 in 2021, $2,400 in 2022 and $2,400 in 2023", '$7,300', 'On the record; routine party support',
  'Outside', 'Low', 'County parties routinely fund town committees before elections', "The Nutley Democratic committee's own reports", 'Likely', 'Medium'),
 ('CN6', "The library's bank reported deposits of $1.94 million to $2.81 million a year at Spencer Savings Bank, which is not on the Township's own list of depositories", '$1,944,229 to $2,814,490 a year', 'Weak; the library is a separate body',
  'Outside', 'Low', "The library adopts its own depository list, and Spencer is a local bank", "The library board's depository resolutions and audits", 'Likely', 'Low'),
]
p = os.path.join(HERE, 'FINDINGS.md'); t = open(p).read()
if '### Added in leads round 2' not in t:
    sec = ("\n### Added in leads round 2\n\nThis round followed the leads in the connection map: county party gifts under Ordinance 3403, gift dates, the Rent Leveling Board, county party payments and the library's deposits ([tracks/leads_round2.md](tracks/leads_round2.md)). CN2 adds to CONNECTIONS.md item 1, and CN3 adds to TR10.\n\n"
           "| | Finding | Amount | How strong |\n|---|---|---:|---|\n" + ''.join(f'| {a} | {b} | {c} | {d} |\n' for a, b, c, d, *_ in F))
    i = t.index('### Added in the fund flows review')
    t = t[:i] + sec.lstrip('\n') + '\n' + t[i:]
    open(p, 'w').write(t)
ip = os.path.join(HERE, 'data', 'findings_index.csv')
rows = list(csv.DictReader(open(ip))); cols = list(rows[0].keys())
have = {r['label'] for r in rows}
for a, b, c, d, rests, mat, fine, settle, ordi, grade in F:
    if a in have: continue
    r = {k: '' for k in cols}
    r.update(label=a, finding=b, amount=c, report='tracks/leads_round2.md', rests_on=rests, facts_sure=grade, matters=mat, might_be_fine_because=fine,
             what_would_settle_it=settle, ordinary_explanation=ordi, records_posted='', my_first_grade=grade)
    rows.append(r)
w = csv.DictWriter(open(ip, 'w', newline=''), fieldnames=cols); w.writeheader(); w.writerows(rows)
gp = os.path.join(HERE, 'data', 'table_guide.csv')
g = list(csv.DictReader(open(gp))); gc = list(g[0].keys())
new = [
 ('essex_committee_receipts.csv', 'Contributions from Nutley vendors, their people and related names to the Essex County Democratic Committee and its Victory joint candidates committees, from ELEC public search', 'by program, from ELEC committee contribution search, filtered to vendor and Nutley names'),
 ('essex_committee_payments_to_town_committees.csv', 'Payments by the Essex County Democratic Committee and its Victory committees to town party committees and Victory committees, from ELEC public search', 'by program, from ELEC committee expense search'),
 ('vendor_party_gifts_ord3403.csv', 'Pay-to-play gifts by Township vendors to Essex County party and Victory committees and Nutley candidates, with matches to Essex committee receipts', 'by program, from ELEC pay-to-play files and ELEC committee receipts'),
 ('donor_vs_committee_dates.csv', 'Gifts to commissioners as the donor reported them and as the committee reported them, with dates and sources', 'by hand, from ELEC pay-to-play files and committee reports'),
]
for fn, what, how in new:
    if any(r['file'] == fn for r in g): continue
    n = sum(1 for _ in csv.reader(open(os.path.join(HERE, 'data', fn)))) - 1
    g.append({'file': fn, 'rows': str(n), 'what_it_holds': what, 'used_in': 'tracks/leads_round2.md', 'how_made': how})
g.sort(key=lambda r: r['file'])
w = csv.DictWriter(open(gp, 'w', newline=''), fieldnames=gc); w.writeheader(); w.writerows(g)
print('ok', len(rows), len(g))
