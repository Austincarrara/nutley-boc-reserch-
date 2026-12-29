#!/usr/bin/env python3
"""Fund-flows track: read the year-end balance sheets of every audit (2013 to 2025) from the database
and write research/tracks/fund_flows_balances.csv. Each value cites the audit file and page it came from.
Each audit prints two years side by side; a year's figure is taken from its own audit when that audit
prints it, otherwise from the next year's audit (prior-year column). Scanned audits have OCR noise; lines
whose amounts could not be read cleanly are skipped, never guessed.

Usage: python3 research/tracks/fund_flows_extract.py [path/to/boc.sqlite3]
"""
import csv, json, os, re, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__))
DB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'data', 'boc.sqlite3')
c = sqlite3.connect(f'file:{os.path.abspath(DB)}?mode=ro', uri=True)
def audits():
    return [r[0] for r in c.execute("select source_file from processed_files where source_file like 'undated_financial_%Audit%' order by source_file")]
def pages(f):
    return c.execute('select page_number,text from pages where source_file=? order by page_number', (f,)).fetchall()
TR = str.maketrans({'s':'5','S':'5','t':'1','r':'1','I':'1','l':'1','o':'0','O':'0','i':'1'})
MONEY = re.compile(r'^\(?\$?\(?[\d,]{1,12}\.\d{2}\)?$')
def parse_line(line):
    toks = line.split(); amts = []; i = len(toks)
    while i > 0:
        found = False
        for k in range(1, 5):
            if i - k < 0: break
            cand = ''.join(toks[i-k:i]).translate(TR).replace('$', '')
            if MONEY.match(cand) and (k == 1 or re.search(r'\d', toks[i-k])):
                amts.insert(0, float(cand.replace(',', '').replace('(', '-').replace(')', ''))); i -= k; found = True; break
        if not found: break
    label = re.sub(r'\s+(A|B|C|D|E|F|[A-D]-\d+[A-Z]?(;[A-D]-\d+)?)$', '', ' '.join(toks[:i])).strip(' $:')
    return label, amts
def balance_pages(f):
    for p, t in pages(f):
        if p > 60: break
        head = (t or '')[:300]
        if re.search(r'BALANCE SHEET|STATEMENTS? OF ASSETS', head, re.I) and not re.search('CONTENTS', head):
            fund = 'A' if 'CURRENT FUND' in head else 'B' if 'TRUST' in head else 'C' if 'GENERAL CAPITAL' in head else 'D' if 'WATER' in head else 'A?'
            yield p, fund, t
ROWS = []
for f in audits():
    y = int(re.search(r'(\d{4})_Audit', f).group(1))
    if y < 2013: continue
    for p, fund, t in balance_pages(f):
        for line in t.split('\n'):
            lab, am = parse_line(line)
            if len(am) >= 2 and re.search('[A-Za-z]{3}', lab):
                ROWS.append((y, p, fund, lab, am[-2], am[-1], f))
ACCOUNTS = [  # (fund, account name used here, pattern on the printed label)
 ('Current', 'Due General Capital Fund (owed by Current Fund)', 'A', r'^Due General Capital'),
 ('Current', 'Due Other Trust Funds (owed by Current Fund)', 'A', r'^Due Other Trust'),
 ('Current', 'Due Water Utility Capital Fund (owed by Current Fund)', 'A', r'^Due Water Utility Cap'),
 ('Current', 'Fund balance (surplus)', 'A', r'^Fund Balance'),
 ('Current', 'Special emergency authorization (deferred charge)', 'A', r'Special Emergency'),
 ('Current', 'Reserve: dissolution of Nutley Volunteer Emergency Rescue Squad', 'A', r'Dissolution'),
 ('Current', 'Reserve: sale of municipal assets', 'A', r'Sale of Municipal'),
 ('Current', 'Reserve: master plan review', 'A', r'Master Plan'),
 ('Current', 'Reserve: revaluation of property', 'A', r'Revaluation'),
 ('Current', 'Reserve: purchase of fire truck, insurance proceeds', 'A', r'Fire Truck'),
 ('Current', 'Grant reserve: recycling tonnage', 'A', r'Recycling Tonnage'),
 ('Current', 'Grant reserve: SAFER', 'A', r'SAFER'),
 ('Current', 'Grant reserve: safety achievement award', 'A', r'Safety Achievement'),
 ('Current', 'Grant reserve: body worn camera', 'A', r'Body Worn'),
 ('Current', 'Grant reserve: bullet proof vest', 'A', r'Bullet'),
 ('Current', 'Grant reserve: Clean Communities', 'A', r'Clean Communities'),
 ('Trust', 'Sealer of Weights & Measures', 'B', r'Sealer'),
 ("Trust", "Mayor's Wellness Program", 'B', r'Wellness'),
 ('Trust', 'Municipal Alliance Program', 'B', r'Municipal Alliance'),
 ('Trust', 'Community Environmental Health Act', 'B', r'Environmental Health'),
 ('Trust', 'Unemployment insurance', 'B', r'Unemployment'),
 ('Trust', 'Tax sale premiums', 'B', r'Tax Sale Premium'),
 ('Trust', 'Recreation commission fees', 'B', r'Recreation'),
 ('Trust', 'Affordable housing (COAH)', 'B', r'COAH|Affordable'),
 ('Trust', 'Police outside duty', 'B', r'Police Outside|Outside Duty'),
 ('General Capital', 'Due Current Fund (owed to General Capital)', 'C', r'^Due Current Fund'),
 ('General Capital', 'Grant receivable: Federal Repetitive Flood Claims', 'C', r'Repetitive Flood'),
 ('General Capital', 'Grant receivable: NJ Dept. of Transportation', 'C', r'Transportation'),
 ('General Capital', 'Reserve: economic development project', 'C', r'Economic Development'),
 ('General Capital', 'Reserve: paving', 'C', r'Paving'),
 ('General Capital', 'Reserve: fiber optics', 'C', r'Fiber'),
 ('General Capital', 'Reserve: local improvements', 'C', r'Local Improvements'),
 ('General Capital', 'Reserve: redesign of Nutley streets', 'C', r'Redesign'),
 ('General Capital', 'Reserve: payment of debt service', 'C', r'Payment of Debt'),
]
out = []
for fund_name, name, fund, pat in ACCOUNTS:
    got = {}
    for y, p, fd, lab, cur, prior, f in sorted(ROWS, key=lambda r: -r[0]):
        if not (fd == fund or (fund == 'A' and fd == 'A?')) or not re.search(pat, lab, re.I): continue
        got[y] = (cur, f, p)                       # own audit wins (rows are sorted newest first, so overwrite)
        got.setdefault(y - 1, (prior, f, p))
    for y in sorted(got):
        v, f, p = got[y]
        out.append((fund_name, name, y, f'{v:.2f}', f, p))
dst = os.path.join(HERE, 'fund_flows_balances.csv')
with open(dst, 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['fund', 'account', 'december_31', 'amount', 'audit_file', 'audit_page']); w.writerows(out)
print(len(out), 'rows written to', dst)
