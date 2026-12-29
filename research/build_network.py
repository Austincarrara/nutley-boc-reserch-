#!/usr/bin/env python3
"""Build the connection map (entity network) for the Nutley BoC research.

Reads the research database (data/boc.sqlite3, read-only), tables in research/data and the
ELEC pay-to-play exports (/workspace/elec-p2p, optional), and writes
research/data/network_nodes.csv and research/data/network_edges.csv.
Every edge carries a citation (file and page, row, or URL).

Matching rules
- Firms: names are reduced to a key (upper case, punctuation and Inc/LLC/Co/etc. removed).
  Identical keys merge (basis "firm name key"). A truncated bill-list name that is a prefix of a
  known firm key (10+ letters) is linked, not merged, as "possible".
- People: never merged on name alone across sources. Within one source a person is one node.
  Across sources two person records merge only when a second identifier agrees (same employer
  or firm on both records). Otherwise they are joined by a "possibly_same_as" edge, confidence
  "possible". Jr/Sr/II/III suffixes must agree.
"""
import csv, sqlite3, re, os, glob, collections, json, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, '..', 'data', 'boc.sqlite3')
P2P = '/workspace/elec-p2p'
con = sqlite3.connect(f'file:{os.path.abspath(DB)}?mode=ro', uri=True)
q = lambda s, *a: con.execute(s, a).fetchall()
D = lambda f: os.path.join(HERE, 'data', f)

SUFFIX = r'\b(INCORPORATED|INC|LLC|L L C|LLP|PLLC|PC|P C|PA|P A|CORP|CORPORATION|CO|COMPANY|LTD|LP|THE|ESQ|ESQUIRE|T A|DBA|D B A)\b'
def fkey(name):
    s = (name or '').upper().replace('&', ' AND ').replace('+', ' AND ')
    s = re.sub(r'[^A-Z0-9 ]', ' ', s)
    s = re.sub(SUFFIX, ' ', s); s = re.sub(r'\bAND\b', ' ', s)
    return re.sub(r'\s+', '', s)

PSUF = {'JR', 'SR', 'II', 'III', 'IV'}
PTITLE = {'MR', 'MRS', 'MS', 'DR', 'ESQ', 'HON', 'M', 'REV'}
def pparts(name):
    s = re.sub(r'\d+', ' ', name or '').upper().replace('.', ' ').replace(',', ' ')
    toks = [t for t in re.sub(r'[^A-Z\' -]', ' ', s).split() if t]
    suf = [t for t in toks if t in PSUF]
    toks = [t for t in toks if t not in PSUF and t not in PTITLE]
    toks = [t for i, t in enumerate(toks) if len(t) > 1 or i == 0]   # drop middle initials
    if len(toks) < 2: return None
    return toks[0], toks[-1], (suf[0] if suf else '')
def pkey(name):
    p = pparts(name)
    return None if not p else f'{p[0]} {p[1]}' + (f' {p[2]}' if p[2] else '')
def title(s):
    s = re.sub(r'\s+', ' ', (s or '').strip())
    return s.title() if s.isupper() else s

PUBLIC = re.compile(r'\b(TOWNSHIP|TWP|BOROUGH|CITY OF|COUNTY|BOARD OF ED|BD OF ED|SCHOOL|STATE OF|COMMISSION|AUTHORITY|POLICE|FIRE DEPT|PVSC|DEPARTMENT|DEPT|NJ TRANSIT|UNIVERSITY|COLLEGE|SHERIFF|JUDICIARY|SUPERIOR COURT|STATE POLICE|PORT AUTH|U S POSTAL|USPS|FEDERAL|PUBLIC LIBRARY)\b')
SKIP_EMP = re.compile(r'^(SELF|SELF EMPLOYED|SELFEMPLOYED|RETIRED|NONE|N A|NA|HOMEMAKER|UNEMPLOYED|NOT EMPLOYED|STUDENT|INFORMATION REQUESTED|REQUESTED|DISABLED|OWNER|UNKNOWN)?$')

nodes = {}
edges = collections.OrderedDict()
def node(nid, label, typ, source, **at):
    n = nodes.get(nid)
    if not n:
        n = nodes[nid] = {'id': nid, 'label': label, 'type': typ, 'themes': set(), 'sources': [], 'attrs': {}}
    if source and source not in n['sources'] and len(n['sources']) < 6: n['sources'].append(source)
    for k, v in at.items():
        if v not in (None, ''): n['attrs'][k] = v
    return nid
def edge(a, b, typ, citation, amount=None, date='', confidence='documented', note='', basis=''):
    if not a or not b or a == b: return None
    k = (a, b, typ)
    e = edges.get(k)
    if not e:
        e = edges[k] = {'source': a, 'target': b, 'type': typ, 'amount': 0.0, 'count': 0, 'first_date': '', 'last_date': '',
                        'confidence': confidence, 'match_basis': basis, 'citations': [], 'note': note}
    e['count'] += 1
    if amount: e['amount'] += float(amount)
    if date:
        if not e['first_date'] or date < e['first_date']: e['first_date'] = date
        if not e['last_date'] or date > e['last_date']: e['last_date'] = date
    if citation and citation not in e['citations']: e['citations'].append(citation)
    order = ['documented', 'probable', 'possible']
    if order.index(confidence) > order.index(e['confidence']): e['confidence'] = confidence
    if note and note not in e['note']: e['note'] = (e['note'] + '; ' + note).strip('; ')
    return e

# ---------- officials ----------
OFF = {'TUCCI': 'Mauro G. Tucci', 'EVANS': 'Thomas J. Evans', 'SCARPELLI': 'Joseph P. Scarpelli', 'PETRACCO': 'Alphonse Petracco',
       'KELLY': 'John V. Kelly III', 'ROGERS': 'Steven L. Rogers', 'COCCHIOLA': 'Joanne Cocchiola', 'ORECHIO': 'Carmen A. Orechio'}
for k, (person, sf, pg) in {r[0]: r[1:] for r in q('select member_key,person,source_file,page_number from member_terms')}.items():
    node('O:' + k, OFF.get(k, person), 'official', f'{sf} p.{pg}', role='Commissioner (member_terms)')
