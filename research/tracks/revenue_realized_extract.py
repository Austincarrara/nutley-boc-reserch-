"""Round 3: Current Fund Statement of Revenue (audit schedule A-2), every line, 2009-2025.

Usage: python3 revenue_realized_extract.py <folder with the audit PDFs> [out.csv]
Reads each audit with pdftotext -layout, finds the A-2 pages, and assigns each amount to the
Budget / Added by N.J.S.A. 40A:4-87 / Realized / Excess or Deficit column by its right edge.
Writes revenue_realized.csv with the PDF page of every row. Scanned audits before 2018 have
reading errors; amounts are cleaned with the same character map as fund_flows_extract.py, and a
row is flagged 'check' when Budget + Added and Realized do not agree with the Excess/Deficit column.
"""
import csv, glob, os, re, subprocess, sys
SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'revenue_realized.csv')
TR = str.maketrans({'s':'5','S':'5','t':'1','r':'1','I':'1','l':'1','o':'0','O':'0','i':'1','Q':'0','\\':'1'})
NUM = re.compile(r"[\$s]?\s?[\dIltrsSoOQ\\][\dIltrsSoOQ\\ ,\.']{2,16}\.[\dIltrsSoOQ\\ ']{1,3}\d?[\dslI]?")
def amount(tok):
    t = tok.translate(TR).replace('$','').replace(' ','').replace("'",'').replace(',','')
    m = re.match(r'^(\d+)\.(\d{2})$', t)
    if not m:
        m2 = re.match(r'^(\d+)\.(\d+)\.(\d{2})$', t)   # 227.366.30 style
        if m2: return float(m2.group(1)+m2.group(2)+'.'+m2.group(3))
        return None
    return float(t)
def cols_from_header(lines, i):
    # header lines around i contain Budget ... Realized ... Excess/Deficit
    pos = {}
    for l in lines[max(0,i-3):i+1]:
        for name, pat in [('budget', r'Budget'), ('added', r'4-87|40A'), ('realized', r'Realized'), ('excess', r'Deficit|Excess')]:
            m = None
            for m in re.finditer(pat, l): pass
            if m and name not in pos:
                pos[name] = m.end()
    return pos
rows = []
for pdf in sorted(glob.glob(os.path.join(SRC, '*Audit*.pdf'))):
    year = re.search(r'_(20\d\d)_Audit', pdf).group(1)
    txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    pages = txt.split('\f')
    section = ''
    for pno, pg in enumerate(pages, 1):
        if pno > 45: break
        head = pg[:900]
        if not re.search(r'STATEMENT OF REVENUE', head, re.I) or re.search(r'UTILITY|WATER|CONTENTS|TRUST', head, re.I):
            continue
        lines = pg.split('\n')
        hi = next((k for k, l in enumerate(lines) if 'Realized' in l), None)
        if hi is None: continue
        pos = cols_from_header(lines, hi)
        if 'realized' not in pos: continue
        for l in lines[hi+1:]:
            if not l.strip(): continue
            nums = []
            for m in NUM.finditer(l):
                v = amount(m.group(0))
                if v is not None and m.start() > 25:
                    nums.append((m.end(), v, m.start()))
            if not nums:
                if not re.search(r'\d', l): section = l.strip().rstrip(':')
                continue
            label = l[:nums[0][2]].strip(' $s.:')
            flag_def = '*' in l[nums[-1][0]:] or '+' in l[nums[-1][0]:]
            rec = {'budget':None,'added':None,'realized':None,'excess':None}
            for end, v, st in nums:
                best = min(pos, key=lambda k: abs(pos[k]-end))
                if rec[best] is None: rec[best] = v
            b = (rec['budget'] or 0) + (rec['added'] or 0); r = rec['realized'] or 0; e = rec['excess'] or 0
            ok = abs(abs(r - b) - e) < 0.02 or (e == 0 and abs(r-b) < 0.02)
            # deficit sign: realized below budget
            diff = round(r - b, 2) if rec['realized'] is not None else (-e if e else None)
            rows.append({'year': year, 'pdf_page': pno, 'section': section, 'label': label,
                         'budget': rec['budget'], 'added_40A_4_87': rec['added'], 'realized': rec['realized'],
                         'excess_or_deficit_printed': rec['excess'], 'realized_minus_budget': diff,
                         'deficit_marked': 'yes' if flag_def else '', 'check': '' if ok else 'check',
                         'file': os.path.basename(pdf)})
with open(OUT, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows ->', OUT)
