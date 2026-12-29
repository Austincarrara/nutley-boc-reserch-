"""Adds the ownership review's findings (OW1-OW4) to FINDINGS.md, data/findings_index.csv and data/table_guide.csv. Run once."""
import csv, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = [
 ('OW1', "Tucci voted yes on a tax refund that sent $9,256.33 to 12 units of 800 Bloomfield Avenue, which his brother's investor group bought in December 2023. He later abstained on a refund to its 777 Nutley, LLC", '$9,256.33 of $16,661.10', 'High on the facts; the ordinary explanation is likely',
  'Printed + recording + match', 'Medium', 'Overpayment refunds are routine, and the money may have gone to Roche or a title company that paid twice at closing', 'The RES 223-24 refund checks with payee names', 'Likely', 'High'),
 ('OW2', "The lenders' SEC filing says Ralph Lauren's building owes the greater of a minimum or 11.92% of gross revenue. On the revenue they counted, that's more than the audits show collected in 2021 and 2025", '$61,673 to $111,907 a year', 'Medium on the facts; the ordinary explanation is possible',
  'Outside + math', 'Medium', 'The agreement may count only base rent, and a $2.5 million rent offset lowered 2021 revenue', "The financial agreement's definition of gross revenue and the owner's yearly audited statements", 'Possible', 'Medium'),
 ('OW3', 'Evans told the public in August 2022 that Robert Grogan had bought into Diamond Spring. Tucci seconded its agreement in 2023, and five months later Grogan and Gerard Tucci bought three Roche properties in one day', '$3,500,000 for three properties', 'High on the facts; the ordinary explanation is possible',
  'Printed + outside + match', 'Medium', 'Investors often partner on more than one deal, and nothing ties Gerard Tucci to Diamond Spring', "The LLCs' formation papers and member lists, and the date of the Roche contract", 'Possible', 'High'),
 ('OW4', "The post-office box on the 777 and Diamond Spring ownership forms gets the tax bills for 16 parcels in six towns", '16 parcels', 'Medium on the facts; the ordinary explanation is likely',
  'Outside + match', 'Low', 'A box can have more than one user, and owning property elsewhere is normal', 'Deed searches at the Essex, Morris and Ocean registers', 'Likely', 'Medium'),
]
p = os.path.join(HERE, 'FINDINGS.md'); t = open(p).read()
if '### Added in the ownership review' not in t:
    sec = ("\n### Added in the ownership review\n\nThis review traced the owners, lenders and mailing addresses behind the companies in Township deals, using the State's parcel layer, SEC filings and Township records ([tracks/ownership.md](tracks/ownership.md)). OW3 adds to ZZZ.\n\n"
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
    r.update(label=a, finding=b, amount=c, report='tracks/ownership.md', rests_on=rests, facts_sure=grade, matters=mat, might_be_fine_because=fine,
             what_would_settle_it=settle, ordinary_explanation=ordi, records_posted='', my_first_grade=grade)
    rows.append(r)
w = csv.DictWriter(open(ip, 'w', newline=''), fieldnames=cols); w.writeheader(); w.writerows(rows)
gp = os.path.join(HERE, 'data', 'table_guide.csv')
g = list(csv.DictReader(open(gp))); gc = list(g[0].keys())
if not any(r['file'] == 'ownership_links.csv' for r in g):
    n = sum(1 for _ in csv.reader(open(os.path.join(HERE, 'data', 'ownership_links.csv')))) - 1
    g.append({'file': 'ownership_links.csv', 'rows': str(n), 'what_it_holds': 'Owners, managers, lenders, sellers and shared mailing addresses behind the companies in Township deals, each with its public source', 'used_in': 'tracks/ownership.md', 'how_made': 'by hand, from Township records, the State parcel layer (MOD-IV) and SEC filings'})
    g.sort(key=lambda r: r['file'])
    w = csv.DictWriter(open(gp, 'w', newline=''), fieldnames=gc); w.writeheader(); w.writerows(g)
print('ok', len(rows))