TWP = node('B:TOWNSHIPOFNUTLEY', 'Township of Nutley', 'public_body', 'bill lists 2016-2026 (payments table)')
node('B:NUTLEYBOE', 'Nutley Board of Education', 'public_body', 'ELEC pay-to-play filings')

# ---------- firms (one index) ----------
firm_by_key = {}
ALIAS = [  # (key prefix, node id, label) for public bodies written many ways
 ('TOWNSHIPOFNUTLEY', 'B:TOWNSHIPOFNUTLEY', 'Township of Nutley'), ('NUTLEYTOWNSHIP', 'B:TOWNSHIPOFNUTLEY', 'Township of Nutley'),
 ('NUTLEYTWP', 'B:TOWNSHIPOFNUTLEY', 'Township of Nutley'), ('TOWNOFNUTLEY', 'B:TOWNSHIPOFNUTLEY', 'Township of Nutley'),
 ('NUTLEYBOARDOFED', 'B:NUTLEYBOE', 'Nutley Board of Education'), ('NUTLEYBOE', 'B:NUTLEYBOE', 'Nutley Board of Education'),
 ('NUTLEYBDOFED', 'B:NUTLEYBOE', 'Nutley Board of Education'), ('NUTLEYPUBLICSCHOOL', 'B:NUTLEYBOE', 'Nutley Board of Education'),
 ('NUTLEYHIGHSCHOOL', 'B:NUTLEYBOE', 'Nutley Board of Education'), ('BOARDOFEDUCATIONNUTLEY', 'B:NUTLEYBOE', 'Nutley Board of Education'),
 ('NUTLEYSCHOOL', 'B:NUTLEYBOE', 'Nutley Board of Education'),
 ('NUTLEYFREEPUBLICLIBRARY', 'B:NUTLEYLIBRARY', 'Nutley Free Public Library'), ('NUTLEYPUBLICLIBRARY', 'B:NUTLEYLIBRARY', 'Nutley Free Public Library'),
 ('PASSAICVALLEYSEW', 'B:PASSAICVALLEYSEWERAGECOMMISSION', 'Passaic Valley Sewerage Commission'), ('PVSC', 'B:PASSAICVALLEYSEWERAGECOMMISSION', 'Passaic Valley Sewerage Commission'),
 ('TOWNSHIPOFBELLEVILLE', 'B:BELLEVILLETOWNSHIP', 'Township of Belleville'), ('BELLEVILLETOWNSHIP', 'B:BELLEVILLETOWNSHIP', 'Township of Belleville'), ('BELLEVILLETWP', 'B:BELLEVILLETOWNSHIP', 'Township of Belleville'),
 ('ESSEXCOUNTY', 'B:ESSEXCOUNTY', 'County of Essex'), ('COUNTYOFESSEX', 'B:ESSEXCOUNTY', 'County of Essex'),
]
EXACT_ALIAS = {'BELLEVILLE': ('B:BELLEVILLETOWNSHIP', 'Township of Belleville'), 'NUTLEY': ('B:TOWNSHIPOFNUTLEY', 'Township of Nutley'),
               'ESSEX': ('B:ESSEXCOUNTY', 'County of Essex'), 'NUTLEYPOLICEDEPT': ('B:TOWNSHIPOFNUTLEY', 'Township of Nutley'),
               'NUTLEYPOLICEDEPARTMENT': ('B:TOWNSHIPOFNUTLEY', 'Township of Nutley'), 'NUTLEYFIREDEPARTMENT': ('B:TOWNSHIPOFNUTLEY', 'Township of Nutley')}
def firm(name, source, typ='firm', **at):
    k = fkey(name)
    if len(k) < 3 or k in ('VARIOUS', 'RENTAL', 'NONE', 'SELF'): return None
    hit = EXACT_ALIAS.get(k) or next(((a[1], a[2]) for a in ALIAS if k.startswith(a[0])), None)
    if hit: return node(hit[0], hit[1], 'public_body', source, **at)
    if k.startswith(('LAWFIRMOFPIRO', 'PIROZINNA')): k = 'PIROZINNACIFELLIPARISGENITEMPO'
    elif k.startswith('LAWFIRMOF'): k = k[9:]
    elif k.startswith('INGLESINO'): k = 'INGLESINO'
    v = vendor_of(k) if patterns else None
    if v: return node(v, nodes[v]['label'], nodes[v]['type'], source, **at)
    if k in firm_by_key:
        nid = firm_by_key[k]; node(nid, nodes[nid]['label'], nodes[nid]['type'], source, **at); return nid
    if PUBLIC.search(' ' + re.sub(r'[^A-Z ]', ' ', name.upper()) + ' ') and typ == 'firm': typ = 'public_body'
    nid = ('B:' if typ == 'public_body' else 'F:') + k
    firm_by_key[k] = nid
    return node(nid, title(name), typ, source, **at)
patterns = []

# curated vendors: vendor_spend_by_year.csv patterns
VS = list(csv.DictReader(open(D('vendor_spend_by_year.csv'))))
_pat = []
for v in VS:
    nid = firm(v['vendor'], 'data/vendor_spend_by_year.csv', what=v['what'])
    for p in v['vendor_keys'].split(';'):
        p = p.strip()
        if p: _pat.append((p.rstrip('*'), p.endswith('*'), nid))
_pat.sort(key=lambda x: -len(x[0])); patterns.extend(_pat)
for k in ('INGLESINO', 'PIROZINNACIFELLIPARISGENITEMPO'):
    hit = [n for p, st, n in patterns if k.startswith(p) or p.startswith(k[:8])]
    if hit: firm_by_key[k] = hit[0]
def vendor_of(vkey):
    for p, star, nid in patterns:
        if (star and vkey.startswith(p)) or vkey == p: return nid
    return None

# ---------- payments ----------
agg = collections.defaultdict(lambda: {'amt': 0.0, 'n': 0, 'years': set(), 'big': None, 'names': collections.Counter()})
for vendor, vkey, amt, d, sf, pg in q('select vendor,vendor_key,amount,meeting_date,source_file,page_number from payments where amount is not null'):
    a = agg[vkey]; a['amt'] += amt; a['n'] += 1; a['years'].add(d[:4]); a['names'][vendor] += 1
    if not a['big'] or amt > a['big'][0]: a['big'] = (amt, sf, pg, d)
