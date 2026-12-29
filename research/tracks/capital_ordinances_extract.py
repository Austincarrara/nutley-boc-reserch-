#!/usr/bin/env python3
"""Fund-flows track, round 2: which capital ordinances sit idle, and since when.

Reads the "Schedule of Improvement Authorizations" (General Capital C-5, Water/Sewer Capital D-12) in the
audits for 2017 to 2025 with pdftotext -layout (the landscape tables are unreadable in the database's page
text). For each ordinance row it records the ordinance amount and the other amounts on the row. A row
whose other amounts are all the same number had no activity that year: that number is both its opening
and closing balance. Rows with activity are marked "moved". The script does not try to assign amounts to
columns, because column positions shift from page to page.

Writes capital_ordinance_balances.csv (one row per audit year, fund and ordinance) and prints the
ordinances idle in 2025 with the first year their balance stood at that amount.

Usage: python3 research/tracks/capital_ordinances_extract.py /path/to/audit/pdfs
"""
import csv, glob, os, re, subprocess, sys
SRC = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
NUM = re.compile(r'\(?\$?\s?\d[\d,]*\.\d{2}\)?')
money = lambda s: float(s.replace('$', '').replace(',', '').replace(' ', '').strip('()'))
def npages(pdf): return int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
rows = []
for pdf in sorted(glob.glob(os.path.join(SRC, 'undated_financial_20*_Audit_*.pdf'))):
    year = int(re.search(r'_(\d{4})_Audit', pdf).group(1))
    if year < 2015: continue
    for p in range(90, npages(pdf) + 1):
        t = subprocess.run(['pdftotext', '-layout', '-f', str(p), '-l', str(p), pdf, '-'], capture_output=True, text=True).stdout
        if year >= 2017:
            if 'SCHEDULE OF IMPROVEMENT AUTHORIZATIONS' not in t: continue
        else:
            # Round 3: the 2015 and 2016 audits are scans. Find the schedule by its (misread) title in the
            # text layer, then read the page again with Tesseract OCR, which gets the digits right.
            if not re.search(r'S\S{4,7}ULE OF IMPROVEMENT AUTHOR', t[:1500]): continue
            fund = 'Water/Sewer' if 'WATER' in t[:2000] else 'General'
            img = os.path.join('/tmp', f'cap_{year}_{p}')
            subprocess.run(['pdftoppm', '-r', '300', '-f', str(p), '-l', str(p), '-png', '-singlefile', pdf, img], check=True)
            t = subprocess.run(['tesseract', img + '.png', '-', '--psm', '6'], capture_output=True, text=True).stdout
            t = re.sub(r'^(\s*\d{4}):', r';', t, flags=re.M)
        fund = 'Water/Sewer' if 'WATER' in t[:2000] else 'General' if year >= 2017 else fund
        cur = None
        for l in t.split('\n'):
            m = re.match(r'^\s{0,3}(\d{4})[;,]?\s+(\S.*)$', l)
            if m:
                cur = {'ord': m.group(1), 'desc': re.split(r'\s{2,}', m.group(2).strip())[0], 'nums': [], 'date': ''}
                rows.append((year, fund, p, cur))
            elif re.match(r'^\s*\$?\s?[\d,]+\.\d{2}\s+\$', l) or re.search(r'^\s+Ref\.', l):
                cur = None
            if cur is None: continue
            d = re.search(r'\d{2}/\d{2}/\d{2}', l)
            if d and not cur['date']: cur['date'] = d.group(0)
            cur['nums'] += [money(x) for x in NUM.findall(l)]
out = []
for year, fund, p, r in rows:
    n = r['nums']
    if not n: continue
    amount, rest = n[0], n[1:]
    idle = len(rest) >= 1 and len(set(round(x, 2) for x in rest)) == 1
    out.append([year, fund, r['ord'], r['desc'], r['date'], f'{amount:.2f}', 'idle' if idle else 'moved', f'{rest[0]:.2f}' if idle else '', ' '.join(f'{x:.2f}' for x in rest), p])
dst = os.path.join(HERE, 'capital_ordinance_balances.csv')
with open(dst, 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['audit_year', 'fund', 'ordinance', 'description', 'ordinance_date', 'ordinance_amount', 'activity', 'idle_balance', 'other_amounts_on_row', 'audit_pdf_page']); w.writerows(out)
print(len(out), 'rows written to', dst)
