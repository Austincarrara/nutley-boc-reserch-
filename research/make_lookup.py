"""Writes LOOK_UP.md from data/findings_index.csv. Run it after the index changes: python3 make_lookup.py"""
import csv, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = sorted(csv.DictReader(open(os.path.join(HERE, 'data', 'findings_index.csv'))), key=lambda r: int(r['rank']))
TOPICS = [
    ('777 Bloomfield Avenue, the Roche site and the data center', r'777|Roche|Prism|data center|Metro Boulevard|medical school|Kingsland'),
    ('Franklin Avenue, parks and other land', r'warehouse|Master Plan|\bpool\b|Franklin|Owens Park|Glotzbach|DeMuro|\bpark\b|tower|Windsor|condemn|redevelop|Zoning|apartment|land\b|lots?\b'),
    ('Water, sewer and flooding', r'water|sewer|flood'),
    ('Storms and emergencies', r'\bIda\b|storm|emergency|snow'),
    ('Campaign gifts', r'\bgifts?\b|\bgave\b|donor|campaign|contribut'),
    ('Housing', r'housing|affordable|lead-paint|rental'),
    ('Police, fire and ambulances', r'police|fire|ambulance|squad|opioid'),
    ('Pay, pensions and health coverage', r'\bpay\b|payroll|overtime|longevity|pension|health|leave|salary'),
    ('Taxes, budget, debt and savings', r'tax|budget|debt|surplus|savings|reserve|borrow|bond|audit|aid\b|fund|set aside'),
    ('Contracts, bids and purchases', r'contract|bid|vendor|order|price|purchas|invoice|payment|paid|bill list|firm'),
    ('Votes, meetings and missing records', r'vote|voted|minutes|agenda|closed|posted|notice|abstain|absent|meeting|resolution|disclos|recording'),
]
PEOPLE = [('Commissioner Evans', r'\bEvans'), ('Mayor Kelly', r'\bKelly'), ('Commissioner Petracco', r'Petracco'), ('Commissioner Scarpelli', r'Scarpelli'), ('Commissioner Tucci', r'\bTucci')]
PLACES = [('777 Bloomfield Avenue', r'777'), ('Advanced Mechanical', r'Advanced Mechanical|heating firm|heating order|storm heating|a no-bid emergency'), ('Affordable housing fund', r'housing fund|affordable'), ('Cifelli & Son', r'Cifelli & Son'), ('Franklin Avenue', r'Franklin'),
          ('Garbage and recycling', r'garbage|recycling|dump|rubbish'), ('Law firms', r'law firm|lawyer|attorney'), ('Medical school', r'medical school'), ('Metro Boulevard towers', r'Metro'), ('Owens Park', r'Owens'), ('Rescue squad', r'rescue squad|the squad'), ('Roche site', r'Roche|Prism|data center'), ('School board', r'school board|schools\b'), ('Pool club on Harrison Street', r'\bpool\b'), ('Washington Avenue warehouse', r'warehouse')]
# summaries that only make sense next to their neighbours, reworded to stand alone
ALONE = {
    'M': 'Petracco abstained seven times on contracts for the C. Walter Searle insurance agency over a business tie, then voted yes 12 times',
    'RRRRRRRR': 'Asked about Zoning Board member David Scheidel and heating firm Advanced Mechanical, Tucci said the work came "through a public bid". The biggest order came from a no-bid emergency, and that night\'s bill list paid part of it',
    'QQQQQQQQ': 'Tucci appointed David Scheidel, head of heating firm Advanced Mechanical, to the Zoning Board. The Township paid the firm about ten times as much per year while Scheidel sat there',
    'DDDDDDDD': 'Evans said the Board deliberately "stayed quiet" about the Franklin Avenue land so it would carry no affordable housing',
    'HHHHHHHH': 'I found no Board vote putting the private Franklin Avenue lots in the redevelopment area',
    'S': 'Besides the labor law firm, three more firms gave to a commissioner and were later described as having made no reportable gifts',
    '6': 'Tucci abstained on one contract for the Inglesino law firm and voted yes on two others the same night',
}
NAME_ONLY = {'H'}   # rests on a matching name alone
for _r in ROWS: _r['finding'] = ALONE.get(_r['label'], _r['finding'])
def slug(h): return re.sub(r'[^\w\- ]', '', re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', h).lower()).strip().replace(' ', '-')
_text = {}
def link(r):
    f = r['report']; t = _text.setdefault(f, open(os.path.join(HERE, f)).read())
    m = re.search(r'(?m)^#+ (' + re.escape(r['label']) + r'\. .*)$', t)
    return f + ('#' + slug(m[1]) if m else '')
def line(r): return f"- {r['finding'].replace('|', '/')}" + ('' if r['finding'].endswith('.') else '.') + f" [Read more]({link(r)}) ({r['label']}, rank {r['rank']}{', **a name match only, not confirmed**' if r['label'] in NAME_ONLY else ', *facts not firm yet*' if r['facts_sure'] == 'Low' else ''})"
def main():
    o = ['# Look it up', '', f'All {len(ROWS)} findings in plain words, sorted by person, place and topic. The strongest come first in each list.', '',
         '- **On a computer:** press Ctrl+F (Command+F on a Mac) and type a name.', "- **On a phone:** use your browser's Find in Page.",
         '- **For a name that isn\'t here:** open [`data/connections.csv`](data/connections.csv) and search inside it. GitHub\'s own search box only covers the project\'s main branch, and this folder isn\'t there yet.', '',
         'The letters after each finding are its code. The rank runs from 1 (look here first) down. [What the ranks mean](START_HERE.md#how-to-read-a-grade).', '', '## Commissioners', '',
         "A finding is listed here if its one-line summary names the commissioner. Findings about the whole Board are under the topics below.", '']
    for n, p in PEOPLE:
        x = [r for r in ROWS if re.search(p, r['finding'])]; o += [f'### {n}', ''] + ([line(r) for r in x] or ['- None by name.']) + ['']
    o += ['## Companies, places and groups', '']
    for n, p in PLACES:
        x = [r for r in ROWS if re.search(p, r['finding'], re.I)]
        if x: o += [f'### {n}', ''] + [line(r) for r in x] + ['']
    o += ['## Every finding, by topic', '', 'Each finding appears once here.', '']
    left = list(ROWS); groups = []
    for n, p in TOPICS:
        x = [r for r in left if re.search(p, r['finding'], re.I)]; left = [r for r in left if r not in x]; groups.append((n, x))
    if left: groups.append(('Everything else', left))
    for n, x in groups: o += [f'### {n}', ''] + [line(r) for r in x] + ['']
    open(os.path.join(HERE, 'LOOK_UP.md'), 'w').write('\n'.join(o).rstrip() + '\n')
    print([(n, len(x)) for n, x in groups], sum(len(x) for _, x in groups))
if __name__ == '__main__': main()