paid = collections.defaultdict(lambda: {'amt': 0.0, 'n': 0, 'years': set(), 'big': None, 'keys': []})
for vkey, a in agg.items():
    nid = vendor_of(vkey)
    if not nid:
        if a['amt'] < 25000 and vkey not in firm_by_key: continue
        nid = firm_by_key.get(vkey) or firm(a['names'].most_common(1)[0][0], 'payments table')
    p = paid[nid]; p['amt'] += a['amt']; p['n'] += a['n']; p['years'] |= a['years']; p['keys'].append(vkey)
    if not p['big'] or a['big'][0] > p['big'][0]: p['big'] = a['big']
def add_paid():
    for nid, p in paid.items():
        if nid == TWP: continue
        yrs = sorted(p['years'])
        cit = f"payments table (Township bill lists), {p['n']} lines {yrs[0]}-{yrs[-1]}; largest line {p['big'][1]} p.{p['big'][2]}"
        e = edge(nid, TWP, 'paid_by_township', cit, None, f'{yrs[0]}', 'documented', basis='bill-list vendor key ' + ','.join(sorted(p['keys'])[:4]))
        e['amount'] = round(p['amt'], 2); e['count'] = p['n']; e['last_date'] = yrs[-1]
        nodes[nid]['attrs']['paid_total'] = round(p['amt'], 2)

# ---------- campaign gifts ----------
person_src = collections.defaultdict(list)   # pkey -> [(node id, source kind, employer firm id)]
def person(name, source, kind, scope, employer_nid=None, **at):
    """one node per (person key, scope). scope separates sources so people are never merged on name alone."""
    k = pkey(name)
    if not k: return None
    nid = f'P:{k}|{scope}'
    node(nid, title(name), 'person', source, **at)
    person_src[k].append((nid, kind, employer_nid))
    return nid

for (sf, row, mk, contrib, emp, occ, ctype, d, amt, isind) in q("select source_file,row_number,member_key,contributor,employer,occupation,contributor_type,contribution_date,amount,is_individual from campaign_contributions"):
    off = 'O:' + mk
    cit = f'ELEC contributions ({sf}) row {row}'
    if isind:
        empn = None
        ek = re.sub(r'[^A-Z ]', ' ', (emp or '').upper()).strip()
        if emp and not SKIP_EMP.match(re.sub(r'\s+', ' ', ek)) and len(fkey(emp)) >= 4:
            empn = firm(emp, 'ELEC donor employer field')
        pid = person(contrib, cit, 'donor', 'donor', empn)
        if not pid: continue
        if occ: nodes[pid]['attrs']['occupation'] = title(occ)
        edge(pid, off, 'donated_to', cit, amt, d)
        if empn: edge(pid, empn, 'employed_by', cit + ' (employer as printed: ' + emp + ')', None, d, 'documented', 'as listed by the campaign on the gift report')
    else:
        if ctype in ('CAMPAIGN FUND', 'CANDIDATE COMMITTEE', 'IDEOLOGICAL ASSOC/ PAC'): fid = node('C:' + fkey(contrib), title(contrib), 'committee', cit)
        else: fid = firm(contrib, cit)
        if fid: edge(fid, off, 'donated_to', cit, amt, d)

# ---------- ELEC pay-to-play filings (Nutley contracts and the gifts of firms that hold them) ----------
p2p_vendors = {}
def committee_id(rec):
    u = rec.upper()
    if 'ESSEX' in u and ('DEMOCRAT' in u or ' DEM' in u): return 'C:ESSEXCOUNTYDEMOCRATICCOMMITTEE', 'Essex County Democratic Committee (names as filed vary)'
    if 'ESSEX' in u and 'VICTORY 2020' in u: return 'C:ESSEXCOUNTYVICTORY2020', 'Essex County Victory 2020 (joint committee; names as filed vary)'
    if 'DIVINCENZO' in u: return 'C:DIVINCENZOFORESSEXCOUNTYEXECUTIVE', 'Joseph N. DiVincenzo Jr. for Essex County Executive (names as filed vary)'
    if 'MELHAM' in u: return 'C:MELHAMFORBELLEVILLE', 'Melham for Belleville (mayoral committees, names as filed vary)'
    if 'BELLEVILLE VICTORY' in u: return 'C:BELLEVILLEVICTORY', 'Belleville Victory (joint committees, names as filed vary)'
    return 'C:' + fkey(rec), rec
