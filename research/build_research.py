#!/usr/bin/env python3
"""Rebuild research/data/*.csv from the Nutley database and recheck FINDINGS.md.

Usage: python3 research/build_research.py [path/to/boc.sqlite3]

Opens the database read-only. The main quotations, votes and totals used in FINDINGS.md
and ORGANIZATIONS.md are listed below; the script exits with status 1 if any of them no
longer matches. It does not rebuild three hand-made tables: organizations.csv (from IRS
files), shared_officers.csv and rescue_squad_timeline.csv. It does recheck the Township
page and words given in the last two.
"""
import csv, datetime as dt, os, re, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'data', 'boc.sqlite3')
con = sqlite3.connect(f'file:{os.path.abspath(DB)}?mode=ro', uri=True)
q = lambda sql, *a: con.execute(sql, a).fetchall()
flat = lambda t: re.sub(r'\s+', ' ', t or '')
bad = []

def check(label, got, want):
    if got != want:
        bad.append(f'{label}: got {got!r}, expected {want!r}')

def save(name, head, rows):
    with open(os.path.join(HERE, 'data', name), 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(head); w.writerows(rows)
    print(f'{name}: {len(rows)} rows')

def page(src, p):
    r = q('select text from pages where source_file=? and page_number=?', src, p)
    return flat(r[0][0]) if r else ''

def quote(src, p, words):
    if words.lower() not in page(src, p).lower():
        bad.append(f'quote not on {src} p.{p}: {words!r}')

def paid(where, *a):
    return round(q(f'select coalesce(sum(amount),0) from payments where {where}', *a)[0][0], 2)

# ---------- quotations ----------
Q = [
 ('2021-09-07_resolution_BOC_Resolutions_-_9-7-21_8f768e.pdf', 17, 'an emergency is hereby declared to exist'),
 ('2022-07-19_resolution_BOC_Resolutions_-_7-19-22_47c33c.pdf', 6, '61,110'),
 ('2023-12-19_minutes_BOC_Minutes_-_12-19-23_d7ca81.pdf', 45, "they'll be gone"),
 ('2023-12-19_minutes_BOC_Minutes_-_12-19-23_d7ca81.pdf', 44, 'still part of the state bid'),
 ('2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf', 36, 'Koch 33'),
 ('2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf', 36, 'were destroyed during the Ida Storm on August 31, 2021'),
 ('2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf', 36, 'has notified the Purchasing Agent in writing of the emergency'),
 ('2025-12-16_minutes_BOC_Minutes_-_12-16-25_61206f.pdf', 33, "Oh, I'm sorry"),
 ('2020-02-18_resolution_Resolutions_6df670.pdf', 15, 'Mercury'),
 ('2021-11-30_resolution_BOC_Resolutions_-_11-30-21_4b4527.pdf', 32, 'monthly rate of $5,000'),
 ('2022-10-04_resolution_BOC_Resolutions_-_10-4-2_14b3b7.pdf', 20, 'monthly rate of $6,000'),
 ('2024-10-15_resolution_BOC_Resolutions_-_10-15-24_35b8d1.pdf', 31, 'government relations and support primarily related to the ongoing redevelopments of the Hoffmann-LaRoche site'),
 ('2025-10-21_resolution_BOC_Resolutions_-_10-21-25_8669e7.pdf', 12, 'monthly rate of $7,000.00'),
 ('2026-10-20_resolution_BOC_Resolutions_-_10-20-26_34950c.pdf', 15, 'monthly rate of $7,250.00'),
 ('2025-12-16_minutes_BOC_Minutes_-_12-16-25_61206f.pdf', 32, 'You have to abstain to that'),
 ('2025-12-16_minutes_BOC_Minutes_-_12-16-25_61206f.pdf', 33, 'I abstain on the issue'),
 ('2026-03-03_resolution_BOC_Resolutions_-_3-3-26_82acd2.pdf', 12, 'for the remainder of 2025'),
 ('2026-03-03_resolution_BOC_Resolutions_-_3-3-26_82acd2.pdf', 25, 'for the remainder of 2025'),
 ('2026-01-06_resolution_BOC_Resolutions_-_1-6-26_687573.pdf', 2, 'for the remainder of 2025'),
 ('2026-06-04_resolution_BOC_Resolutions_-_6-4-26_616019.pdf', 8, 'to pay for the legal services provided in 2025'),
 ('2025-10-07_resolution_BOC_Resolutions_-_10-7-25_93619a.pdf', 21, 'a purchase made without the issuance of a valid purchase order'),
 ('2025-10-07_resolution_BOC_Resolutions_-_10-7-25_93619a.pdf', 5, 'maximum bid threshold to $53,000'),
 ('2026-04-21_resolution_BOC_Resolutions_-_4-21-26_e29a85.pdf', 8, 'retroactive approval of the purchase'),
 ('2026-04-21_resolution_BOC_Resolutions_-_4-21-26_e29a85.pdf', 13, 'a confirming order is being sought'),
 ('2026-11-05_resolution_BOC_Resolutions_-_11-5-26_37c895.pdf', 36, '88,059.20'),
 ('2024-10-15_resolution_BOC_Resolutions_-_10-15-24_35b8d1.pdf', 4, 'any approved New Jersey State Contract Vendor'),
 ('2026-10-20_resolution_BOC_Resolutions_-_10-20-26_34950c.pdf', 12, 'expired on January 31, 2026'),
 ('2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf', 9, 'the contract will prohibit them from making any reportable contributions through the term of the contract'),
 ('2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf', 9, 'from January 1, 2024 through December 31, 2024'),
]
for x in Q: quote(*x)
audit = q("select distinct source_file from pages where source_file like 'undated_financial_2025_Audit%'")[0][0]
quote(audit, 163, 'there were two instances where public contracts law was not properly followed')
quote(audit, 163, 'obtained but not properly kept on file')
quote(audit, 161, 'None were noted')

# ---------- 1 storm orders ----------
IDA = ['21-02818', '21-02820', '21-02823', '21-02824', '21-02825', '21-04077', '21-02674', '21-03894', '21-02997', '21-03010']
rows = []
for po in IDA:
    r = q('select min(vendor),count(*),round(sum(amount),2),min(meeting_date),max(meeting_date) from payments where po_number=?', po)[0]
    s = q('select source_file,page_number from payments where po_number=? order by meeting_date limit 1', po)[0]
    rows.append((po, *r, *s))
save('storm_ida_orders.csv', ['po_number', 'vendor', 'payments', 'total', 'first_paid', 'last_paid', 'first_source', 'page'], rows)
check('five storm orders', round(sum(r[3] for r in rows[:5]), 2), 2155113.00)
check('ten storm orders', round(sum(r[3] for r in rows), 2), 2584588.69)

# ---------- 2 large orders with no public mention of the vendor ----------
RX = [('MOBILE TECHTRONICS', 'techtronics'), ('ABSOLUTE FIRE', 'absolute fire'), ('LOMBARDY', 'lombardy'), ('WATCHGUARD', 'watch ?guard'),
      ('PEIRCE', 'peirce'), ('NIELSEN FORD', 'nielsen ford|nielsen of morris'), ('DITSCHMAN', 'ditschman|flemington ford'), ('STRYKER', 'stryker'),
      ('PHILIP M. CASCIANO', 'casciano|pmc assoc'), ('CAMPBELL FREIGHT', 'campbell freight|freightliner'), ('CHRISTMAS SPECTAC', 'christmas spect'),
      ('MOTOROLA', 'motorola'), ("FRANK'S TRUCK", r"frank.s truck"), ('PELLEGRINO', 'pellegrino'), ('TURN-OUT FIRE', 'turn-?out fire'), ('LAWMEN', 'lawmen')]
docs = [(s[:10], flat(t).lower()) for s, t in q("""select source_file,text from pages where source_file>='2015' and source_file<'2027'
        and (source_file like '%_resolution%' or source_file like '%_agenda%' or source_file like '%_minutes%') and source_file not like '%board%'""")]
# bid limit in force at the end of the order's year (40,000 before July 2020 is not confirmed in the record)
limit = lambda d: 40000 if d < '2020-07' else 44000 if d < '2025-07' else 53000
rows = []
for v, rx in RX:
    r = re.compile(rx)
    hits = [d for d, t in docs if r.search(t)]
    for po, n, tot, a, b, name in q("""select po_number,count(*),round(sum(amount),2),min(meeting_date),max(meeting_date),min(vendor) from payments
            where upper(vendor) like ? and po_number glob '[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9]' group by 1""", f'{v}%'):
        y = 2000 + int(po[:2])
        if tot >= limit(f'{y}-12') and not [d for d in hits if f'{y-2}' <= d[:4] <= f'{y+2}']:
            s = q('select source_file,page_number from payments where po_number=? order by meeting_date limit 1', po)[0]
            rows.append((name, po, tot, a, b, *s))
rows.sort(key=lambda r: -r[2])
save('large_orders_vendor_not_named.csv', ['vendor', 'po_number', 'total', 'first_paid', 'last_paid', 'source', 'page'], rows)
BIG = (len(rows), round(sum(r[2] for r in rows), 2))
check('large orders', BIG, (24, 2302455.37))
dec = [r for r in rows if r[1] in ('24-04118', '24-04121', '24-04120', '24-04298', '24-04306', '24-04308', '24-04309')]
DEC = (len(dec), round(sum(r[2] for r in dec), 2))
check('December 2024 safety orders', DEC, (7, 727911.82))
for po, amt in (('25-02933', 46482.5), ('25-04412', 46482.5), ('25-03050', 48479.86), ('25-04402', 48479.86)):
    check(po, paid('po_number=?', po), amt)

# ---------- 3 change orders ----------
rows = q("""select contractor_family,measure_id,meeting_date,award_measure,original_amount,change_amount,new_total,round(percent_of_original,1),after_term,source_file,page_number
            from change_orders order by contractor_family,meeting_date""")
save('change_orders.csv', ['firm', 'measure', 'date', 'award', 'original', 'change', 'new_total', 'percent_over_original', 'after_term', 'source', 'page'], rows)
check('change orders', len(rows), 227)
check('with known price', sum(r[7] is not None for r in rows), 224)
check('over 20 percent', q('select count(*) from change_orders where percent_of_original>20')[0][0], 114)
ing = [r for r in rows if 'INGLES' in (r[0] or '')]
check('Inglesino orders', (len(ing), round(sum(r[5] for r in ing), 2)), (25, 1221161.04))

for award, first, last in (('RES 4-18', 95000, 150840), ('RES 270-20', 95000, 257000), ('RES 351-21', 95000, 195000), ('RES 281-23', 95000, 255000),
                           ('RES 376-24', 95000, 227852), ('RES 9-25', 50000, 148516)):
    check(award, q('select min(original_amount),max(new_total) from change_orders where award_measure=?', award)[0], (first, last))

# ---------- 4 contracts approved after they began ----------
LATE = [  # measure, adopted, term began, firm, words that state the term (resolution or agenda)
 ('RES 290-16', '2016-11-21', '2016-01-01', 'GTBM (e-ticket software)', 'January 1, 2016'),
 ('RES 251-21', '2021-09-21', '2021-01-01', 'Inglesino firm (downtown redevelopment)', 'January 1, 202'),
 ('RES 250-21', '2021-09-21', '2021-01-01', 'Inglesino firm (Diamond Spring redevelopment)', 'January 1, 2021'),
 ('RES 293-21', '2021-11-04', '2021-07-03', 'Topology (planning, Roche site)', 'July 3, 2021'),
 ('RES 323-21', '2021-11-30', '2021-11-01', 'Thomas Greco Publishing', 'November 1, 2021'),
 ('RES 133-22', '2022-05-03', '2022-01-01', 'Inglesino firm (affordable housing)', 'January 1, 2022'),
 ('RES 69-23', '2023-03-07', '2022-04-01', 'Ricci Planning', 'April 1, 2022 through March 31, 2023'),
 ('RES 168-23', '2023-08-15', '2023-01-01', 'Gaccione & Pomaco (one lawsuit)', 'January 1, 2023'),
 ('RES 325-25', '2025-11-17', '2025-10-01', 'Integrity Recycling (extension)', 'October 1, 2025'),
 ('RES 30-26', '2026-02-03', '2026-02-01', 'Nicolette Auto Body (towing extension)', 'February 1, 2026'),
 ('RES 31-26', '2026-02-03', '2026-02-01', 'Twin Towing (towing extension)', 'February 1, 2026'),
 ('RES 97-26', '2026-04-21', '2026-01-01', 'GTBM (court e-tickets)', 'January 1, 2026'),
 ('RES 117-26', '2026-05-05', '2026-01-01', 'Hawkins, Delafield & Wood (bond counsel)', 'January 1, 2026'),
 ('RES 124-26', '2026-05-19', '2026-05-01', 'Nicolette Auto Body (towing extension)', 'May 1, 2026'),
 ('RES 170-26', '2026-07-07', '2026-05-20', 'Jonathan Bruno (Township Attorney)', 'May 20, 2026'),
 ('RES 125-26', '2026-05-19', '2026-05-01', 'Twin Towing (towing extension)', 'May 1, 2026'),
 ('RES 204-26', '2026-08-04', '2026-08-01', 'Nicolette Auto Body (towing extension)', 'August 1, 2026'),
 ('RES 205-26', '2026-08-04', '2026-08-01', 'Twin Towing (towing extension)', 'August 1, 2026'),
 ('RES 208-26', '2026-08-04', '2026-06-03', 'Extra Duty Solutions (police off-duty work)', 'June 3, 2026'),
 ('RES 281-26', '2026-10-20', '2026-09-15', 'Nicolette Auto Body (towing extension)', 'September 15, 2026'),
 ('RES 282-26', '2026-10-20', '2026-09-15', 'Twin Towing (towing extension)', 'September 15, 2026'),
]
rows = []
for m, d, s, firm, words in LATE:
    t = q("select source_file,page_number,text from chunks where measure_id=? and meeting_date=? and document_type='resolution' order by chunk_id", m, d)
    a = q('select description from agenda_items where measure_id=? and meeting_date=?', m, d)
    if words not in ' '.join(flat(x[2]) for x in t) + ' '.join(flat(x[0]) for x in a):
        bad.append(f'{m}: term words not found: {words}')
    rows.append((m, d, s, (dt.date.fromisoformat(d) - dt.date.fromisoformat(s)).days, firm, t[0][0] if t else '', t[0][1] if t else ''))
rows.sort(key=lambda r: -r[3])
save('approved_after_start.csv', ['measure', 'adopted', 'term_began', 'days_after', 'firm', 'source', 'page'], rows)

# ---------- 5 abstained once, voted yes elsewhere on the same matter ----------
PAIRS = [
 ('TUCCI', 'Inglesino firm', '2025-12-16', 'RES 378-25', 'ABSTAIN', 'compliance contract, change order 2, $65,000'),
 ('TUCCI', 'Inglesino firm', '2025-12-16', 'RES 377-25', 'AYE', 'development counsel, change order 1, $125,476.95'),
 ('TUCCI', 'Inglesino firm', '2025-12-16', 'RES 361-25', 'AYE', '2026 development counsel award, $95,000'),
 ('TUCCI', 'Inglesino firm', '2025-09-16', 'RES 246-25', 'AYE', 'compliance contract, change order 1, $25,000'),
 ('TUCCI', 'Inglesino firm', '2024-10-15', 'RES 291-24', 'AYE', 'compliance contract award, $75,000'),
 ('TUCCI', 'Iacullo Martino firm / Steven Martino', '2022-04-05', 'RES 112-22', 'ABSTAIN', 'tax-appeal counsel award'),
 ('TUCCI', 'Iacullo Martino firm / Steven Martino', '2023-12-19', 'RES 323-23', 'AYE', 'tax-appeal counsel award'),
 ('TUCCI', 'Iacullo Martino firm / Steven Martino', '2025-06-17', 'RES 148-25', 'AYE', 'balance paid to PEM Law for the same work'),
 ('TUCCI', 'Diamond Spring redevelopment', '2024-09-03', 'ORD 3562', 'ABSTAIN', 'tax agreement'),
 ('TUCCI', 'Diamond Spring redevelopment', '2025-01-07', 'ORD 3576', 'AYE', 'assignment of that tax agreement'),
 ('KELLY', 'Foley (equipment)', '2024-06-18', 'RES 172-24', 'ABSTAIN', 'equipment purchase'),
 ('KELLY', 'Foley (equipment)', '2025-04-01', 'RES 94-25', 'AYE', 'equipment purchase'),
]
rows = []
for who, topic, d, m, v, note in PAIRS:
    r = q('select vote,source_file,page_number from votes where commissioner=? and measure_id=? and meeting_date=? order by (vote=?) desc', who, m, d, v)
    if not r or r[0][0] != v: bad.append(f'{who} {m} {d}: {r} not {v}')
    rows.append((who, topic, d, m, v, note, *(r[0][1:] if r else ('', ''))))
save('abstention_comparison.csv', ['member', 'matter', 'date', 'measure', 'vote', 'about', 'source', 'page'], rows)

# ---------- 6 after-the-fact purchases ----------
CONF = [('RES 263-25', '2025-10-07', 'JB General Contracting; Aerial Rise', 35276.80, 21), ('RES 96-26', '2026-04-21', 'Motorola Solutions', 98000.00, 8),
        ('RES 99-26', '2026-04-21', 'Badger Meter', 83040.00, 13), ('RES 329-26', '2026-11-05', 'Badger Meter', 88059.20, 36)]
rows = []
for m, d, firm, amt, p in CONF:
    s = q("select source_file from chunks where measure_id=? and meeting_date=? and document_type='resolution'", m, d)[0][0]
    v = {x[0]: x[1] for x in q('select commissioner,vote from votes where measure_id=? and meeting_date=?', m, d)}
    rows.append((m, d, firm, f'{amt:.2f}', '; '.join(f'{k} {x}' for k, x in v.items()) or 'vote sheet blank; no minutes online', s, p))
save('confirming_orders.csv', ['measure', 'date', 'firm', 'amount', 'votes', 'source', 'page'], rows)
check('confirming orders total', round(sum(x[3] for x in CONF), 2), 304376.00)
check('Badger order paid', paid("po_number='26-01282'"), 83040.0)
check('JB General paid', paid("po_number='25-03331'"), 29800.0)

# ---------- 7 public-relations contract ----------
rows = q("""select a.meeting_date,a.measure_id,a.description,(select group_concat(commissioner||' '||vote,'; ') from
            (select distinct commissioner,vote from votes v where v.measure_id=a.measure_id and v.meeting_date=a.meeting_date))
            from agenda_items a where a.description like '%Greco Publishing%' order by 1""")
save('public_relations_contracts.csv', ['date', 'measure', 'agenda_wording', 'votes'], rows)
check('Greco awards', len(rows), 7)
check('Greco paid', paid("upper(vendor) like '%GRECO%'"), 379250.0)
check('Mercury paid', paid("upper(vendor) like 'MERCURY%'"), 65000.0)

# ---------- 8 payroll ----------
rows = q("""select substr(meeting_date,1,4),count(*),round(sum(regular_payroll),2),round(sum(overtime_payroll),2),
            round(100.0*sum(overtime_payroll)/sum(regular_payroll),2) from bill_lists where meeting_date>='2018' group by 1""")
save('overtime_by_year.csv', ['year', 'bill_lists', 'regular_payroll', 'overtime', 'overtime_percent_of_regular'], rows)
P = {r[0]: r for r in rows}
check('overtime growth', round(100 * (P['2025'][3] / P['2019'][3] - 1)), 71)
check('regular growth', round(100 * (P['2025'][2] / P['2019'][2] - 1)), 20)

# ---------- 9 gifts from Township employees and appointees ----------
rows = q("""select member_key,contribution_date,contributor,occupation,employer,amount,source_file,row_number from campaign_contributions
            where upper(employer) in ('NUTLEY TWP','TOWNSHIP OF NUTLEY','TONWSHIP OF NUTLEY','NUTLEY POLICE DEPT','NUTLEY POLICE DEPARTMENT',
            'NUTLEY PARKS DEPT','NUTLEY FIRE DEPARTMENT','NUTLEY DPW') order by 1,2,3""")
save('gifts_from_township_employees.csv', ['recipient', 'date', 'contributor', 'occupation', 'employer_as_printed', 'amount', 'source', 'row'], rows)
STAFF = (len(rows), sum(r[5] for r in rows))
check('staff gifts', STAFF, (85, 19395.0))
by = {}
for r in rows: n, t = by.get(r[0], (0, 0)); by[r[0]] = (n + 1, t + r[5])

check('staff gifts by member', by, {'EVANS': (7, 1390.0), 'KELLY': (1, 250.0), 'PETRACCO': (29, 4555.0), 'SCARPELLI': (16, 5350.0), 'TUCCI': (32, 7850.0)})
check('Greco gifts', q("select sum(amount) from campaign_contributions where upper(contributor) like '%GRECO%' and upper(contributor) not like '%DONNA%'")[0][0], 2750.0)
check('Turnout sole bidder', [x[0][:4] for x in q("select meeting_date from bid_actions where firm like '%urnout%' and kind='one bidder' order by 1")], ['2018', '2019', '2020', '2021', '2021', '2023'])

# ---------- 10 organizations (ORGANIZATIONS.md) ----------
for name in ('shared_officers.csv', 'rescue_squad_timeline.csv'):
    with open(os.path.join(HERE, 'data', name), newline='') as f:
        for r in csv.DictReader(f):
            src = r.get('township_source') or r.get('source')
            if r['page']: quote(src, int(r['page']), r['words_on_page'])
A24, A23 = 'undated_financial_2024_Audit_1ec713.pdf', 'undated_financial_2023_Audit_61eaa6.pdf'
B25, B26 = 'undated_financial_2025_Adopted_User_Friendly_Budget_a62908.pdf', 'undated_financial_2026_Adopted_User_Friendly_Budget_263841.pdf'
MIN24 = '2024-02-06_minutes_BOC_Minutes_-_2-6-24_0c9328.pdf'
for x in [
    (A23, 85, 'abatement agreement was not available as of the date of this audit'),
    (A24, 85, 'abatement agreement was not available as of the date of this audit'),
    (audit, 85, 'abatement agreement was not available as of the date of this audit'),
    (A24, 164, 'did not have a copy of the executed tax abatement agreement'),
    (A24, 164, 'has not prepared a separate billing analysis'),
    (audit, 164, 'a separate billing analysis for tax abatement contracts have been resolved'),
    (MIN24, 24, 'with the good help of our township attorney and his private law office, who did some pro bono work for us'),
    ('undated_township_page_commissioner-mauro-g-tucci.html', 1, 'spearheaded the creation of the Greater Nutley Cancer Foundation'),
    ('undated_township_page_commissioner-dr-joseph-p-scarpelli.html', 1, 'Scarpelli Civic Association'),
    ('2017-04-04_resolution_Resolutions_699434.pdf', 8, 'Salvatore is the son of Mayor Joseph and Sue Scarpelli'),
    ('2019-12-17_resolution_Resolutions_9a82d3.pdf', 16, 'as rent $1.00 per year'),
    ('2020-07-09_minutes_Minutes_eddc90.pdf', 12, 'has spent over $200,000 over the last 10 years with that organization'),
    ('2020-08-11_minutes_Minutes_86e465.pdf', 71, 'we provide the insurance, we provide the building, we provide the maintenance'),
    ('2023-10-19_other_board_Historic_Preservation_Commission_resolutions_HPC_Resolutions_-_10-19-23_330791.pdf', 1, 'lessee of 3 Kingsland Street'),
    ('2026-11-05_resolution_BOC_Resolutions_-_11-5-26_37c895.pdf', 54, 'the payment of $65,000.00 effective January 1, 2027'),
]: quote(*x)

TAX = [  # project, year, billing in the next budget, budget page source, collected per audit, audit source, page
 ('Hackensack Meridian medical school', 2024, '390,887.80', B25, '375,169.83', A24, 82),
 ('100 Metro Boulevard', 2024, '1,246,447.72', B25, '1,261,592.32', A24, 83),
 ('200 Metro Boulevard', 2024, '1,277,414.28', B25, '1,195,337.75', A24, 84),
 ('Nutley Episcopal Senior Housing', 2024, '', '', '52,088.62', A24, 85),
 ('Hackensack Meridian medical school', 2025, '390,887.80', B26, '382,454.88', audit, 82),
 ('100 Metro Boulevard', 2025, '1,246,447.72', B26, '1,011,510.57', audit, 83),
 ('200 Metro Boulevard', 2025, '1,277,414.28', B26, '1,351,252.85', audit, 84),
 ('Nutley Episcopal Senior Housing', 2025, '24,573.45', B26, '60,347.35', audit, 85),
]
for _, _, bill, bsrc, got, asrc, p in TAX:
    if bill: quote(bsrc, 7, bill)
    if got != '60,347.35': quote(asrc, p, got)
quote(audit, 85, '$52,000.00'); quote(audit, 85, '$8,347.35'); quote(audit, 85, '$260,189.00')
save('tax_agreements.csv', ['project', 'year', 'billing_in_next_budget', 'budget_source_p7', 'collected_per_audit', 'audit_source', 'page'], TAX)

GROUPS = [  # label, SQL that picks out the group's spellings, payments, total
 ('Nutley Jr. Raider Booster Club', "(upper(vendor) like '%RAID%' and upper(vendor) like '%BOOSTER%') or upper(vendor)='NUTELY JR RAIDERS CLUB'", 123, 259074.87),
 ('Nutley Family Service Bureau', "upper(vendor) like 'NUTLEY FA%MILY%SERV%' or upper(vendor) like 'NUTLEY FAM I LY%'", 42, 505057.19),
]
rows = []
for g, w, n, tot in GROUPS:
    r = q(f'select meeting_date,vendor,po_number,amount,source_file,page_number from payments where {w} order by meeting_date,po_number')
    check(g, (len(r), round(sum(x[3] for x in r), 2)), (n, tot))
    rows += [(g, *x) for x in r]
save('group_payments.csv', ['group', 'date', 'vendor_as_printed', 'po_number', 'amount', 'source', 'page'], rows)
RAID = GROUPS[0][1]
check('Raiders, all Parks', q(f'select round(sum(parks_property),2) from payments where {RAID}')[0][0], 259074.87)
check('Raiders 2024', paid(f"({RAID}) and meeting_date like '2024%'"), 45091.94)
check('club gifts to Tucci', q("select count(*),sum(amount) from campaign_contributions where member_key='TUCCI' and upper(contributor) like '%RAIDER%'")[0], (4, 2775.0))
check('club gifts to others', q("select count(*) from campaign_contributions where member_key!='TUCCI' and (upper(contributor) like '%RAIDER%' or upper(contributor) like '%BOOSTER%')")[0][0], 0)
check('Bruno firm paid', paid("upper(vendor) like '%BRUNO%FERRARO%'"), 14271.0)
check('Geltrude gifts before the hire', dict(q("select member_key,sum(amount) from campaign_contributions where (upper(contributor) like '%GELTRUDE%' or upper(employer) like '%GELTRUDE%') and contribution_date<'2020-07-09' group by 1")), {'EVANS': 1150.0, 'KELLY': 4000.0, 'TUCCI': 250.0})
for m, d, want in (('RES 60-22', '2022-02-15', 'AYE'), ('RES 37-23', '2023-02-07', 'AYE'), ('RES 170-26', '2026-07-07', 'AYE'), ('RES 300-24', '2024-10-15', 'AYE'), ('RES 283-25', '2025-10-21', 'AYE'), ('RES 285-26', '2026-10-20', 'AYE')):
    check(f'Tucci on {m}', q("select distinct vote from votes where commissioner='TUCCI' and measure_id=? and meeting_date=?", m, d), [(want,)])

# ---------- votes and other totals ----------
v = dict(q("select vote,count(*) from votes where meeting_date>='2019-02-20' group by 1"))
check('votes since 2019-02-20', v, {'ABSENT': 1447, 'ABSTAIN': 49, 'AYE': 16468, 'NAY': 1})
check('Koch', paid("po_number in ('23-04105','23-04107','23-04108','23-04109')"), 156579.0)
check('Iacullo and Martino gifts', q("select count(*),sum(amount) from campaign_contributions where member_key='TUCCI' and contribution_date='2024-06-05' and (upper(contributor) like '%IACULLO%' or upper(contributor) like '%MARTINO%')")[0], (2, 2000.0))
check('Iacullo firm paid', paid("upper(vendor) like '%IACULLO%'"), 54152.53)
check('Iacullo firm gift to Petracco', q("select sum(amount) from campaign_contributions where member_key='PETRACCO' and contribution_date='2024-04-04' and upper(contributor) like 'IACULLO%'")[0][0], 200.0)
check('PO 25-00278', paid("po_number='25-00278'"), 182792.04)
check('Gaccione on it', paid("po_number='25-00278' and upper(vendor) like '%GACCIONE%'"), 7396.0)
print('large orders', BIG, '| December 2024 safety orders', DEC, '| staff gifts', STAFF, by)
print('Inglesino paid', paid("upper(vendor) like '%INGLES%'"), '2025:', paid("upper(vendor) like '%INGLES%' and meeting_date like '2025%'"))
if bad:
    print('\nFAILED\n' + '\n'.join(bad)); sys.exit(1)
print('all checks passed')