LOCAL = re.compile(r'NUTLEY|ESSEX|CAPUTO|BELLEVILLE|BLOOMFIELD|DIVINCENZO|DISTRICT 28|28TH|LD ?28|BURGESS|TUCKER|CLIFTON|NORTH ARLINGTON|LYNDHURST')
if os.path.isdir(P2P):
    for f in sorted(glob.glob(os.path.join(P2P, 'P2P_*_Contracts.csv'))):
        for i, r in enumerate(csv.DictReader(open(f, encoding='latin-1')), start=2):
            ent = (r.get('Contracting_Entity') or '').upper()
            if 'NUTLEY' not in ent: continue
            fid = firm(r['Business_Name'], 'ELEC pay-to-play filings')
            if re.search(r'BOARD OF ED|BOE|SCHOOL|BD OF ED', ent): pb = 'B:NUTLEYBOE'
            elif 'LIBRARY' in ent: pb = node('B:NUTLEYLIBRARY', 'Nutley Free Public Library', 'public_body', 'ELEC pay-to-play filings')
            else: pb = TWP
            amt = float(r['Contract_Amount'] or 0)
            dt = r['Contract_Date']; dt = f'{dt[6:10]}-{dt[0:2]}-{dt[3:5]}' if len(dt) >= 10 else r['Filing_Year']
            edge(fid, pb, 'reported_contract_with', f'{os.path.basename(f)} row {i} (Vendor_ID {r["Vendor_ID"]})', amt, dt, note=(r.get('Contract_Description') or '')[:80])
            p2p_vendors.setdefault(r['Vendor_ID'], fid)
    seen_gift = set()   # the export repeats a gift once per contract statement; count each gift once
    for f in sorted(glob.glob(os.path.join(P2P, 'P2P_*_Contributions.csv'))):
        for i, r in enumerate(csv.DictReader(open(f, encoding='latin-1')), start=2):
            fid = p2p_vendors.get(r['Vendor_ID'])
            if not fid: continue
            gk = (r['Vendor_ID'], r['Filing_Year'], (r.get('Contributor_Name') or '').upper().strip(), r['Contribution_Date'], r['Contribution_Amount'], fkey(r.get('Recipient_Name') or ''))
            if gk in seen_gift: continue
            seen_gift.add(gk)
            rec = (r.get('Recipient_Name') or '').strip()
            ru = rec.upper(); off = None
            for k in ('TUCCI', 'SCARPELLI', 'EVANS', 'PETRACCO', 'KELLY'):
                if k in ru and ('NUTLEY' in ru or 'COMMISSIONER' in ru or 'RE-ELECT' in ru or 'REELECT' in ru or 'ELECT' in ru): off = 'O:' + k
            if ru.startswith('KELLY') and 'JOHN' not in ru and 'NUTLEY' not in ru: off = None
            if not off and not LOCAL.search(ru):
                at = nodes[fid]['attrs']; at['p2p_gifts_elsewhere'] = at.get('p2p_gifts_elsewhere', 0) + 1
                at['p2p_gifts_elsewhere_total'] = round(at.get('p2p_gifts_elsewhere_total', 0) + float(r['Contribution_Amount'] or 0), 2)
                continue
            tgt = off or node(*committee_id(rec), 'committee', 'ELEC pay-to-play filings (recipient)', names_as_filed=rec)
            dt = r['Contribution_Date']; dt = f'{dt[6:10]}-{dt[0:2]}-{dt[3:5]}' if len(dt) >= 10 else ''
            who = r.get('Contributor_Name') or ''
            edge(fid, tgt, 'vendor_reported_gift', f'{os.path.basename(f)} row {i} (contributor as filed: {who})', float(r['Contribution_Amount'] or 0), dt,
                 note='reported by the vendor on its pay-to-play statement')

add_paid()

# ---------- contract awards ----------
meas = {}
def measure(mid, date, src, desc=''):
    nid = f'M:{mid}|{date}'
    node(nid, f'{mid} ({date})', 'measure', src, description=desc[:160])
    meas[nid] = (mid, date)
    return nid
for sf, pg, mid, d, kind, proc, aw, work, amt in q('select source_file,page_number,measure_id,meeting_date,kind,process,awarded_to,work,amount from contract_notices'):
    name = re.split(r',\s*\d|,\s*(?:P\.?O\.? Box)', aw)[0]
    name = re.split(r'\s+T/A\s+|\s+d/b/a\s+', name, flags=re.I)[0] if len(fkey(name)) > 30 else name
    fid = firm(name, f'{sf} p.{pg}')
    m = measure(mid, d, f'{sf} p.{pg}', f'{kind}: {work}')
    edge(m, fid, 'awarded_contract', f'{sf} p.{pg} (public notice of award)', amt, d, note=f'{kind}; {proc}'.strip('; '))
# agenda lines that name a firm in an award or appointment
AWARD = re.compile(r'award|contract|appoint|extend|extension|change order|professional|purchase|retain', re.I)
cores = {}
for k, nid in firm_by_key.items():
    if nodes[nid]['type'] != 'firm' or nid not in paid: continue
    lab = re.sub(r'[^A-Za-z0-9& ]', ' ', nodes[nid]['label'])
    words = [w for w in lab.upper().split() if w not in ('THE', 'INC', 'LLC', 'CO', 'CORP', 'OF', 'AND', '&', 'LLP', 'PC', 'COMPANY')]
    core = fkey(' '.join(words[:2]))
    if len(core) >= 7 and core not in ('NEWJERSEY', 'STATEOFNJ', 'TOWNSHIPOF'): cores[core] = nid
for sf, pg, d, mid, it, sp, desc in q("select source_file,page_number,meeting_date,measure_id,item_type,sponsor,description from agenda_items where meeting_date>='2010-01-01'"):
    if not AWARD.search(desc or ''): continue
    dk = fkey(desc)
    hits = [nid for c, nid in cores.items() if c in dk]
    if not hits or len(hits) > 3: continue
    m = measure(mid, d, f'{sf} p.{pg}', desc)
    for nid in hits: edge(m, nid, 'awarded_contract', f'{sf} p.{pg} (agenda line names the firm)', None, d, 'probable', basis='firm name in agenda line')
# sponsors and votes on every award measure
for nid, (mid, d) in list(meas.items()):
    for (sp,) in q('select distinct sponsor from agenda_items where measure_id=? and meeting_date=?', mid, d):
        for s in (sp or '').split(','):
            s = s.strip()
            if s: edge('O:' + s, nid, 'sponsored', f'agenda_items {mid} {d}', None, d)
    for c, v, sf, pg in q('select commissioner,vote,source_file,min(page_number) from votes where measure_id=? and meeting_date=? group by 1,2', mid, d):
        if 'O:' + c not in nodes: node('O:' + c, OFF.get(c, c.title()), 'official', f'{sf} p.{pg}')
        typ = {'AYE': 'voted_on', 'NAY': 'voted_on', 'ABSTAIN': 'abstained_on', 'ABSENT': 'absent_for'}[v]
        edge('O:' + c, nid, typ, f'{sf} p.{pg}', None, d, note=v)

# ---------- appointments and board seats ----------
for post, pers, by, start, mid, d, sf, pg in q('select post,person,appointed_by,start,measure_id,meeting_date,source_file,page_number from appointments'):
    if not pers: continue
    post_id = node('B:POST:' + fkey(post), post, 'public_body', f'{sf} p.{pg}')
    for one in re.split(r'\s+and\s+', pers):
        pid = person(one, f'{sf} p.{pg}', 'appointee', 'township')
        if pid: edge(pid, post_id, 'appointed_to', f'{sf} p.{pg}' + (f' ({mid})' if mid else ''), None, start or d or '')
fds = {}
for fid_, filer, mk, yr, fn, ps in q('select fds_id,filer,member_key,year_of_service,file_name,page_start from disclosure_statements'):
    fds[fid_] = (filer, mk, yr, fn, ps)
def filer_node(fid_):
    filer, mk, yr, fn, ps = fds[fid_]
    if mk: return 'O:' + mk
    clean = re.sub(r'\b(m|ms|mrs|mr|dr)\b\.?$', '', re.sub(r'\d+', '', filer), flags=re.I).strip()
    return person(clean, f'State financial disclosure {fn} p.{ps}', 'filer', 'township')
for fid_, ent, agency, pos, pg in q('select fds_id,entity,agency,position,page_number from disclosure_positions'):
    if not agency or fid_ not in fds: continue
    pn = filer_node(fid_)
    if not pn: continue
    if 'NUTLEY' in (ent or '').upper() or 'nutley' in (agency or '').lower():
        au = agency.upper()
        std = next((v for k, v in (('ZONING', 'Zoning Board of Adjustment (Nutley)'), ('PLANNING', 'Planning Board (Nutley)'), ('LIBRARY', 'Library Board (Nutley)'),
                    ('RENT', 'Rent Leveling Board (Nutley)'), ('HISTORIC', 'Historic Preservation Committee (Nutley)')) if k in au), None)
        if std: b = node('B:POST:' + fkey(std), std, 'public_body', 'State financial disclosures')
        elif fkey(agency).startswith(('TOWNSHIPOFNUTLEY', 'NUTLEYTOWNSHIP')): b = node('B:POST:NUTLEYEMPLOYEEOROFFICER', 'Township of Nutley (officer or employee, per disclosure)', 'public_body', 'State financial disclosures')
        else: b = node('B:POST:' + fkey(agency), agency if 'utley' in agency else f'{agency} (Nutley)', 'public_body', 'State financial disclosures')
    else:
        b = firm(f'{agency}, {ent}' if ent else agency, 'State financial disclosures', 'public_body')
    edge(pn, b, 'appointed_to', f'State financial disclosure {fds[fid_][3]} p.{pg} (position: {pos}; year {fds[fid_][2]})', None, str(fds[fid_][2]))
GENERIC = re.compile(r'^(various|rental|consult|business|none|n/?a|social security|pension|retire|rental property|self|child support|job|real estate|employment|investments?|ira|401k|stocks?|dividends?|interest|alimony|disability|unemployment|annuity|salary|wages)', re.I)
for fid_, sec, ln, name, whose, pct, pg in q("select fds_id,section,line_no,name,whose,pct_own,page_number from disclosure_items where section in ('A','D') and name is not null and name!=''"):
    if fid_ not in fds or GENERIC.match(name.strip()) or 'state of new jersey' in name.lower() and 'pension' in name.lower(): continue
    if name.strip().lower().startswith('township of nutley'): tgt = TWP
    else: tgt = firm(name, 'State financial disclosures')
    if not tgt: continue
    pn = filer_node(fid_)
    if not pn: continue
    typ = 'income_from' if sec == 'A' else 'owns'
    edge(pn, tgt, typ, f'State financial disclosure {fds[fid_][3]} p.{pg} (section {sec}, line {ln}, year {fds[fid_][2]})', None, str(fds[fid_][2]),
         note=f'whose: {whose or "not stated"}' + (f'; {pct}%' if pct else ''))

# ---------- ownership, agents, addresses, deals ----------
ent_name = {r[0]: r[1] for r in q('select entity_id,legal_name from business_entities')}
def company(name, src):
    return firm(name, src, 'company')
for eid, who, role, pct, eff, sf, pg, quote, kind, pke, url in q('select entity_id,person_or_parent_entity_name,role,ownership_pct,effective_date,source_file,page_number,verbatim_quote,principal_kind,principal_entity_id,url from business_principals'):
    cn = company(ent_name.get(eid, eid), sf)
    cit = f'{sf}' + (f' p.{pg}' if pg else '') + (f' {url}' if url else '')
    if kind == 'entity' or pke:
        src = company(ent_name.get(pke, who), sf)
        edge(src, cn, 'owns', cit, None, eff or '', note=role + (f' {pct}%' if pct else ''))
    else:
        pid = person(who, cit, 'principal', 'principal', cn)
        if pid: edge(pid, cn, 'owns' if 'own' in (role or '') or pct else 'officer_of', cit, None, eff or '', note=(role or '') + (f' {pct}%' if pct else ''))
for eid, name, agent in q("select entity_id,legal_name,registered_agent from business_entities where registered_agent>''"):
    cn = company(name, 'business_entities')
    pid = person(agent, 'business_entities (registered agent)', 'agent', 'principal') or firm(agent, 'business_entities (registered agent)')
    edge(pid, cn, 'registered_agent_for', f'business_entities.{eid} (State business record)', None)
for cid, addr, basis, mname, mkind, eid, aprint, sf, pg, quote in q('select cluster_id,normalized_address,basis,member_name,member_kind,entity_id,address_as_printed,source_file,page_number,verbatim_quote from address_clusters'):
    a = node('A:' + fkey(addr), title(addr), 'property', f'{sf} p.{pg}', kind='business address shared by several entities')
    cn = company(mname, f'{sf} p.{pg}')
    edge(cn, a, 'located_at', f'{sf} p.{pg}', None, sf[:10] if sf[:4].isdigit() else '', note=mkind)
for (deal, d, kind, seller, sgn, buyer, prop, bl, price, measures, sk, src, pg) in q('select deal,event_date,kind,seller,seller_signed_by,buyer,property,block_lot,price,measures,source_kind,source,page_number from property_deals'):
    if deal == 'Surplus vehicles and equipment' or not prop: continue
    a = node('A:' + fkey(prop)[:40], prop[:80] + (f' (block/lot {bl})' if bl else ''), 'property', f'{src} p.{pg}', deal=deal)
    cit = f'{src}' + (f' p.{pg}' if pg else '')
    for who, role in ((seller, 'seller'), (buyer, 'buyer')):
        if not who: continue
        w = TWP if who.strip().lower().startswith('township of nutley') else company(who, cit)
        edge(w, a, 'party_to_deal', cit, price if role == 'buyer' else None, d or '', note=f'{role}; {kind}' + (f'; {measures}' if measures else ''))
    if sgn:
        pid = person(sgn, cit, 'signer', 'principal')
        if pid: edge(pid, company(seller, cit), 'officer_of', cit, None, d or '', note='signed the sale for the seller')
for bus, deal, name, role, pct, sk, src, url, pg in q('select business,deal,name,role,percent,source_kind,source,url,page_number from business_owners'):
    cn = company(bus, src)
    cit = f'{src}' + (f' p.{pg}' if pg else '') + (f' {url}' if url else '')
    for one in re.split(r',\s*(?:and\s+)?|\s+and\s+', name):
        one = one.strip()
        if not one: continue
        if re.search(r'\b(LLC|Inc|Corp|Trust|L\.P\.|LP|Fund|Partners|Company|Corporation|Holdings)\b', one):
            edge(company(one, cit), cn, 'owns', cit, None, note=role + (f' {pct}%' if pct else ''))
        else:
            pid = person(one, cit, 'owner', 'principal', cn)
            if pid: edge(pid, cn, 'owns' if 'own' in (role or '').lower() or pct else 'officer_of', cit, None, note=role + (f' {pct}%' if pct else ''))
for mid_, role, pers, frm, sf, pg, quote in q('select matter_id,role,person,firm,source_file,page_number,quote from land_use_appearances'):
    mt = node('A:MATTER:' + mid_, 'Land-use matter: ' + mid_.replace('-', ' '), 'property', f'{sf} p.{pg}')
    fn = firm(frm, f'{sf} p.{pg}') if frm else None
    pid = person(pers, f'{sf} p.{pg}', 'land_use', 'land_use', fn) if pers else None
    who = fn or pid
    if not who: continue
    typ = 'represented' if 'lawyer' in role else 'appeared_for'
    edge(who, mt, typ, f'{sf} p.{pg}', None, sf[:10], note=role)
    if pid and fn: edge(pid, fn, 'partner_of', f'{sf} p.{pg}', None, sf[:10], note='named with the firm at the hearing')

# ---------- nonprofits with shared officers ----------
for r in csv.DictReader(open(D('shared_officers.csv'))):
    org = firm(r['organization'], f"IRS return {r['irs_return_id']}", 'company')
    nodes[org]['attrs']['kind'] = 'nonprofit'
    cit = f"IRS return {r['irs_return_id']} ({r['tax_year']}); data/shared_officers.csv"
    pid = person(r['person'], cit, 'nonprofit_officer', 'nonprofit')
    if pid:
        edge(pid, org, 'officer_of', cit, None, r['tax_year'], 'possible' if 'same name' in r['match_basis'] else 'documented', note=r['role_in_organization'])
        tp = person(r['person'], f"{r['township_source']} p.{r['page']}", 'township_role', 'township')
        edge(tp, post_node := node('B:POST:' + fkey(r['township_role'][:40]), r['township_role'][:60], 'public_body', 'data/shared_officers.csv'),
             'appointed_to', f"{r['township_source']} p.{r['page']}", None, '', note='Township role')

# ---------- hand-coded relationships from data/connections.csv (public-record statements only) ----------
REL = [
 ('P:THOMAS TUCCI JR|family', 'Thomas Tucci Jr.', 'O:TUCCI', 'related_to', 'brother (stated by the commissioner in public meetings)', '2012-02-07_minutes_Minutes_41e94f.pdf p.10; 2016-05-17_minutes_Minutes_22cd74.pdf p.62', 'documented'),
 ('P:THOMAS TUCCI JR|family', 'Thomas Tucci Jr.', 'B:PASSAICVALLEYSEWERAGECOMMISSION', 'appointed_to', 'commissioner 2014-2025, chairman until May 6, 2025', 'PVSC press release Jan 16, 2026; Patch May 15, 2025 (data/connections.csv row 1)', 'documented'),
 ('P:GERARD TUCCI|family', 'Gerard Tucci', 'O:TUCCI', 'related_to', 'brother and "partner" (stated by the commissioner)', '2012-05-15_minutes_Minutes_02b658.pdf p.68; 2016-05-17_minutes_Minutes_22cd74.pdf p.62', 'documented'),
 ('P:GERARD TUCCI|family', 'Gerard Tucci', 'F:777NUTLEY', 'officer_of', "owner's representative at the Planning Board", '2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf p.2', 'probable'),
 ('O:TUCCI', None, 'F:NEWARKPOOL', 'owns', 'business interest on 2020 disclosure', 'State financial disclosure FDSFiles_20.pdf p.10 (data/connections.csv row 6)', 'documented'),
 ('O:TUCCI', None, 'B:SUBURBANMETROJOINTINSURANCEFUND', 'appointed_to', 'chairman of the joint insurance fund', '2018-09-18_minutes_Minutes_e50ccc.pdf p.70', 'documented'),
 ('O:TUCCI', None, 'B:BELLEVILLETOWNSHIP', 'employed_by', 'Belleville Township Manager from 2016 (Patch)', 'Patch, Jan 14 and Jul 12, 2016 (data/connections.csv row 9)', 'documented'),
 ('O:SCARPELLI', None, 'B:ESSEXCOUNTY', 'employed_by', 'Essex County employee', 'State pension membership file; FDSFiles 2020 and 2026 (data/connections.csv row 13)', 'documented'),
 ('P:DENISE CAFONE|township', 'Denise Cafone', 'B:POST:PURCHASINGAGENT', 'appointed_to', 'Purchasing Agent since Sep 2025', '2025-09-16_resolution_BOC_Resolutions_-_9-16-25_54d426.pdf p.4', 'documented'),
 ('P:DENISE CAFONE|township', 'Denise Cafone', 'P:JOHN CAFONE|township', 'related_to', 'spouse (Fire Chief), per 2026 financial disclosures', 'State financial disclosure FDSFiles_11.pdf pp.1 and 47', 'documented'),
 ('P:JOHN CAFONE|township', 'John Cafone', 'F:ARTISTICFENCE', 'owns', 'business interest listed on his disclosure', 'State financial disclosure FDSFiles_11.pdf p.69', 'documented'),
 ('P:DEYANIRA BARTLETT|township', 'Deyanira Bartlett', 'B:POST:CHIEFFINANCIALOFFICER', 'appointed_to', 'consultant Mar-Dec 2025, then CFO Feb 2026', '2025-03-04_agenda_BOC_Agenda_-_3-4-25_be4212.pdf p.2; 2026-02-03_agenda_BOC_Agenda_-_2-3-26_a75c9d.pdf p.3', 'documented'),
]
for a, alab, b, typ, note, cit, conf in REL:
    if a not in nodes: node(a, alab, 'person', cit)
    if b not in nodes:
        lab = {'B:PASSAICVALLEYSEWERAGECOMMISSION': 'Passaic Valley Sewerage Commission', 'F:777NUTLEY': '777 Nutley, LLC', 'F:NEWARKPOOL': 'Newark Pool Co.',
               'B:SUBURBANMETROJOINTINSURANCEFUND': 'Suburban Metro Joint Insurance Fund', 'B:BELLEVILLETOWNSHIP': 'Township of Belleville', 'B:ESSEXCOUNTY': 'County of Essex',
               'B:POST:PURCHASINGAGENT': 'Purchasing agent', 'B:POST:CHIEFFINANCIALOFFICER': 'Chief Financial Officer', 'P:JOHN CAFONE|township': 'John Cafone'}.get(b, b)
        node(b, lab, 'person' if b.startswith('P:') else ('public_body' if b.startswith('B:') else 'firm'), cit)
    if a.startswith('P:'):
        k = a[2:].split('|')[0]; person_src[k].append((a, 'record', None))
    edge(a, b, typ, cit, None, '', conf, note)

# ---------- cross-source person matches ----------
emp_of = collections.defaultdict(set)
for (a, b, t), e in edges.items():
    if t in ('employed_by', 'partner_of', 'owns', 'officer_of', 'income_from') and a.startswith('P:'): emp_of[a].add(b)
merged = {}
for k, recs in person_src.items():
    ids = sorted({r[0] for r in recs})
    if len(ids) < 2: continue
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = ids[i], ids[j]
            shared = (emp_of[a] & emp_of[b]) - {TWP}
            if shared:
                edge(a, b, 'same_person', 'second identifier: both records name ' + ', '.join(nodes[s]['label'] for s in shared), None, '', 'probable', basis='name + same firm')
            else:
                edge(a, b, 'possibly_same_as', 'name match only: ' + nodes[a]['sources'][0] + ' | ' + nodes[b]['sources'][0], None, '', 'possible', basis='same first and last name; no second identifier')

# ---------- findings ----------
THEMES = ['Money moved or held without a visible vote', 'Contracts and pay-to-play', 'Pay and benefits', 'Development and housing',
          'Transparency and records', 'Governance', 'Water and utilities']
REPORT_THEME = {
 'tracks/fund_flows.md': 0, 'STORM_MONEY_AND_OLD_PROJECTS.md': 0, 'TAX_DEALS_AND_RESERVES.md': 0, 'HOUSING_SEWER_AND_TRUST_FUNDS.md': 0, 'DEBT_BUDGET_FORMS_AND_LEAVE_PAY.md': 0,
 'DISTRESS_AID_AND_CLOSED_SESSIONS.md': 0, 'TAXES_AND_VALUES_COMPARED.md': 0, 'LIMITS_LIFTED.md': 0, 'PAYROLL_AND_CASH_CHECK.md': 2,
 'tracks/procurement.md': 1, 'PATTERNS_AND_PRICES.md': 1, 'PURCHASING_AND_GRANTS.md': 1, 'DONORS_AND_CERTIFICATIONS.md': 1, 'GIFT_LIMITS_AND_OVERSIGHT.md': 1,
 'NOTICES_RATES_AND_PRICES.md': 1, 'SPILL_DATA_CENTER_AND_BIDS.md': 1, 'PARK_LAND_AND_EARLY_AWARDS.md': 1, 'OVERLAP_MAP.md': 1, 'NEW_WAYS_TO_FIND_TIES.md': 1,
 'PARTY_COMMITTEES_AND_SOURCES.md': 1, 'tracks/payroll.md': 2, 'PAY_ORDINANCES.md': 2, 'HEALTH_COSTS_AND_AMBULANCE_BILLING.md': 2,
 'FRANKLIN_AVENUE_LAND.md': 3, 'tracks/redevelopment.md': 3, 'PRISM_DEAL.md': 3, 'PRISM_PEOPLE.md': 3, 'WHO_BENEFITS_FROM_ON3.md': 3, 'STATE_CHECKLIST_LEAD_AND_HOUSING.md': 3,
 'WHAT_WAS_WITHHELD.md': 4, 'tracks/transparency.md': 4, 'MEETINGS_WITHOUT_MINUTES.md': 4, 'WHAT_RESIDENTS_COULD_SEE.md': 4, 'CLAIMS_VS_RECORDS.md': 4, 'NEWS_AND_BUSINESS_STATEMENTS.md': 4,
 'THIRD_PARTY_VIEWS.md': 4, 'SUGGESTED_QUERIES_TESTED.md': 4, 'WEIGHTS_AND_DATA_FIXES.md': 4,
 'tracks/related_entities.md': 5, 'tracks/ownership.md': 3, 'tracks/leads_round2.md': 1,
 'FINDINGS.md': 5, 'ORGANIZATIONS.md': 5, 'CONNECTIONS.md': 5, 'OWNERS_SEATS_AND_DISCLOSURES.md': 5, 'ABSENCES_AND_ABSTENTIONS.md': 5, 'HOW_IT_UNFOLDED.md': 5, 'EARLIER_RESEARCH_REVIEW.md': 5,
 'WATER_MONEY_AND_SUPPLY.md': 6, 'WATER_AND_BUILDING_PERMITS.md': 6,
}
group_of = {}
cur = None
for line in open(os.path.join(HERE, 'ALL_AREAS_OF_CONCERN.md')):
    m = re.match(r'## (\d)\. ', line)
    if m: cur = int(m[1]) - 1; continue
    if line.startswith('## '): cur = None
    m = re.match(r'#### (\S+) \(rank', line)
    if m and cur is not None: group_of[m[1]] = cur
GROUP_TO_THEME = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: None, 7: None}   # sections 7 and 8 of ALL_AREAS_OF_CONCERN.md lists the later tracks; those findings take their theme from their track file
FI = list(csv.DictReader(open(D('findings_index.csv'))))
def section_text(report, label):
    try: t = open(os.path.join(HERE, report)).read()
    except OSError: return ''
    m = re.search(r'^(#{2,4}) +\**' + re.escape(label) + r'\b[^\n]*\n', t, re.M)
    if not m: return ''
    lvl = len(m[1]); rest = t[m.end():]
    m2 = re.search(r'^#{2,%d} ' % lvl, rest, re.M)
    return rest[:m2.start() if m2 else 6000][:6000]
# matcher: officials by surname, firms by label core, people by full name (only people with 2+ links)
deg = collections.Counter()
for (a, b, t) in edges: deg[a] += 1; deg[b] += 1
match = []
SURN = {'TUCCI': 'Tucci', 'EVANS': 'Evans', 'SCARPELLI': 'Scarpelli', 'PETRACCO': 'Petracco', 'KELLY': 'Kelly'}
for k, s in SURN.items(): match.append((re.compile(r'\b(Commissioner |Mayor )?' + s + r'\b(?! (Appraisal|Construction|Brothers|Co))'), 'O:' + k))
BAD = {'township', 'county', 'state', 'board', 'public', 'service', 'water', 'national', 'american', 'new jersey', 'nutley', 'essex', 'united', 'general', 'home'}
for nid, n in nodes.items():
    if n['type'] in ('firm', 'company', 'committee') and deg[nid] >= 1:
        lab = re.sub(r',?\s+(Inc|LLC|L\.L\.C|LLP|Co|Corp|Company|Corporation|P\.?C|P\.?A)\.?$', '', n['label'], flags=re.I).strip(' ,.')
        words = lab.split()
        core = ' '.join(words[:3]) if len(words) > 2 else lab
        if len(core) >= 6 and core.lower() not in BAD and not core.lower().startswith(('township of', 'county of', 'state of', 'board of')):
            match.append((re.compile(r'\b' + re.escape(core) + r'\b', re.I), nid))
    elif n['type'] == 'person' and deg[nid] >= 2 and len(n['label'].split()) >= 2:
        p = pparts(n['label'])
        if p: match.append((re.compile(r'\b' + re.escape(p[0].title()) + r'\.?\s+(?:[A-Z]\.?\s+)?' + re.escape(p[1].title()) + r'\b'), nid))
for r in FI:
    lab = r['label']
    th = THEMES[GROUP_TO_THEME[group_of[lab]]] if lab in group_of and GROUP_TO_THEME[group_of[lab]] is not None else THEMES[REPORT_THEME.get(r['report'], 5)]
    fn = node('X:' + lab, f'Finding {lab}: ' + r['finding'][:110], 'finding', r['report'], theme=th, rank=r['rank'], priority=r['priority'],
              facts_sure=r['facts_sure'], matters=r['matters'], amount=r['amount'], might_be_fine=r['might_be_fine_because'][:200], settle=r['what_would_settle_it'][:200])
    nodes[fn]['themes'].add(th)
    text = r['finding'] + '\n' + section_text(r['report'], lab)
    seen = set()
    for rx, nid in match:
        if nid in seen: continue
        if rx.search(text):
            seen.add(nid)
            edge(nid, fn, 'appears_in_finding', f"research/{r['report']} (finding {lab}); data/findings_index.csv", None, '', 'documented' if rx.search(r['finding']) else 'probable',
                 basis='name in the finding' if rx.search(r['finding']) else 'name in the finding section')

# ---------- themes on entity nodes ----------
ET = {'vendor_reported_gift': 1, 'donated_to': 1, 'paid_by_township': 1, 'awarded_contract': 1, 'reported_contract_with': 1, 'sponsored': 1, 'voted_on': 1, 'abstained_on': 1,
      'party_to_deal': 3, 'represented': 3, 'appeared_for': 3, 'located_at': 3, 'registered_agent_for': 3,
      'appointed_to': 5, 'related_to': 5, 'income_from': 5, 'owns': 5, 'officer_of': 5}
for (a, b, t), e in edges.items():
    if t == 'appears_in_finding':
        nodes[a]['themes'] |= nodes[b]['themes']
    elif t in ET:
        for x in (a, b):
            if nodes[x]['type'] != 'finding': nodes[x]['themes'].add(THEMES[ET[t]])

# ---------- prune: outside committees that only one Nutley vendor gave to (kept as a count on the vendor) ----------
cdeg = collections.defaultdict(set)
for (a, b, t) in edges:
    if t in ('donated_to', 'vendor_reported_gift') and nodes[b]['type'] == 'committee': cdeg[b].add(a)
drop = set()   # local committees are all kept; outside ones were never added
for (a, b, t) in list(edges):
    if b in drop:
        e = edges.pop((a, b, t))
        at = nodes[a]['attrs']; at['other_recipients'] = at.get('other_recipients', 0) + 1
        at['other_recipients_total'] = round(at.get('other_recipients_total', 0) + e['amount'], 2)
# ---------- write ----------
used = set()
for (a, b, t) in edges: used |= {a, b}
for nid in list(nodes):
    if nid not in used and nodes[nid]['type'] not in ('official', 'finding'): del nodes[nid]
deg = collections.Counter()
for (a, b, t) in edges: deg[a] += 1; deg[b] += 1
with open(D('network_nodes.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['node_id', 'label', 'type', 'themes', 'degree', 'paid_by_township', 'details', 'sources'])
    for nid in sorted(nodes):
        n = nodes[nid]
        at = dict(n['attrs']); pt = at.pop('paid_total', '')
        w.writerow([nid, n['label'], n['type'], '; '.join(sorted(n['themes'])), deg[nid], pt, json.dumps(at, ensure_ascii=False) if at else '', ' | '.join(n['sources'])])
with open(D('network_edges.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['edge_id', 'source_id', 'target_id', 'type', 'amount', 'count', 'first_date', 'last_date', 'confidence', 'match_basis', 'note', 'sources'])
    for i, ((a, b, t), e) in enumerate(edges.items(), start=1):
        cits = e['citations']
        src = ' | '.join(cits[:4]) + (f' | and {len(cits) - 4} more' if len(cits) > 4 else '')
        w.writerow([i, a, b, t, f"{e['amount']:.2f}" if e['amount'] else '', e['count'], e['first_date'], e['last_date'], e['confidence'], e['match_basis'], e['note'], src])
print('nodes', len(nodes), collections.Counter(n['type'] for n in nodes.values()))
print('edges', len(edges), collections.Counter(t for (_, _, t) in edges))
