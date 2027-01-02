#!/usr/bin/env python3
"""Rebuild research/data/*.csv from the Nutley database and recheck the reports.

Usage: python3 research/build_research.py [path/to/boc.sqlite3]

Opens the database read-only. The main quotations, votes and totals used in FINDINGS.md,
ORGANIZATIONS.md, CONNECTIONS.md, GIFT_LIMITS_AND_OVERSIGHT.md, DONORS_AND_CERTIFICATIONS.md,
PURCHASING_AND_GRANTS.md, ABSENCES_AND_ABSTENTIONS.md, CLAIMS_VS_RECORDS.md,
PATTERNS_AND_PRICES.md, TAX_DEALS_AND_RESERVES.md, HOUSING_SEWER_AND_TRUST_FUNDS.md,
PARK_LAND_AND_EARLY_AWARDS.md, OVERLAP_MAP.md, SPILL_DATA_CENTER_AND_BIDS.md, NOTICES_RATES_AND_PRICES.md, EARLIER_RESEARCH_REVIEW.md,
DEBT_BUDGET_FORMS_AND_LEAVE_PAY.md, WATER_AND_BUILDING_PERMITS.md, PARTY_COMMITTEES_AND_SOURCES.md, HEALTH_COSTS_AND_AMBULANCE_BILLING.md, STATE_CHECKLIST_LEAD_AND_HOUSING.md, DISTRESS_AID_AND_CLOSED_SESSIONS.md, STORM_MONEY_AND_OLD_PROJECTS.md, WEIGHTS_AND_DATA_FIXES.md, THIRD_PARTY_VIEWS.md, PAYROLL_AND_CASH_CHECK.md, HOW_IT_UNFOLDED.md, HOW_TO_READ_THE_EVIDENCE.md, MEETINGS_WITHOUT_MINUTES.md, SUGGESTED_QUERIES_TESTED.md, LIMITS_LIFTED.md, WHAT_RESIDENTS_COULD_SEE.md, TAXES_AND_VALUES_COMPARED.md, NEWS_AND_BUSINESS_STATEMENTS.md, PAY_ORDINANCES.md, WHAT_WAS_WITHHELD.md, WATER_MONEY_AND_SUPPLY.md, FRANKLIN_AVENUE_LAND.md, OWNERS_SEATS_AND_DISCLOSURES.md, PRISM_DEAL.md, OTHER_AGENTS_REVIEWED.md, THE_BIG_PICTURE.md, WASHINGTON_AVENUE_WAREHOUSE.md, THE_TOWNS_OWN_PLAN.md, NUTLEY_BESIDE_ITS_NEIGHBORS.md, START_HERE.md and HOW_RELIABLE_IS_THIS.md are listed below; the script exits with status 1 if any of them no longer matches. It proves that words and
figures were copied correctly. It cannot prove that I read them the right way. Checks against audit
figures need the audit PDFs in data/pdfs; without them the script skips those checks and says how many.
It does not rebuild sixty-six hand-made tables: warehouse_rule_timeline.csv, warehouse_missing_items.csv, master_plan_vs_actions.csv, master_plan_2022_answers.csv, resident_survey_2019.csv and ordinance_start_dates.csv (every Township page they cite is looked up below), rate_versions.csv (sums checked below; the December 31 column comes from a newsletter), neighbor_growth.csv, neighbor_measures.csv and elected_health_by_year.csv (from State budget data), neighbor_meetings.csv (Belleville and Clifton counted from their own minutes), essex_levy_by_year.csv (from the State's tax tables), shared_aid_by_year.csv, last_minute_cuts.csv and budget_first_shown.csv (every figure is looked up on its page below), direction_of_errors.csv, who_is_watching.csv, labelled_money.csv, finding_map.csv, tie_test_rows.csv, unsure_connections.csv, rival_explanations.csv and papers_that_settle_most.csv (my own sorting, explained in THE_BIG_PICTURE.md; the counts are checked below), mistake_evidence.csv (my own mistakes, checked against the list in HOW_RELIABLE_IS_THIS.md), state_business_registry.csv (from the State's company list), state_water_loss.csv and state_water_reports.csv (from Jersey WaterCheck, a public site that uses the State's water figures) and essex_water_supply.csv (from the State's supply sheets; all three have their sums or rankings checked below), pay_ceilings_by_job.csv (read from four pay ordinances; every figure is looked up on its page below), old_bill_list_totals.csv and old_payments_named_firms.csv (read from the scanned minutes of 2010 to 2015; the totals and amounts are checked against the pages below), posting_times.csv (upload times given by the Township's and the schools' file servers), essex_tax_comparison.csv, assessment_evenness.csv and property_values_vs_sales.csv (from State tax and sale files), garbage_price_by_town.csv (from three towns' papers and one news summary), payroll_by_pay_date.csv (every amount is looked up on its page below), overtime_by_department.csv, cash_paid_vs_approved.csv, cash_paid_lines.csv (from the audits, looked up on each page below), newsletter_votes_2026.csv, meeting_recordings_2026.csv, essex_tax_rates.csv (from State tables), pension_case_timeline.csv and third_party_views.csv (from outside websites), payment_fixes.csv (applied to the payments before any check runs), bill_list_check.csv, findings_index.csv (the script fills in its last four columns) and table_guide.csv (all checked below), organizations.csv (from IRS files), shared_officers.csv,
rescue_squad_timeline.csv, connections.csv, sewer_commission_shared_firms.csv,
fema_ida_projects.csv (from FEMA), oversight_rulings.csv, transit_union_gifts.csv (from
IRS filings), rescue_plan_projects.csv (from Treasury), state_contaminated_sites.csv (from the State's map layer), rescue_plan_reclassified.csv (checked below), earlier_claims_checked.csv, public_building_permits.csv (from the State's permit data), water_violations.csv and epa_water_orders.csv (from EPA)
party_committee_overlap.csv (from election results), older_repo_sources_checked.csv
and water_report_lead_limit.csv (read from the Township's yearly water reports). It does recheck the Township
page and words given in the second and third. It cannot recheck outside websites or the recordings.
"""
import concurrent.futures, csv, datetime as dt, os, random, re, shutil, sqlite3, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'data', 'boc.sqlite3')
con = sqlite3.connect(f'file:{os.path.abspath(DB)}?mode=ro', uri=True)
q = lambda sql, *a: con.execute(sql, a).fetchall()
flat = lambda t: re.sub(r'\s+', ' ', t or '')
bad = []

# ---------- corrected payments ----------
# The payment lists in the database miss some lines and misread others. data/payment_fixes.csv holds each
# correction with its page. They are applied here to a temporary table that stands in for `payments`, so every
# total below uses the corrected figures. The database itself is not changed. For the uncorrected rows,
# query main.payments.
DEPTS = ['public_affairs', 'revenue_finance', 'public_safety', 'public_works', 'parks_property', 'water_sewer_utility']
con.execute('create temp table payments as select * from main.payments')
con.execute('create index temp.payments_row on payments(source_file, page_number, line_no)')
con.execute('create index temp.payments_po on payments(po_number)')
FIXES = list(csv.DictReader(open(os.path.join(HERE, 'data', 'payment_fixes.csv'))))
for x in FIXES:
    key = (x['source_file'], int(x['page']), int(x['line_no']))
    split = [float(x[d]) if x[d] else None for d in DEPTS]
    if x['action'] == 'add':
        vk = re.sub(r'[^A-Z0-9]', '', x['payee'].upper()) if x['payee'][:1] != '(' else 'PERSON' + x['order']
        con.execute('insert into temp.payments values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    (*key, x['meeting_date'], x['order'] or None, x['payee'], vk, float(x['new_amount']), *split, 'added from the page', ''))
        continue
    where = ' where source_file=? and page_number=? and line_no=?'
    if x['action'] == 'remove': n = con.execute('delete from temp.payments' + where, key).rowcount
    else:
        n = 1
        if x['action'] == 'change': n = con.execute('update temp.payments set amount=?' + where, (float(x['new_amount']), *key)).rowcount
        if any(split): n = con.execute('update temp.payments set ' + ','.join(d + '=?' for d in DEPTS) + where, (*split, *key)).rowcount
    if n != 1: sys.exit(f'payment_fixes.csv: no single row for {key}')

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

# ---------- 2 large orders with no formal mention of the vendor ----------
# Every order numbered 2017 or later and above the bid limit is put in one of four groups: not a
# purchase, storm order (finding 2), vendor named in a formal record, or vendor not named. The first
# version of this test used a hand-picked vendor list and missed the largest case.
NOT_PURCHASE = re.compile(r"NJ ?SHBP|LIBRARY|ESSEX C(TY|NTY|OUNTY)|COUNTY OF ESSEX|JIF|JOINT INS|JNT\. INS|JERSEY DIST|VALLEY (WATER|SEWER)|RETIR|"
    r"SCHOOL|BOARD OF ED|PAYROLL|UNEMPLOY|TAX|LIEN|CUST |CUST/|TRUST|BANK|CEDE|FNA|FUNDPALITY|TOWNSHIP|DEPT|777 ?NUTLEY|TRYSTONE|EFFECT LAKE|GREYMORR|"
    r"BALA PART|CLEMENTE|888 MAPLE|PAM INV|DAXUAN|ISAAC MORAD|MEERKAT|HWCS|INCOME ONE|PHOENIX FUND|NUTCLIF|P\.S\.E|FLOOD IN|CREDIT UNION|FAMILY SERV|"
    r"CHRISTIANA|HOFFMANN-LA|WSFS|DSHC|HONEYBADGER|TALLY DUNKY|CAMBRIDGE H|DELTA DENTAL|MUSEUM|T/N |PSE", re.I)
SKIP_PO = {'17-00263': 'a payroll transfer and a truck repair share the number', '18-00019': 'two different payees share the number', '19-03577': 'the Board approved this fire truck in public (RES 261-19) without naming the dealer'}
ALIAS = [('GABRIELLI', 'gabrielli'), ('GEN-EL', r'gen-? ?el\b'), ("O'TOOLE", r'o.?toole'), ('TILCON', 'tilcon'), ('VERMEER', 'vermeer'),
    (r'D\.L\.S', r'd\.? ?l\.? ?s\.? contracting'), (r'A\.J\.M', r'a\.? ?j\.? ?m\.? contractors'), ('D & L', r'd ?& ?l paving'),
    ('EMERGENCY VEH', r'(new jersey|nj|n\.j\.) emergency vehicle'), ('ALL AMERICAN FORD', 'all american ford'), ('IPS GROUP', r'\bips\b'), ('BOBCAT', 'bobcat'),
    ('LAWMEN', 'lawmen'), ('CIOCCA', 'ciocca'), ('MALL CHEV', 'mall chev'), ('PELLEGR', 'pellegrino'), ('NIELSEN', 'nielsen (ford|of|dodge)'), ('PEIRCE', 'peirce'),
    ('STRYKER', 'stryker'), ('CAMPBELL FR', 'freightliner'), ('CHRISTMAS', 'christmas spect'), ('LOMBARDY', 'lombardy'), ('TONY SAN', 'tony sanchez'),
    ('PREMIER GR', 'premier group'), ('BASSO', 'basso'), ('CIFELLI', 'cifelli'), ('INGLESINO|ING LES', 'inglesino'), ('ROTONDI', 'rotondi'), ('GACCIONE', 'gaccione'),
    ('SCARIN', 'scarinci'), ('SANZARI', 'sanzari'), ('TOPOLOG', 'topology'), ('GINGERELLI', 'gingerelli'), ('PEN ?NON', 'pennoni'), ('MERCURY', 'mercury'),
    ('CHEVROLET NATL', 'national auto fleet'), ('SAFE-T', r'safe-t\b'), ('HEN ?D', 'hendricks'), ('PIRO', 'piro'), ('MASON', r'w\.? ?b\.? ?mason'),
    ('TIMMERMAN', 'timmerman'), ('CASCIANO', 'casciano|pmc assoc'), ('CDW', 'cdw'), ('SHI INT', 'shi int'), ('DITSCHMAN', 'ditschman|flemington ford'),
    ('TURN-OUT', 'turn-?out fire'), ("FRANK'S TR", r"frank.s truck"), ('MOTOROLA', 'motorola'), ('BEYER', 'beyer (ford|fleet|bro)'), ('BADGER', 'badger met'),
    ('WINNER', 'winner ford'), ('KOCH', 'koch 33'), ('OCEAN COMP', 'ocean comp'), ('POLLARD', 'pollard'), ('WATCHGUARD', 'watch ?guard')]
GENERIC = set('the inc llc corp company and ltd llp group services service incorporated enterprises assoc associates corporation new jersey'.split())

def name_pattern(vendor):
    for a, b in ALIAS:
        if re.search(a, vendor, re.I): return b
    w = [x for x in re.findall(r'[a-z0-9]+', vendor.lower().replace("'", '')) if len(x) > 2 and x not in GENERIC]
    return r'\b' + r'[^a-z0-9]{1,4}(?:and |of |& )?'.join(w[:2]) if w else re.escape(vendor.lower())

own = "source_file>='2015' and source_file<'2027' and source_file not like '%planning%' and source_file not like '%zoning%' and source_file not like '%other_board%'"
formal = [(s[:10], flat(t).lower()) for s, t in q(f"""select source_file,text from pages where {own}
        and (source_file like '%_resolution%' or source_file like '%_agenda%' or source_file like '%_ordinance%' or source_file like '%_public_notice%')""")]
spoken = [(s[:10], flat(t).lower()) for s, t in q(f"select source_file,text from pages where {own} and source_file like '%_minutes%'")]
memo = {}
def said(pat, where, docs):
    if (pat, where) not in memo:
        r = re.compile(pat); must = re.fullmatch(r'\\b([a-z0-9]+)(?:\[\^a-z0-9\]\{1,4\}\(\?:and \|of \|& \)\?([a-z0-9]+))?', pat)
        w = max((x for x in must.groups() if x), key=len) if must else ''   # a page must hold this word, so look for it first: same answer, much faster
        memo[pat, where] = [d for d, t in docs if w in t and r.search(t)]
    return memo[pat, where]
# State maximum in force at the end of the order's year. Nutley's own limit may have been lower: see bid_limits.csv
limit = lambda d: 40000 if d < '2020-07' else 44000 if d < '2025-07' else 53000
_said30 = said   # a later block reuses the short name
DEPT = ['Public Affairs', 'Revenue and Finance', 'Public Safety', 'Public Works', 'Parks and Public Property', 'Water']
rows, under = [], []
for po, name, tot, a, b in q("""select po_number,min(vendor),round(sum(amount),2),min(meeting_date),max(meeting_date) from payments
        where po_number glob '[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9]' and po_number>='17-' group by 1 having sum(amount)>=30000"""):
    if NOT_PURCHASE.search(name) or po in SKIP_PO or po in IDA: continue
    y, pat = 2000 + int(po[:2]), name_pattern(name)
    since = f'{y-1}-01'
    if [d for d in said(pat, 'formal', formal) if since <= d <= b]: continue
    if tot < limit(f'{y}-12'):
        if '2017-11-08' <= a <= '2025-10-07' and po < '25-03': under.append(tot)
        continue
    d = q("""select coalesce(sum(public_affairs),0),coalesce(sum(revenue_finance),0),coalesce(sum(public_safety),0),coalesce(sum(public_works),0),
        coalesce(sum(parks_property),0),coalesce(sum(water_sewer_utility),0) from payments where po_number=?""", po)[0]
    s = q('select source_file,page_number from payments where po_number=? order by meeting_date limit 1', po)[0]
    m = sorted({x for x in said(pat, 'spoken', spoken) if since <= x <= b})
    rows.append((name, po, tot, DEPT[d.index(max(d))] if sum(d) else '', a, b, '; '.join(m), *s))
rows.sort(key=lambda r: -r[2])
save('large_orders_vendor_not_named.csv', ['vendor', 'po_number', 'total', 'department', 'first_paid', 'last_paid', 'said_aloud_in_minutes', 'source', 'page'], rows)
BIG = (len(rows), round(sum(r[2] for r in rows), 2))
UNDER = (len(under), round(sum(under), 2))
OCEAN = [r for r in rows if 'OCEAN' in r[0]]
ROWS56 = rows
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
# bill_lists keeps only one payroll on nights with two, so these totals come from payroll_by_pay_date.csv.
# Each amount there must be printed on its page, unless the scan was so poor that I read it by eye.
_PAY = list(csv.DictReader(open(os.path.join(HERE, 'data', 'payroll_by_pay_date.csv'))))
_dig = lambda t: re.sub(r'\D', '', t or '')
for r in _PAY:
    if r['how_read'] == 'printed text' and _dig(f"{float(r['amount']):.2f}") not in _dig(''.join(t for t, in q('select text from pages where source_file=? and page_number=?', r['source_file'], int(r['page'])))):
        bad.append(f"payroll {r['pay_date']} {r['kind']} {r['amount']} isn't on its page")
rows = []
for y in sorted({r['pay_date'][:4] for r in _PAY}):
    k = lambda name: [float(r['amount']) for r in _PAY if r['pay_date'][:4] == y and r['kind'] == name]
    rows.append((y, len(k('regular')), round(sum(k('regular')), 2), round(sum(k('overtime')), 2), round(100 * sum(k('overtime')) / sum(k('regular')), 2)))
save('overtime_by_year.csv', ['year', 'payrolls', 'regular_payroll', 'overtime', 'overtime_percent_of_regular'], rows)
P = {r[0]: r for r in rows}
check('overtime growth', round(100 * (P['2025'][3] / P['2019'][3] - 1)), 76)
check('regular growth', round(100 * (P['2025'][2] / P['2019'][2] - 1)), 26)
check('payroll years', [P[y][2:4] for y in ('2018', '2019', '2025')], [(20537790.83, 1006342.25), (21136481.50, 1060610.88), (26605412.76, 1865598.83)])
_od = {r['year']: sum(float(r[k]) for k in ('public_safety', 'water_and_sewer', 'public_works', 'parks')) for r in csv.DictReader(open(os.path.join(HERE, 'data', 'overtime_by_department.csv')))}
if any(not .9 * P[y][3] < v <= P[y][3] + 5 for y, v in _od.items() if y != '2021'): bad.append('overtime by department does not fit the yearly totals')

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
 ('Nutley Jr. Raider Booster Club', "(upper(vendor) like '%RAID%' and upper(vendor) like '%BOOSTER%') or upper(vendor)='NUTELY JR RAIDERS CLUB'", 126, 272750.71),
 ('Nutley Family Service Bureau', "upper(vendor) like 'NUTLEY FA%MILY%SERV%' or upper(vendor) like 'NUTLEY FAM I LY%'", 43, 515473.82),
]
rows = []
for g, w, n, tot in GROUPS:
    r = q(f'select meeting_date,vendor,po_number,amount,source_file,page_number from payments where {w} order by meeting_date,po_number')
    check(g, (len(r), round(sum(x[3] for x in r), 2)), (n, tot))
    rows += [(g, *x) for x in r]
save('group_payments.csv', ['group', 'date', 'vendor_as_printed', 'po_number', 'amount', 'source', 'page'], rows)
RAID = GROUPS[0][1]
check('Raiders, all Parks', q(f'select round(sum(parks_property),2) from payments where {RAID}')[0][0], 272750.71)
check('Raiders 2024', paid(f"({RAID}) and meeting_date like '2024%'"), 45091.94)
check('club gifts to Tucci', q("select count(*),sum(amount) from campaign_contributions where member_key='TUCCI' and upper(contributor) like '%RAIDER%'")[0], (4, 2775.0))
check('club gifts to others', q("select count(*) from campaign_contributions where member_key!='TUCCI' and (upper(contributor) like '%RAIDER%' or upper(contributor) like '%BOOSTER%')")[0][0], 0)
check('Bruno firm paid', paid("upper(vendor) like '%BRUNO%FERRARO%'"), 14271.0)
check('Geltrude gifts before the hire', dict(q("select member_key,sum(amount) from campaign_contributions where (upper(contributor) like '%GELTRUDE%' or upper(employer) like '%GELTRUDE%') and contribution_date<'2020-07-09' group by 1")), {'EVANS': 1150.0, 'KELLY': 4000.0, 'TUCCI': 250.0})
for m, d, want in (('RES 60-22', '2022-02-15', 'AYE'), ('RES 37-23', '2023-02-07', 'AYE'), ('RES 170-26', '2026-07-07', 'AYE'), ('RES 300-24', '2024-10-15', 'AYE'), ('RES 283-25', '2025-10-21', 'AYE'), ('RES 285-26', '2026-10-20', 'AYE')):
    check(f'Tucci on {m}', q("select distinct vote from votes where commissioner='TUCCI' and measure_id=? and meeting_date=?", m, d), [(want,)])

# ---------- CONNECTIONS.md ----------
C = [
 ('2016-05-17_minutes_Minutes_22cd74.pdf', 62, "they're both my brothers, Gerard and Tommy"),
 ('2012-02-07_minutes_Minutes_41e94f.pdf', 10, 'I have two wingmen: my brothers. Gerard'),
 ('2012-02-07_minutes_Minutes_41e94f.pdf', 10, 'And my brother Tom.'),
 ('2012-02-07_minutes_Minutes_41e94f.pdf', 9, 'Gerard'),
 ('2012-05-15_minutes_Minutes_02b658.pdf', 68, "He's not only my brother and my partner, but he's also my friend"),
 ('2017-03-21_minutes_Minutes_46b8eb.pdf', 9, 'a credit that we got because of an error -- an internal error that was made at Passaic Valley'),
 ('2020-03-03_resolution_Resolutions_8365c2.pdf', 7, 'duly desires to become a member of the North Jersey Wastewater Cooperative Pricing System'),
 ('2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf', 2, 'Mr. Gerard Tucci as the representative for the owners'),
 ('2025-09-16_minutes_BOC_Minutes_-_9-16-25_c9bd55.pdf', 49, 'I have a brother who is part of an investment group who actually purchased that property, along with 800 Bloomfield Avenue'),
 ('2025-09-16_minutes_BOC_Minutes_-_9-16-25_c9bd55.pdf', 48, 'I have no interest whatsoever in that building'),
 ('2026-03-03_resolution_BOC_Resolutions_-_3-3-26_82acd2.pdf', 19, '2020 CAN-AM Defender -- VIN 3JBUBAX41LK000082 $200.00'),
 ('2026-02-03_minutes_BOC_Minutes_-_2-3-26_5c4fde.pdf', 17, '5,337 miles'),
 ('2025-11-05_resolution_BOC_Resolutions_-_11-5-25_6cee55.pdf', 2, 'Defender'),
 ('2026-05-19_resolution_BOC_Resolutions_-_5-19-26_605ab6.pdf', 13, 'with no bid on said vehicle'),
 ('2026-05-19_resolution_BOC_Resolutions_-_5-19-26_605ab6.pdf', 13, '$425.00'),
 ('2025-09-16_resolution_BOC_Resolutions_-_9-16-25_54d426.pdf', 4, 'through a non-fair and non-open contract'),
 ('2025-09-16_resolution_BOC_Resolutions_-_9-16-25_54d426.pdf', 4, 'in the previous one year'),
 ('2025-09-16_minutes_BOC_Minutes_-_9-16-25_c9bd55.pdf', 34, 'over $100,000'),
 ('2018-09-18_minutes_Minutes_e50ccc.pdf', 70, "JIF meeting today, of which I'm the chairman"),
 ('2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf', 27, 'No. 338-23'),
 ('undated_township_page_commissioner-dr-joseph-p-scarpelli.html', 1, 'Executive Secretary to the Essex County Mental Health Advisory Board'),
 ('undated_public_notice_Public_Notices_Contracts_Awarded_-_December_1_2026_Meeting_20261201_CONTRACT_AD_e8a830.pdf', 1, 'Paid by the Suburban Metro Joint Insurance Fund'),
]
for x in C: quote(*x)
for d, want in (('2024-04-02', ('3/1/24', '3/12/24')), ('2024-12-17', ('11/14/24',)), ('2025-01-07', ('12/3/24', '12/4/24')), ('2025-02-04', ('1/28/25', '1/29/25'))):
    src = q("select distinct source_file from pages where source_file like ?", d + '_report_Shade_Tree%')
    days = {m for (s,) in src for (t,) in q('select text from pages where source_file=? and page_number=2', s) for l in t.splitlines() if '800 Bloomfield' in l for m in re.findall(r'\d+/\d+/\d\d', l)[:1]}
    check(f'tree work at 800 Bloomfield, report of {d}', days, set(want))

SEWER = "upper(vendor) like 'PASSAIC VALLEY SE%'"
rows = q(f'select meeting_date,vendor,po_number,amount,source_file,page_number from payments where {SEWER} order by meeting_date,po_number')
save('sewer_commission_payments.csv', ['date', 'vendor_as_printed', 'po_number', 'amount', 'source', 'page'], rows)
check('sewer commission, all', (len(rows), round(sum(r[3] for r in rows), 2)), (54, 38667270.84))
check('sewer commission to May 2025', paid(f"{SEWER} and meeting_date<'2025-05-07'"), 31240366.16)
orders = {r[2] for r in rows}
hits = [x for x in q("select meeting_date,raw_text from vote_exceptions where upper(commissioner) like '%TUCCI%'") if any(o in (x[1] or '') for o in orders)]
check('Tucci exceptions on sewer orders', hits, [])

rows = q("select contribution_date,recipient,contributor,employer,amount,row_number from campaign_contributions where upper(employer) like '%BELLEVILLE%' order by 1,2")
save('belleville_employer_gifts.csv', ['date', 'recipient', 'contributor_as_printed', 'employer_as_printed', 'amount', 'elec_row'], rows)
check('Belleville gifts', (len(rows), sum(r[4] for r in rows)), (19, 4535.0))
bell = {}
for r in rows: bell[r[1].split(',')[0]] = bell.get(r[1].split(',')[0], 0) + r[4]
check('Belleville gifts by recipient', bell, {'KELLY': 2410.0, 'TUCCI': 1250.0, 'PETRACCO': 625.0, 'SCARPELLI': 250.0})
check('Minichini gifts', sum(r[4] for r in rows if 'MIN' in r[2] and 'CHINI' in r[2]), 2710.0)

rows = q("select meeting_date,measure_id,sponsor,description,source_file,page_number from agenda_items where description like '%Searle%' and (description like '%isk%anager%') order by 1")
save('risk_manager_awards.csv', ['date', 'measure', 'sponsor', 'agenda_words', 'source', 'page'], [(*r[:3], flat(r[3]), *r[4:]) for r in rows])
check('risk manager awards', (len(rows), {r[2] for r in rows}), (13, {'TUCCI'}))
check('Searle gifts to Tucci', q("select count(*),sum(amount) from campaign_contributions where member_key='TUCCI' and (upper(contributor) like '%SEARLE%' or upper(employer) like '%SEARLE%')")[0], (11, 7000.0))
check('insurance fund', paid("upper(vendor) like 'SUB%JIF%' or upper(vendor) like 'SUB%JOINT INS%'"), 15421307.13)
check('Chasan gifts', q("select recipient,contribution_date,amount from campaign_contributions where upper(contributor) like '%CHASAN%' or upper(employer) like '%CHASAN%' order by 2"), [('TUCCI, MAURO G', '2020-04-07', 1800.0), ('TUCCI, MAURO G', '2024-06-04', 2000.0)])
check('Chasan paid by Township', q("select count(*) from payments where upper(vendor) like '%CHASAN%'")[0][0], 0)
check('Canova gift', q("select recipient,contribution_date,amount from campaign_contributions where upper(contributor)='MARCO CANOVA'"), [('TUCCI, MAURO G', '2019-02-27', 700.0)])
check('Cafone gifts to Petracco', q("select contribution_date,amount from campaign_contributions where member_key='PETRACCO' and upper(contributor) in ('DENISE CAFONE','PAUL CAFONE') order by 1"), [('2024-03-28', 1000.0), ('2025-09-16', 100.0)])
check('Dynamic Municipal paid', paid("upper(vendor) like 'DYNAMIC MUN%'"), 20250.0)
check('Bartlett paid', paid("upper(vendor) like '%DEYANIRA%'"), 14980.0)
check("O'Toole Scrivo paid", paid("upper(vendor) like '%TOOLE%'"), 276907.50)
check('Artistic Fence paid', paid("upper(vendor) like '%ARTISTIC FENCE%'"), 32076.77)
check('Motorcycle Mall, Parks 2020', q("select amount from payments where po_number in ('20-01753','20-02851') and parks_property=amount order by 1"), [(10208.86,), (21170.11,)])
for m, d, who, want in (('RES 58-20', '2020-03-03', 'TUCCI', 'AYE'), ('RES 26-26', '2026-02-03', 'TUCCI', 'AYE'), ('RES 142-17', '2017-06-20', 'SCARPELLI', 'AYE'), ('RES 230-17', '2017-10-17', 'SCARPELLI', 'AYE'), ('RES 142-23', '2023-06-20', 'SCARPELLI', 'AYE'), ('RES 163-26', '2026-07-07', 'SCARPELLI', 'AYE'), ('RES 305-25', '2025-11-17', 'SCARPELLI', 'AYE'), ('RES 338-23', '2023-12-19', 'SCARPELLI', 'AYE')):
    check(f'{who} on {m}', q('select distinct vote from votes where commissioner=? and measure_id=? and meeting_date=?', who, m, d), [(want,)])
for m, d in (('RES 247-25', '2025-09-16'), ('RES 275-26', '2026-10-20'), ('RES 69-25', '2025-03-04'), ('RES 21-26', '2026-02-03')):
    check(f'5-0 on {m}', q('select count(distinct commissioner),min(vote),max(vote) from votes where measure_id=? and meeting_date=?', m, d), [(5, 'AYE', 'AYE')])
check('RES 43-26 has no recorded vote', q("select count(*) from votes where measure_id='RES 43-26'")[0][0], 0)

# ---------- GIFT_LIMITS_AND_OVERSIGHT.md ----------
O18, M18 = '2018-12-04_ordinance_Ord_3403_Adopt_becc10.pdf', '2018-12-04_minutes_Minutes_55f3d3.pdf'
R19, R20 = '2019-11-07_resolution_Resolutions_535108.pdf', '2020-11-17_resolution_Resolutions_9f1d61.pdf'
ROOF, NOV26 = '2026-03-03_resolution_BOC_Resolutions_-_3-3-26_82acd2.pdf', '2026-11-05_resolution_BOC_Resolutions_-_11-5-26_37c895.pdf'
A22, SQUAD = 'undated_financial_2022_Audit_71a61f.pdf', '2025-12-02_resolution_BOC_Resolutions_-_12-2-25_1e3749.pdf'
for x in [
    (O18, 3, 'banking, insurance or other consulting service'), (O18, 3, 'within one calendar year immediately preceding the date of the contract'),
    (O18, 4, 'a maximum of $300 per calendar year'), (O18, 2, 'any person who owns 10% or more'), (O18, 2, 'all partners or officers of such an entity'),
    (O18, 5, 'No contract subject to this ordinance may be renewed, extended'), (O18, 5, 'shall receive a sworn statement'),
    (O18, 6, 'There is no exemption for contracts awarded pursuant to a "Fair and Open Process"'), (O18, 6, 'within 30 days after the date on which the applicable ELEC report is published'),
    (O18, 7, 'rounded to the nearest $10.00'), (O18, 8, 'twenty (20) days following the final adoption'),
    ('2024-01-16_ordinance_BOC_Ord_3539_Adopt_96f775.pdf', 1, 'retroactive to January 1, 2023'),
    ('2024-01-16_ordinance_BOC_Ord_3539_Adopt_96f775.pdf', 1, 'to impose more restrictive pay-to-play provisions than those in State Law'),
    ('2018-11-07_minutes_Minutes_cc8525.pdf', 6, "no different than the pay-to-play rules we follow under the state statute"),
    ('2018-11-07_minutes_Minutes_cc8525.pdf', 6, 'to have our state aid released for $4.1 million'),
    (M18, 59, "if it's an open and fair bid, it's -- they're not required to comply with those other requirements"),
    (M18, 60, "That's why it's called a fair and open process"), (M18, 61, 'our procedures will not change at all'), (M18, 61, 'we had been following this'),
    (R19, 17, 'authorize the extension of the contract between C. Walter Searle'), (R19, 17, 'will not exceed $40,000.00 per year'),
    (R19, 17, 'Suburban Essex Joint Insurance Fund 2020 budget'), (R19, 12, 'will not exceed $10,000 per year'),
    (R20, 29, 'shall not exceed $40,000.00 per year for 2021 and 2022'), (R20, 31, 'with the option to extend for one additional year'),
    (R20, 12, 'will comply with all laws'),
    ('2015-03-03_minutes_Minutes_678cc1.pdf', 8, 'I abstain. I do some business with Searle Insurance'),
    ('2015-11-23_minutes_Minutes_4ac7be.pdf', 77, 'I will abstain. I do some business with Searle'),
    ('2017-12-05_minutes_Minutes_b40fd2.pdf', 20, 'I have to abstain, only because I do business with Bobby Searle'),
    (ROOF, 22, 'subject to the adoption of Capital Ordinance No. 3609'), (ROOF, 22, 'is over 35 years old'), (ROOF, 22, 'significant winter storm damage'),
    (ROOF, 22, 'notified the Purchasing Agent in writing'), (ROOF, 22, 'not to exceed $395,000'),
    ('2026-04-07_ordinance_BOC_Ord_3609_-_Adopt_3d6cfc.pdf', 1, 'PUBLIC HEARING: APRIL 7, 2026'),
    ('2025-11-05_resolution_BOC_Resolutions_-_11-5-25_6cee55.pdf', 7, 'not to exceed $100,000.00 for the year'),
    ('2011-09-06_minutes_Minutes_11e957.pdf', 149, 'Has your municipality adopted a pay-to-play ordinance'),
    ('2012-09-18_minutes_Minutes_25af1c.pdf', 41, 'Has your municipality adopted a pay-to-play ordinance'),
    ('2013-11-07_minutes_Minutes_421ac4.pdf', 89, 'Has your municipality adopted a pay-to-play ordinance'),
    ('undated_financial_2011_Audit_dae8db.pdf', 14, 'Donation from NVERS 100,000.00 58,000.00'), ('undated_financial_2012_Audit_c5f3f8.pdf', 15, 'Donation from NVERS 50,000.00 40,000.00'),
    ('undated_financial_2013_Audit_daea24.pdf', 15, 'Donation from NVERS 50,000.00 12,326.86'),
    (SQUAD, 16, '$242, 231.72'), (SQUAD, 16, 'Contract No. 23/24-38'), (SQUAD, 16, 'Contract No.23/24-28'),
    (NOV26, 35, 'original invoice totaling $242,231.72'), (NOV26, 35, 'reducing the amount due to $159,485.11'),
    (A22, 91, 'Hurricane Ida Insurance Reimbursements 1,225,304.37'), (A22, 91, 'Hurricane Ida F.E.M.A. Reimbursements 637,218.60'),
    (A23, 89, 'Hurricane Ida Insurance Reimbursements 1,852,588.83'), (A23, 89, 'Hurricane Ida F.E.M.A. Reimbursements 952,493.05'),
    (A24, 111, 'Hurricane Ida F.E.M.A. Reimbursements 230,877.25'),
    (A22, 156, 'F.E.M.A. Hurricane Ida 97.036 637,219'), (A22, 157, 'Findings and Questioned Costs for Federal Awards: - The audit did not disclose any audit findings'),
    (A23, 154, 'F.E.M.A. Hurricane Ida 97.036 952,493.05'), (A23, 155, 'Findings and Questioned Costs for Federal Awards: - The audit did not disclose any audit findings'),
    ('2022-03-15_resolution_BOC_Resolutions_-_3-15-22_0bc0d2.pdf', 14, 'twelve (12) months from the date of Major Hurricane Ida'),
    ('2022-04-19_resolution_BOC_Resolutions_-_4-19-22_b439fd.pdf', 7, 'the Township makes no admissions as to any liability'),
    ('2022-04-19_resolution_BOC_Resolutions_-_4-19-22_b439fd.pdf', 7, '($22,500.00)'),
    ('2023-02-07_resolution_BOC_Resolutions_-_2-7-23_aa9698.pdf', 11, 'Raymond Reddin be appointed the Municipal Township Prosecutor'),
]: quote(*x)
check('Ida money received', round(1225304.37 + 1852588.83 + 637218.60 + 952493.05 + 230877.25, 2), 4898482.10)
for no, f, p in (('263-19', R19, 12), ('267-19', R19, 17), ('279-20', R20, 29), ('281-20', R20, 31)):
    t = page(f, p).lower()
    check(f'RES {no} silent on gifts', [w for w in ('sworn', 'contribution', 'disclosure') if w in t], [])
    check(f'RES {no} opponents', q("select count(*) from votes where measure_id=? and vote not in ('AYE','ABSENT')", 'RES ' + no)[0][0], 0)
    check(f'RES {no} Tucci', q("select vote from votes where measure_id=? and commissioner='TUCCI'", 'RES ' + no), [('AYE',)])
    check(f'RES {no} sponsor', q("select distinct sponsor from agenda_items where measure_id=? and description like '%Searle%'", 'RES ' + no), [('TUCCI',)])

WIN = "contribution_date between '2018-12-24' and '2022-12-31'"
check('gifts in the ordinance period', q(f'select count(*),sum(amount) from campaign_contributions where {WIN}')[0], (109, 64025.0))
TEST = [  # donor pattern, contracts to compare
 ('SEARLE', (('RES 263-19', '2019-11-07'), ('RES 267-19', '2019-11-07'), ('RES 279-20', '2020-11-17'), ('RES 281-20', '2020-11-17'))),
 ('GRECO', (('RES 323-21', '2021-11-30'),)), ('IACULLO', (('RES 112-22', '2022-04-05'),)), ('MARTINO', (('RES 112-22', '2022-04-05'),)),
 ("O'TOOLE", (('RES 296-23', '2023-11-21'),)), ('SCRIVO', (('RES 296-23', '2023-11-21'),)), ('REDDIN', (('RES 38-23', '2023-02-07'),)),
]
rows, totals = [], {}
for pat, awards in TEST:
    for d, rec, who, emp, amt, n in q(f"select contribution_date,member_key,contributor,employer,amount,row_number from campaign_contributions where {WIN} and upper(contributor) like ? order by 1", f'%{pat}%'):
        totals[pat] = totals.get(pat, 0) + amt
        for m, a in awards:
            gap = (dt.date.fromisoformat(a) - dt.date.fromisoformat(d)).days
            if gap > 0: rows.append((d, rec, who, emp, amt, n, m, a, gap, 'yes' if gap <= 365 and amt > 300 else 'no'))
save('gift_limit_test.csv', ['gift_date', 'recipient', 'donor_as_printed', 'employer_as_printed', 'amount', 'elec_row', 'award', 'award_date', 'days_from_gift_to_award', 'over_300_and_within_a_year'], rows)
check('gift totals tested', totals, {'SEARLE': 2250.0, 'GRECO': 2000.0, 'IACULLO': 1000.0, 'MARTINO': 1000.0, "O'TOOLE": 1000.0, 'SCRIVO': 1000.0, 'REDDIN': 250.0})
check('awards inside the limit year', sorted({(r[2], r[6], r[8]) for r in rows if r[9] == 'yes'}), sorted([
    ('C WALTER SEARLE', 'RES 263-19', 253), ('C WALTER SEARLE', 'RES 267-19', 253), ('ROBERT SEARLE', 'RES 263-19', 253), ('ROBERT SEARLE', 'RES 267-19', 253),
    ('C WALTER SEARLE', 'RES 279-20', 265), ('C WALTER SEARLE', 'RES 281-20', 265)]))
check('Reddin gap', [r[8] for r in rows if 'REDDIN' in r[2]], [106])

rows = []
for d, m, desc in q("select distinct meeting_date,measure_id,description from agenda_items where description like '%Searle%' order by 1,2"):
    v = dict(q('select commissioner,vote from votes where measure_id=? and meeting_date=?', m, d))
    rows.append((d, m, flat(desc), v.get('TUCCI', ''), v.get('PETRACCO', ''), v.get('EVANS', ''), v.get('SCARPELLI', ''), v.get('KELLY', '')))
save('insurance_agency_votes.csv', ['date', 'measure', 'agenda_words', 'tucci', 'petracco', 'evans', 'scarpelli', 'kelly'], rows)
check('agency awards', len({r[:2] for r in rows}), 30)
def tally(rs):
    c = {}
    for r in rs: c[r[4]] = c.get(r[4], 0) + 1
    return c
check('Petracco to 2017', tally(r for r in rows if r[0] < '2018'), {'': 1, 'ABSTAIN': 7, 'ABSENT': 1, 'AYE': 4})
check('Petracco from 2018', tally(r for r in rows if r[0] > '2018'), {'AYE': 12, 'ABSENT': 2, '': 3})
check('Searle gifts to Petracco', q("select contribution_date,amount,row_number from campaign_contributions where member_key='PETRACCO' and upper(contributor) like '%SEARLE%' order by 1"), [('2018-01-05', 500.0, 488), ('2023-10-19', 500.0, 458), ('2024-03-28', 200.0, 457)])
check('Petracco gifts on 2023-10-19', q("select count(*) from campaign_contributions where member_key='PETRACCO' and contribution_date='2023-10-19'")[0][0], 38)

ROOFER = "upper(vendor) like 'GABRIELE%ROOF%'"
check('roof order', q("select meeting_date,amount from payments where po_number='26-01296'"), [('2026-05-05', 393000.0)])
check('regular roof order, 2026', paid(f"{ROOFER} and po_number='26-00025'"), 97722.08)
check('roof votes on file', q("select count(*) from votes where measure_id in ('RES 58-26','ORD 3609','RES 322-26')")[0][0], 0)
check('roofer gift', q("select contribution_date,member_key,amount from campaign_contributions where upper(contributor) like 'GABRIELE ROOF%'"), [('2016-02-12', 'TUCCI', 500.0)])
check('Murray paid', q("select count(*) from payments where upper(vendor) like '%MURRAY CONTR%' or upper(vendor) like '%MURRAY PAV%'")[0][0], 0)

rows = []
for f, p, t in q("select source_file,page_number,text from pages where text like '%Play%' and source_file like '20%' order by 1,2"):
    m = re.search(r"Township.{0,6}s? Local (?:Unit )?Pay.{0,3}to.{0,3}Play Ordinance( adopted by (?:a )?referendum)?", flat(t), re.I)
    if m and not f.startswith('2018-12-04'):
        d = f[:10]
        rows.append((d, 'before adoption' if d < '2018-12-04' else 'in force' if d < '2024-01-16' else 'after repeal', 'yes' if m[1] else 'no', f, p))
save('gift_ordinance_citations.csv', ['date', 'period', 'says_adopted_by_referendum', 'source', 'page'], rows)
when = lambda k: sorted({r[0] for r in rows if r[1] == k})
check('cited before adoption', (len(when('before adoption')), when('before adoption')[0], when('before adoption')[-1]), (6, '2015-05-19', '2018-01-16'))
check('cited after repeal', (len(when('after repeal')), when('after repeal')[0], when('after repeal')[-1]), (18, '2024-05-21', '2026-11-05'))

rows = q("""select contribution_date,member_key,contributor,amount,row_number from campaign_contributions where upper(contributor) like '%PBA%' or upper(contributor) like '%FMBA%'
 or upper(contributor) like '%IBEW%' or upper(contributor) like '%STEAMFITTERS%' or upper(contributor)='196 PAC' or upper(contributor) like 'ATU %' order by 1""")
save('union_gifts.csv', ['date', 'recipient', 'contributor_as_printed', 'amount', 'elec_row'], rows)
check('union gifts', (sum(r[3] for r in rows), sum(r[3] for r in rows if r[1] == 'PETRACCO')), (41950.0, 38400.0))
for m, d, n in (('RES 163-15', '2015-05-19', 4), ('RES 201-23', '2023-09-05', 5), ('RES 229-23', '2023-10-03', 4), ('RES 116-22', '2022-04-19', None)):
    got = q("select count(*) from votes where measure_id=? and meeting_date=? and vote='AYE'", m, d)[0][0]
    if n: check(f'yes votes on {m}', got, n)
with open(os.path.join(HERE, 'data', 'fema_ida_projects.csv'), newline='') as f:
    r = list(csv.DictReader(f))
    check('FEMA Ida table', (len(r), round(sum(float(x['project_amount']) for x in r), 2), round(sum(float(x['federal_share']) for x in r), 2)), (11, 2657224.27, 2404043.39))

# ---------- DONORS_AND_CERTIFICATIONS.md ----------
LABOR22, LABOR23 = '2022-12-06_resolution_BOC_Resolutions_-_12-6-22_567e8e.pdf', '2023-12-05_resolution_BOC_Resolutions_-_12-5-23_556523.pdf'
LABOR24, FLOOR24 = '2024-10-15_resolution_BOC_Resolutions_-_10-15-24_35b8d1.pdf', '2024-10-15_minutes_BOC_Minutes_-_10-15-24_2fedb3.pdf'
OTS23, OTS24 = '2023-11-21_resolution_BOC_Resolutions_-_11-21-23_12e8ba.pdf', '2024-12-03_resolution_BOC_Resolutions_-_12-3-24_190284.pdf'
JAN25, DASSA, BF23 = '2025-01-07_resolution_BOC_Resolutions_-_1-7-25_33e1f6.pdf', '2024-11-07_resolution_BOC_Resolutions_-_11-7-24_307a8a.pdf', '2023-10-17_resolution_BOC_Resolutions_-_10-17-23_59ad4e.pdf'
NONE = 'has not made any reportable contributions'
for f, p, w in [
    (LABOR22, 19, '350-22'), (LABOR22, 19, NONE), (LABOR23, 5, '304-23'), (LABOR23, 6, '305-23'), (LABOR23, 6, NONE),
    (LABOR24, 25, '294-24'), (LABOR24, 25, NONE), (LABOR24, 25, 'proposal dated December 1, 2024'),
    (FLOOR24, 40, 'has not made any reportable contributions to a political candidate'),
    (OTS23, 12, '296-23'), (OTS23, 12, 'Seconded by: Commissioner Mauro G. Tucci'), (OTS24, 17, '361-24'),
    (OTS24, 17, 'Seconded by: Commissioner Mauro G. Tucci'), (OTS24, 17, 'reportable disqualifying contributions'),
    (JAN25, 2, 'not made any reportable disqualifying contributions'), (JAN25, 2, '$42,000.00'), (JAN25, 3, '$50,000.00'),
    (DASSA, 11, '$38,000.00'), (DASSA, 11, 'has not made any reportable contributions'), (DASSA, 11, 'will prohibit Viridian Environmental Consultants from making'),
    (BF23, 28, 'not exceed $15,000.00'), (BF23, 28, 'reportable disqualifying contributions'),
    ('2022-11-14_resolution_BOC_Resolutions_-_11-14-22_e65b89.pdf', 12, 'undermining of Passaic Avenue, collapse of the public sidewalk'),
    ('2022-11-14_minutes_BOC_Minutes_-_11-14-22_1d4760.pdf', 20, '$100,000'),
    ('2018-11-20_resolution_Resolutions_3c29d3.pdf', 21, 'has notified the Purchasing Agent in writing of the emergency'),
    ('2018-11-20_resolution_Resolutions_3c29d3.pdf', 10, 'on an emergent basis'),
    ('2021-08-17_resolution_BOC_Resolutions_-_8-17-21_750bf6.pdf', 18, 'significant damage as the result of a storm'),
    ('2021-08-17_minutes_BOC_Minutes_-_8-17-21_6c8278.pdf', 62, 'be reimbursed to the township'),
    ('2022-05-03_minutes_BOC_Minutes_-_5-3-22_8af240.pdf', 15, 'Ciccolini Building demolition due to a partial roof collapse'),
    ('2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf', 38, 'EMERGENCY DECLARATION'),
    ('2024-04-02_resolution_BOC_Resolutions_-_4-2-24_63399e.pdf', 12, 'abruptly departed his position'),
    ('2024-04-02_resolution_BOC_Resolutions_-_4-2-24_63399e.pdf', 12, 'constitute an emergency pursuant to N.J.S.A. 40A:11-6'),
    ('2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf', 40, 'hourly rate of $150.00'),
    (FLOOR24, 16, "while she wasn't here, the timeline is January 1"),
    (JAN25, 10, '0716-32-008-009'), (JAN25, 10, 'reviewed the source of all funds')]:
    quote(f, p, w)
aud = q("select text from pages where source_file like '%2021_Audit_5d461b.pdf' and page_number=93")
check('insurance money, 2021 audit', 'Insurance Reimbursements 204,528.62' in flat(aud[0][0]) if aud else None, True)
for t in ('preceding one-year period', 'during the term of that contract', 'in excess of $17,500'):
    check(f'19:44A-20.5: {t}', any(t in flat(x[0]) for x in q("select text from law_sections where citation like '%19:44A-20.5'")), True)
check('19:44A-11.3 limit', any('$16,400 per election' in flat(x[0]) for x in q("select text from law_sections where citation like '%19:44A-11.3'")), True)

GIFTS = {r[0]: r[1:] for r in q("select row_number,contribution_date,member_key,contributor,employer,amount from campaign_contributions")}
CERT = [  # firm, ELEC rows, measure, contract date, term end, contract cap, source, page
    ('Antonelli, Kantor and Rivera', (301,), 'RES 350-22', '2022-12-06', '2023-12-31', 75000, LABOR22, 19),
    ('Antonelli, Kantor and Rivera', (301, 316), 'RES 305-23', '2023-12-05', '2024-12-31', 75000, LABOR23, 6),
    ('Antonelli, Kantor and Rivera', (301, 316), 'RES 294-24', '2024-10-15', '2025-12-31', 75000, LABOR24, 25),
    ('Iacullo, Martino & Reinitz', (966, 970), 'RES 323-23', '2023-12-19', '2024-12-31', 42000, '2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf', 9),
    ("O'Toole Scrivo", (971, 972), 'RES 296-23', '2023-11-21', '2024-11-19', 25000, OTS23, 12),
    ("O'Toole Scrivo", (971, 972), 'RES 361-24', '2024-12-03', '2025-11-19', 25000, OTS24, 17),
    ("O'Toole Scrivo", (971, 972), 'RES 8-25', '2025-01-07', '2025-12-31', 42000, JAN25, 2),
    ("O'Toole Scrivo", (971, 972), 'RES 9-25', '2025-01-07', '2025-12-31', 50000, JAN25, 3),
    ('Dassa-Haines Architectural Group', (973, 1008), 'RES 323-24', '2024-11-07', '2025-11-06', 38000, DASSA, 11),
    ('Bruno & Ferraro', (296,), 'RES 259-23', '2023-10-17', '2024-10-14', 15000, BF23, 28),
    ('Bruno & Ferraro', (296,), 'RES 300-24', '2024-10-15', '2025-10-14', 15000, '2024-10-15_resolution_BOC_Resolutions_-_10-15-24_35b8d1.pdf', '')]
rows = []
for firm, ids, m, d, end, cap, f, p in CERT:
    v = dict(q('select commissioner,vote from votes where measure_id=? and meeting_date=?', m, d))
    for i in ids:
        gd, mk, who, emp, amt = GIFTS[i]
        gap = (dt.date.fromisoformat(d) - dt.date.fromisoformat(gd)).days
        rel = 'during this contract' if d <= gd <= end else f'{gap} days before this contract'
        rows.append((firm, gd, mk, who, amt, i, m, d, cap, rel, v.get(mk, 'no vote on file'), f, p))
save('certifications_vs_gifts.csv', ['firm', 'gift_date', 'recipient', 'contributor_as_printed', 'gift', 'elec_row', 'contract', 'contract_date', 'contract_cap', 'gift_timing', 'recipient_vote', 'source', 'page'], rows)
T = {(r[5], r[6]): (r[9], r[10]) for r in rows}
check('labor firm gift timing', [T[k] for k in ((301, 'RES 350-22'), (316, 'RES 305-23'), (316, 'RES 294-24'))],
      [('during this contract', 'AYE'), ('during this contract', 'AYE'), ('194 days before this contract', 'AYE')])
check("O'Toole timing", [T[(971, m)] for m in ('RES 296-23', 'RES 361-24', 'RES 9-25')],
      [('during this contract', 'AYE'), ('182 days before this contract', 'AYE'), ('217 days before this contract', 'AYE')])
check('architect and litigation firm timing', (T[(973, 'RES 323-24')], T[(296, 'RES 259-23')][0], T[(296, 'RES 300-24')][0]),
      (('231 days before this contract', 'no vote on file'), 'during this contract', '362 days before this contract'))
check('firm gifts', {k: sum(GIFTS[i][4] for i in v) for k, v in {'labor': (301, 316), 'architect': (973, 1008), 'otoole': (971, 972), 'bruno': (296,)}.items()},
      {'labor': 1300.0, 'architect': 500.0, 'otoole': 2000.0, 'bruno': 300.0})
check('labor firm is the giver', q("select distinct contributor_type from campaign_contributions where row_number in (301,316)"), [('BUSINESS/CORP',)])
check('change order vote', q("select vote from votes where measure_id='RES 304-23' and commissioner='PETRACCO'"), [('AYE',)])
check('labor sponsor', {r[0] for r in q("select sponsor from agenda_items where measure_id in ('RES 350-22','RES 304-23','RES 305-23','RES 294-24')")}, {'PETRACCO'})
check('labor firm paid', paid("upper(vendor) like '%ANTONELLI%'"), 280655.0)
CERT_RX = re.compile(r'reportable.{0,40}contribution|disclosure (entity )?certification', re.I)  # on unwrapped text
n = sum(1 for (t,) in q("select text from pages where source_file like '20__-__-__%resol%'") if CERT_RX.search(flat(t)))
check('certification pages', n, 421)

atu = q("select contribution_date,amount,row_number,member_key from campaign_contributions where contributor like 'ATU %' order by 1")
check('transit union gifts', atu, [('2023-10-19', 1000.0, 319, 'PETRACCO'), ('2024-04-04', 15400.0, 320, 'PETRACCO'), ('2026-06-02', 16400.0, 321, 'PETRACCO')])
check('Petracco listed total', q("select sum(amount) from campaign_contributions where member_key='PETRACCO'")[0][0], 166225.0)
with open(os.path.join(HERE, 'data', 'transit_union_gifts.csv'), newline='') as f:
    r = [x for x in csv.DictReader(f) if 'PETRACCO' in x['recipient_committee']]
    check('IRS and ELEC agree', sum(float(x['amount']) for x in r), sum(x[1] for x in atu))

rows = q("""select contribution_date,member_key,case when upper(contributor) like '%SHOP%RITE%' then contributor else contributor||' ('||employer||')' end,amount,row_number
 from campaign_contributions where upper(contributor||' '||coalesce(employer,'')) like '%SHOP%RITE%' order by 1,5""")
save('shoprite_gifts.csv', ['date', 'recipient', 'contributor_as_printed', 'amount', 'elec_row'], rows)
by_m = {}
for r in rows: by_m[r[1]] = by_m.get(r[1], 0) + r[3]
check('ShopRite gifts', by_m, {'EVANS': 2000.0, 'PETRACCO': 6000.0, 'TUCCI': 5600.0, 'KELLY': 1000.0, 'SCARPELLI': 1000.0})
check('ShopRite 2023-24', sum(r[3] for r in rows if '2023-02' < r[0] < '2024-05'), 10200.0)
check('license votes', dict(q("select commissioner,vote from votes where measure_id='RES 6-25'")), dict.fromkeys(('KELLY', 'EVANS', 'TUCCI', 'PETRACCO', 'SCARPELLI'), 'AYE'))

EMERG = [  # date, measure, contractor, reason, cap, payment filter or None if not traced
    ('2016-06-08', 'RES 163-16', 'F. Basso', 'takes over the garbage contract', 'none stated', None),
    ('2018-11-20', 'RES 268-18', 'Suburban/City Inspection', 'elevator checks after the last firm closed', 16100, "po_number='18-03865'"),
    ('2018-11-20', 'RES 274-18', 'Gabriele Roofing & Siding', 'Public Safety roof', 45000, "po_number='18-03698'"),
    ('2019-01-15', 'RES 28-19', 'Cummins', 'fire engine', 38959.37, "po_number='19-00197'"),
    ('2020-04-07', 'RES 78-20', 'Millennium Strategies', 'COVID grant work at $180 an hour', 'none stated', "po_number='20-01382'"),
    ('2021-08-17', 'RES 200-21', 'Caravella Demolition', '537 Franklin Avenue', 175000, "po_number='21-02323'"),
    ('2022-11-14', 'RES 326-22', 'Joseph M. Sanzari', 'Third River bank', 100000, "upper(vendor) like '%SANZARI%' and meeting_date>='2022-11-14' and po_number!='25-00214'"),
    ('2023-12-19', 'RES 346-23', 'Koch 33 Ford', 'vehicles', 156579, "po_number in ('23-04105','23-04107','23-04108','23-04109')"),
    ('2024-04-02', 'RES 85-24', 'none named', 'temporary accounting help', 25000, None),
    ('2024-04-16', 'RES 92-24', 'FF1 Apparatus', 'fire engine', 10581.25, "po_number='24-01221'"),
    ('2025-04-15', 'RES 105-25', 'Montana Construction', 'sewer main', 60821.17, "po_number='25-01425'"),
    ('2026-03-03', 'RES 58-26', 'Gabriele Roofing & Siding', 'garage and Town Hall roofs', 395000, "po_number='26-01296'")]
rows = []
for d, m, who, why, cap, w in EMERG:
    s = q('select distinct sponsor from agenda_items where measure_id=? and meeting_date=?', m, d)
    check(f'{m} on the agenda of {d}', len(s), 1)
    rows.append((d, m, s[0][0] if s else '', who, why, cap, 'not traced' if w is None else paid(w)))
save('emergency_contracts.csv', ['date', 'measure', 'introduced_by', 'contractor', 'reason', 'cap', 'paid'], rows)
check('emergency payments', [r[6] for r in rows], ['not traced', 16000.0, 45000.0, 33116.79, 25920.0, 175000.0, 0, 156579.0, 'not traced', 10581.25, 60821.17, 393000.0])
check('accounting emergency vote', dict(q("select commissioner,vote from votes where measure_id='RES 85-24'")), {'KELLY': 'ABSENT', 'EVANS': 'AYE', 'PETRACCO': 'AYE', 'TUCCI': 'AYE', 'SCARPELLI': 'AYE'})
check('Phoenix paid', paid("po_number='24-00522'"), 46000.5)
check('five finance orders', q("select count(*),sum(amount),count(distinct vendor) from payments where po_number in ('24-00528','24-00711','24-00985','24-01030','24-01270')")[0], (5, 15560.0, 1))
check('finance chiefs', sorted({(n, t) for n, t in q("select name,title from audit_officials where audit_year in (2022,2024) and title like 'Chief Financial%'")}),
      [('Heather McNamara', 'Chief Financial Officer (from 1/23/24 to 4/5/2024)'), ('John Ditinyak', 'Chief Financial Officer (from 3/1/22)'), ('John Ditinyak', 'Chief Financial Officer (to 1/2/24)'),
       ('Rosemary Costa', 'Chief Financial Officer; Tax Collector (to 2/28/22)'), ('Stephanie Santana', 'Chief Financial Officer (from 4/5/2024)')])
check('audit recommendations', [q("select count(*) from audit_recommendations where audit_year=? and text!='NONE'", y)[0][0] for y in range(2021, 2026)], [0, 0, 2, 2, 2])
check('earlier gifts by the two lawyers', q("select member_key,contribution_date,amount from campaign_contributions where row_number in (1076,1084,1155,1228) order by 2,3"),
      [('TUCCI', '2012-04-10', 250.0), ('TUCCI', '2016-05-12', 1000.0), ('TUCCI', '2020-03-16', 500.0), ('TUCCI', '2020-03-16', 1000.0)])
check('no gifts from the earlier labor firm', q("select count(*) from campaign_contributions where upper(contributor||' '||coalesce(employer,'')) like '%SCARINCI%' or upper(contributor||' '||coalesce(employer,'')) like '%HOLLENBECK%'")[0][0], 0)
check('emergency roofs', [r[2] for r in rows if 'Gabriele' in r[3]], ['TUCCI', 'TUCCI'])
check('riverbank votes', dict(q("select commissioner,vote from votes where measure_id='RES 326-22'")), {'KELLY': 'AYE', 'TUCCI': 'AYE', 'SCARPELLI': 'AYE', 'EVANS': 'ABSENT', 'PETRACCO': 'ABSENT'})
check('Sanzari payments', q("select meeting_date,po_number,amount from payments where upper(vendor) like '%SANZARI%' order by 1"), [('2021-11-30', '21-02820', 206131.0), ('2025-03-04', '25-00214', 560000.0)])

# ---------- PURCHASING_AND_GRANTS.md ----------
check('large orders, vendor not named', BIG, (56, 4861625.08))
check('Ocean orders in that list', (len(OCEAN), round(sum(r[2] for r in OCEAN), 2)), (11, 1009838.85))
check('Ocean total', q("select count(*),round(sum(amount),2),min(meeting_date),max(meeting_date) from payments where upper(vendor) like '%OCEAN COMP%'")[0], (182, 1928060.18, '2016-01-19', '2026-12-01'))
check('Ocean first formal mention', min(d for d in said('ocean comp', 'formal', formal) if d >= '2016'), '2026-07-21')
check('no Ocean gifts', q("select count(*) from campaign_contributions where upper(contributor||' '||coalesce(employer,'')) like '%OCEAN COMP%'")[0][0], 0)
check('SHI payment', q("select meeting_date,amount from payments where po_number='26-02423'"), [('2026-10-06', 36883.08)])
check('sound system not yet paid', q("select count(*) from payments where amount between 147000 and 149000 and meeting_date>='2026-08-18'")[0][0], 0)
check('Bartlett consulting', paid("po_number='25-01440'"), 14935.0)
check('no gifts from Basso', q("select count(*) from campaign_contributions where upper(contributor||' '||coalesce(employer,'')) like '%BASSO%'")[0][0], 0)
five = {'EVANS', 'TUCCI', 'SCARPELLI', 'PETRACCO', 'KELLY'}
def aye(m): return {c for c, x in q('select commissioner,vote from votes where measure_id=?', m) if x == 'AYE'}
for m, n in (('RES 237-17', 3), ('RES 262-25', 5), ('RES 213-26', 3), ('RES 181-26', 5), ('RES 163-16', 5), ('RES 247-19', 4), ('RES 261-24', 5),
             ('ORD 3567', 5), ('ORD 3487', 5), ('RES 339-24', 5), ('RES 21-26', 5), ('RES 247-25', 5), ('RES 275-26', 5)):
    check(m + ' ayes', len(aye(m)), n)
check('RES 213-26 ayes', aye('RES 213-26'), {'EVANS', 'SCARPELLI', 'KELLY'})

AUDIT25 = 'undated_financial_2025_Audit_14b4b2.pdf'
R25 = '2025-10-07_resolution_BOC_Resolutions_-_10-7-25_93619a.pdf'
rows = [('2009-12-01', 17500, 'RES 307-09', 'Nutley vote (names a purchasing agent; no higher limit voted)', '2009-12-01_minutes_Minutes_d72225.pdf', 5, 'No. 307-09'),
        ('2017-11-08', 30000, 'RES 237-17', 'Nutley vote', '2017-11-08_resolution_Resolutions_02e42c.pdf', 3, '$30,000'),
        ('2025-10-07', 53000, 'RES 262-25', 'Nutley vote (made effective September 16, 2025)', R25, 5, '$53,000')]
for *_, src, n, words in rows: quote(src, n, words)
save('bid_limits.csv', ['date', 'limit', 'measure', 'kind', 'source', 'page'],
     [r[:6] for r in rows] + [('2010-07-01', 36000, '', 'State maximum', 'nj.gov contracting_thresholds.pdf', ''), ('2015-07-01', 40000, '', 'State maximum', 'nj.gov contracting_thresholds.pdf', ''), ('2020-07-01', 44000, '', 'State maximum', 'nj.gov Local Finance Notice 2020-14', ''),
                              ('2025-07-01', 53000, '', 'State maximum', 'nj.gov Local Finance Notice 2025-08', '')])

rows = []
for src, n, t in q("""select source_file,page_number,text from pages where source_file>='2015-12' and source_file<'2026' and source_file like '%_resolution%' order by 1,2"""):
    t = flat(t)
    if re.search(r'from any approved New Jersey State Contract Vendor', t):
        m = re.search(r'No\.? ?(\d{1,3}-\d\d)', t)
        rows.append((src[:10], 'RES ' + m.group(1) if m else 'number unreadable', 'no vendor named', src, n))
quote('2015-12-01_minutes_Minutes_413703.pdf', 64, 'REFERENCED STATE CONTRACT VENDORS')
check('blanket State contract votes', [r[1] for r in rows], ['RES 295-17', 'number unreadable', 'RES 296-19', 'RES 274-20', 'RES 326-21', 'RES 297-22', 'RES 249-23', 'RES 286-24'])
save('state_contract_resolutions.csv', ['date', 'measure', 'vendors', 'source', 'page'],
     [('2015-12-01', 'RES 343-15', 'vendors and State contract numbers listed', '2015-12-01_minutes_Minutes_413703.pdf', 64)] + rows
     + [('2025-10-07', 'RES 261-25', 'purchasing programs listed; no vendor named', R25, 4)])

rows = [('2016-06-08', 'RES 163-16', 'garbage', 'contract taken over from Future Sanitation without bidding', '', 'to 2019-10-31', '2016-06-08_resolution_Resolutions_cc499a.pdf', 11, 'breached the contract by not providing the required performance bond'),
        ('2018-01-16', 'RES 18-18', 'recycling', 'bid; the only other bid named was rejected (RES 17-18)', 169450, '1 year, 2 options', '2018-01-16_resolution_Resolutions_97b528.pdf', 22, 'F. Basso Jr. Rubbish Removal'),
        ('2019-10-15', 'RES 247-19', 'garbage', 'bid', 4692000, '5 years', '2019-10-15_resolution_Resolutions_efda56.pdf', 7, '$4,692,000.00'),
        ('2021-01-19', 'RES 17-21', 'recycling', 'bid', 250100, '1 year, 2 options', '2021-01-19_resolution_BOC_Resolutions_-_1-19-21_2d545d.pdf', 7, '$250,100.00'),
        ('2024-01-16', 'RES 11-24', 'recycling', 'bid', 345000, '2 years, 2 options', '', 6, '$345,000.00'),
        ('2024-09-17', 'RES 261-24', 'garbage', 'bid', 8219500, '5 years', '2024-09-17_resolution_BOC_Resolutions_-_9-17-24_e8b047.pdf', 23, '8,219,500.00'),
        ('2026-12-01', 'RES 360-26', 'recycling', 'not stated on the agenda', 345000, 'not stated', '2026-12-01_agenda_BOC_Agenda_-_12-1-26_d69b2f.pdf', 5, '$345,000.00')]
rows = [r if r[6] else (*r[:6], q("select distinct source_file from pages where source_file like '2024-01-16_resolution%'")[0][0], *r[7:]) for r in rows]
for *_, src, n, words in rows: quote(src, n, words)
save('garbage_contracts.csv', ['date', 'measure', 'service', 'how', 'amount', 'term', 'source', 'page'], [r[:8] for r in rows])
BASSO = q("select substr(meeting_date,1,4),round(sum(amount),2) from payments where upper(vendor) like '%BASSO%' group by 1")
check('Basso by year', dict(BASSO), {'2016': 543579.51, '2017': 1071750.0, '2018': 1252708.3, '2019': 1236529.13, '2020': 1124649.96, '2021': 1227379.09,
      '2022': 1206699.92, '2023': 1165516.6, '2024': 1283533.98, '2025': 2038288.92, '2026': 1816649.26})
check('Basso total', round(sum(a for _, a in BASSO), 2), 13967284.67)

rows = []
for y in range(2013, 2026):
    src = q('select distinct source_file from pages where source_file like ?', f'undated_financial_{y}_Audit%')[0][0]
    n = 36 if y in (2017, 2018, 2024) else 37 if y == 2019 else 38 if y in (2020, 2021, 2022) else 35
    want = '1,222,847' if y == 2013 else '547,012.20' if y == 2025 else '1,069,012'
    quote(src, n, want); rows.append((y, {'1,222,847': 1222847.55, '547,012.20': 547012.20}.get(want, 1069012.20), src, n))
save('flood_grant_trail.csv', ['year_end', 'repetitive_flood_grant_shown_as_owed', 'source', 'page'], rows)
check('90 percent of the pond cost', round(580000 * .9, 2), 522000.0)
for src, n, words in [
    (AUDIT25, 110, 'Federal Repetitive Flood Claims Grants 522,000.00'), (AUDIT25, 163, 'transition in personnel in December of 2025'),
    ('2024-11-07_ordinance_BOC_Ord_3567_Adopt_08a044.pdf', 1, '$580,000 received or expected to be received by the Township from the Federal Emergency Management Agency'),
    ('2024-11-21_resolution_BOC_Resolutions_-_11-21-24_5e7d21.pdf', 20, 'which will be reimbursed by FEMA at 90%'),
    ('2024-11-21_resolution_BOC_Resolutions_-_11-21-24_5e7d21.pdf', 20, 'has provided a quote in the amount of $580,000.00'),
    ('2017-11-08_resolution_Resolutions_02e42c.pdf', 3, 'desires to take advantage of their ability to increase the bid threshold'),
    ('2026-08-18_resolution_BOC_Resolutions_-_8-18-26_4be41e.pdf', 3, 'has submitted a proposal for the related equipment, and installation services in the total amount of $147,974.38'),
    ('2026-07-21_resolution_BOC_Resolutions_-_7-21-26_8bf58b.pdf', 15, 'in the total amount of $36,883.08'),
    ('2026-07-21_resolution_BOC_Resolutions_-_7-21-26_8bf58b.pdf', 4, 'Ocean Computer Group'),
    ('2022-03-01_minutes_BOC_Minutes_-_3-1-22_c65085.pdf', 12, 'four new servers for our core network'),
    ('2022-03-01_minutes_BOC_Minutes_-_3-1-22_c65085.pdf', 12, 'an $80,000 discount by purchasing it now'),
    ('2018-01-16_resolution_Resolutions_97b528.pdf', 21, 'does not conform to the requirements of the bid specifications and is therefore non-compliant'),
    ('2019-10-15_resolution_Resolutions_efda56.pdf', 14, 'reimbursed a yearly amount of $12,500.00'),
    ('2025-05-06_resolution_BOC_Resolutions_-_5-6-25_d61XX.pdf', 6, 'Year 1 - $39,900'),
    ('2025-09-16_resolution_BOC_Resolutions_-_9-16-25_54d426.pdf', 4, 'due to a recent retirement of the Township of Nutley Qualified Purchasing Agent, a vacancy exists'),
    ('2026-02-03_resolution_BOC_Resolutions_-_2-3-26_b0d079.pdf', 1, 'commencing on February 2, 2026'),
    ('2019-03-05_resolution_Resolutions_5548c9.pdf', 2, 'below the Township bid threshold')]:
    if 'XX' in src: src = q('select distinct source_file from pages where source_file like ?', '2025-05-06_resolution%')[0][0]
    quote(src, n, words)
# no "confirming order" or "retroactive approval" before the new purchasing agent started
early = sorted({d for d, t in formal if re.search(r'confirming order|retroactive approval', t)})
check('first confirming order', early[0], '2025-10-07')

# rescue-plan money and the chambers
R31 = '2025-12-31_resolution_BOC_Resolutions_-_12-31-25_48eb3d.pdf'
R303 = '2026-03-03_resolution_BOC_Resolutions_-_3-3-26_82acd2.pdf'
AUDIT24 = q("select distinct source_file from pages where source_file like 'undated_financial_2024_Audit%'")[0][0]
for src, n, words in [
    ('2024-07-02_ordinance_BOC_Ord_3554_Adopt_309e12.pdf', 1, 'the improvement of the chairs and windows in chambers ($502,479.68)'),
    ('2024-04-02_resolution_BOC_Resolutions_-_4-2-24_63399e.pdf', 5, 'Zuccaro, Inc.'),
    ('2024-11-07_resolution_BOC_Resolutions_-_11-7-24_307a8a.pdf', 11, 'account # G-04-185-402 in the amount of $38,000.00'),
    (AUDIT24, 165, 'The American Rescue Plan funding must be obligated by December 31, 2024'),
    (R31, 4, 'received and opened on Wednesday, December 17, 2025'), (R31, 4, 'from Capital Improvements Ordinance No. 3605, in the amount of $299,520.32'),
    (R31, 4, 'from the American Rescue Plan Grant in the amount of $502,479.68'), (R31, 4, 'has certified that sufficient funds are available'),
    (R303, 9, 'several payments were recorded incorrectly'), (R303, 9, '$176,320.28'), (R303, 22, 'subject to the adoption of Capital Ordinance No. 3609'),
    ('2026-11-10_news_23494.html', 1, 'funded through federal American Rescue Plan allocations'),
    ('2026-11-20_news_23542.html', 1, 'Ordinance No. 3534 (ARPA Grant Ordinance)'), ('2026-11-23_news_23555.html', 1, 'Ordinance No. 3534 (ARPA Grant Ordinance)'),
    ('2026-12-03_ordinance_BOC_Ord_3631_-_Adopt_ea3120.pdf', 1, 'to the extent of $108,700, from the proceeds of a grant'),
    ('2026-12-03_ordinance_BOC_Ord_3630_-_Adopt_1a6520.pdf', 1, 'to the extent of $2,484,945.68'),
    ('2026-06-16_ordinance_BOC_Ord_3618_-_Intro_bf93c7.pdf', 1, 'servers, network equipment, cybersecurity enhancements, computers, laptops, software, related equipment'),
    ('2026-08-18_resolution_BOC_Resolutions_-_8-18-26_4be41e.pdf', 3, 'C-04-55-365-401'), ('2026-10-06_resolution', 8, 'C-04-55-366-401'),
    (AUDIT25, 157, '$1,779,596.42'), (AUDIT25, 157, 'did not disclose any audit findings')]:
    if not src.endswith(('.pdf', '.html')): src = q('select distinct source_file from pages where source_file like ?', src + '%')[0][0]
    quote(src, n, words)
check('ORD 3534 is a parking ordinance', all('HANDICAPPED PARKING' in flat(t).upper() for t, in q("select description from agenda_items where measure_id='ORD 3534'")), True)
check('RES 389-25 votes', dict(q("select commissioner,vote from votes where measure_id='RES 389-25'")), {'EVANS': 'AYE', 'TUCCI': 'AYE', 'SCARPELLI': 'AYE', 'PETRACCO': 'AYE', 'KELLY': 'ABSENT'})
check('Kelly on ORD 3605', q("select meeting_date,vote from votes where measure_id='ORD 3605' and commissioner='KELLY' order by 1"), [('2026-01-20', 'ABSTAIN'), ('2026-02-03', 'ABSTAIN')])
check('no recorded vote on RES 47-26', q("select count(*) from votes where measure_id='RES 47-26'")[0][0], 0)
GAR, ARCH, PLAZA = paid("po_number='26-00590'"), paid("po_number='24-04314'"), paid("po_number='24-02000'")
check('builder, architect and plaza paid', (GAR, ARCH, PLAZA), (765003.78, 36005.0, 544958.4))
check('chambers total', round(GAR + ARCH + 147974.38 + 36883.08, 2), 985866.24)
check('generator paid', paid("po_number='24-04261'"), 1015300.0)
check('sewer mapping paid', paid("po_number='24-03029'"), 17915.07)
check('sewer project paid', paid("po_number='24-04263'"), 831110.0)
with open(os.path.join(HERE, 'data', 'rescue_plan_reclassified.csv'), newline='') as f: rows = list(csv.DictReader(f))
check('reclassified total', round(sum(float(r['amount']) for r in rows), 2), 176320.28)
check('reclassified before April 2025', round(sum(float(r['amount']) for r in rows if r['payment_date'] < '2025-04'), 2), 146629.35)
check('reclassified, paid in 2024', round(sum(float(r['amount']) for r in rows if r['payment_date'] < '2025'), 2), 31460.95)
for r in rows:
    quote(R303, 9, f"{float(r['amount']):,.2f}")
    if r['match'] == 'exact': check('match ' + r['order'], q('select count(*) from payments where po_number=? and meeting_date=? and amount=?', r['order'], r['payment_date'], float(r['amount']))[0][0], 1)
check('two furniture orders on one check', (paid("po_number='24-02130' and meeting_date='2024-08-06'"), paid("po_number='24-02235' and meeting_date='2024-08-06'"), round(12210.24 + 1185.51, 2)), (12210.24, 1185.51, 13395.75))
check('two furniture orders on one check', (paid("po_number='24-02130' and meeting_date='2024-08-06'"), paid("po_number='24-02235' and meeting_date='2024-08-06'"), round(12210.24 + 1185.51, 2)), (12210.24, 1185.51, 13395.75))
check('Zuccaro payment', q("select amount from payments where po_number='24-02000' and meeting_date='2025-03-18'"), [(265168.4,)])
with open(os.path.join(HERE, 'data', 'rescue_plan_projects.csv'), newline='') as f: rows = list(csv.DictReader(f))
for y in ('2025', '2026'): check('Treasury obligations ' + y, round(sum(float(r[f'obligated_reported_march_{y}']) for r in rows), 2), 2976145.68)
check('orders by department', dict(sorted({r[3]: sum(1 for x in ROWS56 if x[3] == r[3]) for r in ROWS56}.items())), {'Parks and Public Property': 21, 'Public Safety': 22, 'Public Works': 10, 'Revenue and Finance': 1, 'Water': 2})
check('orders under the State maximum', UNDER, (65, 2319712.97))

# ---------- ABSENCES_AND_ABSTENTIONS.md ----------
from math import comb
FILES = [f for f, in q('select distinct source_file from pages')]
def packet(prefix, p, words):
    """Some packet or minutes file for that date has these words on that page."""
    if not any(words.lower() in page(f, p).lower() for f in FILES if f.startswith(prefix)):
        bad.append(f'quote not in {prefix} p.{p}: {words!r}')

NIGHT = {}
for d, m, c, x in q("select distinct meeting_date,measure_id,commissioner,vote from votes where meeting_date>='2012'"):
    NIGHT.setdefault((d, c), {}).setdefault(x, set()).add(m)
def night(d, c):
    x = NIGHT[(d, c)]
    return 'present' if 'ABSENT' not in x else 'absent' if len(x) == 1 else 'partial'
check('whole nights missed', {c: sum(1 for k in NIGHT if k[1] == c and night(*k) == 'absent') for c in ('TUCCI', 'PETRACCO', 'ROGERS', 'EVANS', 'KELLY', 'SCARPELLI')},
      {'TUCCI': 51, 'PETRACCO': 41, 'ROGERS': 29, 'EVANS': 27, 'KELLY': 11, 'SCARPELLI': 4})

# why a member missed only some votes: date, member, kind, words, page ('note' = the Clerk typed it on the vote sheet)
LEFT, CLOSED, OUT, ALOUD = 'came late, left early or joined only briefly', 'missed only a closed-session vote', 'stepped out for one to four items', 'abstained aloud, sheet says absent'
WHOLE, MIN, NONE = 'absent all night, one sheet wrongly says yes', 'approving minutes of a missed meeting', 'no reason found'
PART = [
 ('2012-01-03','EVANS',NONE,'Commissioner Evans Absent/Excused',3), ('2012-08-21','EVANS',LEFT,'Evans is absent/excused this evening',2),
 ('2013-04-25','TUCCI',LEFT,'Commissioner Tucci has exited from our meeting',21), ('2013-11-19','TUCCI',LEFT,"You're excused, Commissioner",36),
 ('2014-02-04','SCARPELLI',WHOLE,'Commissioner Scarpelli is absent/excused this evening',4), ('2014-02-04','TUCCI',LEFT,'7:59','note'),
 ('2014-04-01','PETRACCO',LEFT,'has exited the commission chambers, officially at 7:33',15), ('2014-09-02','EVANS',LEFT,'Evans is absent/excused this evening',2),
 ('2014-10-07','EVANS',MIN,"I'm absent/excused",49), ('2015-07-07','TUCCI',LEFT,"Commissioner Tucci has left tonight's meeting",20),
 ('2015-09-01','ROGERS',CLOSED,'Exited 7:28','note'), ('2015-10-06','PETRACCO',ALOUD,'I should abstain',111),
 ('2015-11-05','EVANS',LEFT,'Commissioner Evans is absent/excused',2), ('2015-11-05','TUCCI',LEFT,'respectfully ask to be excused',11),
 ('2015-12-01','PETRACCO',LEFT,'I am going to be leaving the meeting',13), ('2016-07-19','PETRACCO',LEFT,'I have to be excused',42),
 ('2016-11-21','EVANS',LEFT,'Exited at 7:50','note'), ('2016-12-20','EVANS',LEFT,'has excused himself from the meeting',43),
 ('2017-07-05','PETRACCO',LEFT,'We have a wake to go to',36), ('2017-07-05','TUCCI',LEFT,'We have a wake to go to',36),
 ('2017-08-15','TUCCI',OUT,'Stepped Away','note'), ('2017-09-05','TUCCI',LEFT,'Commissioner Tucci is absent/excused',2),
 ('2017-11-08','ROGERS',LEFT,'Arrived at 7:23','note'), ('2018-04-03','TUCCI',LEFT,'Commissioner Tucci is absent/excused',2),
 ('2018-06-07','EVANS',OUT,'I had to step out to take a phone call',90), ('2019-06-18','PETRACCO',LEFT,'Left at 7:36','note'),
 ('2019-06-18','ROGERS',LEFT,'Left at 7:36','note'), ('2019-09-17','ROGERS',CLOSED,'Commissioner Rogers just stepped out for a moment',9),
 ('2020-06-04','PETRACCO',LEFT,'Entered at 9:26','note'), ('2020-10-06','TUCCI',OUT,'The Mayor just stepped out for a moment',76),
 ('2020-11-17','EVANS',LEFT,'Exited at 7:30','note'), ('2021-03-16','TUCCI',LEFT,'Mayor Tucci had to be excused from the meeting',20),
 ('2021-08-17','KELLY',LEFT,'Commissioner Kelly will be a few minutes late',3), ('2021-12-21','PETRACCO',LEFT,'in a little while',4),
 ('2022-02-15','PETRACCO',CLOSED,'He stepped out',77), ('2022-08-16','PETRACCO',WHOLE,'Commissioner Petracco is absent, excused this evening',3),
 ('2022-11-14','PETRACCO',LEFT,'Commissioner Petracco had to leave',9), ('2023-03-21','KELLY',LEFT,'having trouble with the access code',5),
 ('2023-04-18','EVANS',OUT,'He stepped out',85), ('2023-04-18','TUCCI',CLOSED,'He stepped away',90),
 ('2024-10-15','PETRACCO',CLOSED,'I think he stepped out',88), ('2025-12-02','TUCCI',ALOUD,'COMMISSIONER TUCCI: Abstain',44)]
check('nights with some votes missed', sorted(k for k in NIGHT if night(*k) == 'partial'), sorted((r[0], r[1]) for r in PART))
rows = []
for d, c, kind, words, p in PART:
    if p == 'note':
        check(f'clerk note {d} {c}', q("select count(*)>0 from vote_exceptions where meeting_date=? and commissioner=? and reason='clerk_note' and raw_text like ?", d, c, f'%{words}%')[0][0], 1)
    else: packet(f'{d}_minutes', p, words)
    x = NIGHT[(d, c)]; ab = sorted(x['ABSENT'])
    rows.append((d, c, len(ab), sum(len(v) for k, v in x.items() if k != 'ABSENT'), kind, words, 'note on the vote sheet' if p == 'note' else f'minutes p.{p}', '; '.join(ab)))
save('partial_absences.csv', ['date', 'member', 'items_missed', 'items_voted', 'kind', 'words_on_record', 'where', 'missed'], rows)
kinds = {k: sum(1 for r in PART if r[2] == k) for k in (LEFT, CLOSED, OUT, ALOUD, WHOLE, MIN, NONE)}
check('kinds of partial night', list(kinds.values()), [27, 5, 4, 2, 2, 1, 1])

# the signed sheet against the spoken vote: date, measure, member, spoken, page in minutes, sheet row, sheet file prefix, page, words
SHEET = [
 ('2010-12-30','RES 308-10','COCCHIOLA','abstained','','Absent/Excused, noted "ABSTAINED DUE TO CONFLIECT"','2010-12-30_minutes',62,'ABSTAINED'),
 ('2011-10-18','RES 218-11','COCCHIOLA','abstained','','Absent/Excused, noted "(Due to Conflict)"','2011-10-18_minutes',69,'Due to'),
 ('2015-10-06','RES 291-15','PETRACCO','I should abstain',111,'Absent/Excused, no note','2015-10-06_minutes',180,'291-15'),
 ('2025-12-02','RES 349-25','TUCCI','Abstain',44,'Absent/Excused, no note','2025-12-02_resolution',24,'349-25'),
 ('2013-07-02','RES 170-13','PETRACCO','I abstain',21,'Yes','2013-07-02_minutes',78,'CARRINO DIMAGGIO'),
 ('2022-05-17','RES 141-22','SCARPELLI',"I'll abstain",6,'Yes','2022-05-17_resolution',1,'Mayor'),
 ('2014-02-04','RES 36-14','SCARPELLI','Commissioner Scarpelli is absent/excused',4,'Yes','2014-02-04_minutes',81,'raffle'),
 ('2021-04-06','RES 77-21','EVANS','He stepped out',46,'Yes','2021-04-06_resolution',11,'Distracted Driving'),
 ('2021-04-20','RES 106-21','PETRACCO','He stepped out',54,'Yes','2021-04-20_resolution',19,'Contract Negotiations'),
 ('2022-08-16','RES 223-22','TUCCI','He stepped away',127,'Yes','2022-08-16_resolution',9,'311,643.01'),
 ('2022-08-16','RES 221-22','TUCCI','(not called)',128,'Yes','2022-08-16_resolution',5,'August 16, 2022'),
 ('2022-08-16','RES 221-22','PETRACCO','Commissioner Petracco is absent, excused',3,'Yes','2022-08-16_resolution',5,'August 16, 2022'),
 ('2022-08-16','RES 225-22','TUCCI',"while he's out",128,'Yes','2022-08-16_resolution',12,'Summer Theatre'),
 ('2025-07-01','RES 167-25','SCARPELLI','He stepped out for a second',127,'Yes','2025-07-01_resolution',4,'7,000.00'),
 ('2025-07-01','RES 168-25','SCARPELLI','(no answer when called)',128,'Yes','2025-07-01_resolution',5,'50,485.95'),
 ('2014-04-01','RES 73-14','PETRACCO','Aye',11,'Absent/Excused','2014-04-01_minutes',76,'Autism'),
 ('2015-11-05','RES 317-15','TUCCI','Aye',8,'Absent/Excused','2015-11-05_minutes',41,'Delta Dental')]
for d, m, c, said_, p, mark, f, fp, words in SHEET:
    if p and said_[0] != '(': packet(f'{d}_minutes', p, said_)
    packet(f, fp, words)
save('vote_sheet_mismatches.csv', ['date', 'measure', 'member', 'minutes_say', 'minutes_page', 'signed_sheet_row', 'sheet_file', 'sheet_page'],
     [r[:6] + (q('select distinct source_file from pages where source_file like ? and page_number=? and text like ? order by 1', r[6] + '%', r[7], '%' + r[8].split()[0] + '%')[0][0], r[7]) for r in SHEET])
cert = q("select meeting_date,measure_id,commissioner from votes where vote='ABSTAIN' and vote_basis='certified_grid'")
check('abstentions on signed sheets', (len(cert), sum(1 for r in cert if r[0] >= '2012')), (64, 59))
check('RES 349-25 as the ledger has it', dict(q("select commissioner,vote from votes where measure_id='RES 349-25'")), {'EVANS': 'AYE', 'TUCCI': 'ABSENT', 'SCARPELLI': 'AYE', 'PETRACCO': 'AYE', 'KELLY': 'AYE'})
check('three yes votes in the room, RES 223-22', sorted(c for c, x in q("select commissioner,vote from votes where measure_id='RES 223-22'") if x == 'AYE' and c != 'TUCCI'), ['EVANS', 'KELLY', 'SCARPELLI'])
nechn = q("select distinct a.meeting_date,v.vote from agenda_items a join votes v on v.meeting_date=a.meeting_date and v.measure_id=a.measure_id and +v.commissioner='TUCCI' where a.meeting_date>='2012' and (upper(a.description) like '%NORTHWEST ESSEX%' or a.measure_id='RES 301-13') order by 1")
check('Tucci on the health network', (len(nechn), [r for r in nechn if r[1] != 'ABSTAIN']), (16, [('2022-11-01', 'ABSENT'), ('2025-12-02', 'ABSENT')]))

# were members absent more often on nights with a matter they abstain on?
TIES = {'TUCCI': ['NORTHWEST ESSEX', '777 NUTLEY', '413 NUTLEY', 'BLOCK 2304', 'IACULLO', 'DIAMOND SPRING', '116 HARRISON', 'BRANCATO', 'PIRO, ZINNA', 'GENITEMPO', 'PASHMAN', 'AXA EQUITABLE'],
        'PETRACCO': ['SEARLE', 'CARRINO', 'FRANKLIN STEAK', 'LINK2GOV', 'ALESSIO'],
        'ROGERS': ['PBA', 'HUDDLE', 'RENT CONTROL', 'SALARIES OF CERTAIN OFFICERS'],
        'EVANS': ['RED CROSS', 'HATCH MOTT', 'MOTT MACDONALD', 'HOMETOWN HEROES', 'FIRST AID SQUAD', 'AXA EQUITABLE'],
        'KELLY': ['FOLEY', 'VFW', 'AMERICAN LEGION', 'CHAMBERS', 'CORRECTIVE ACTION PLAN']}
AG = {}
for d, m, t in q('select distinct meeting_date,measure_id,description from agenda_items'): AG.setdefault(d, []).append((m, flat(t).upper()))
rows, tot = [], [0, 0, 0, 0]
for c, names in TIES.items():
    a = b = x = y = 0; missed = []
    for d, cc in NIGHT:
        if cc != c or night(d, c) == 'partial': continue
        hit = sorted({m for m, t in AG.get(d, []) if any(n in t for n in names)}); ab = night(d, c) == 'absent'
        if hit: a += ab; b += 1; missed += [f"{d} ({', '.join(hit)})"] * ab
        else: x += ab; y += 1
    n, K = b + y, a + x
    p = sum(comb(K, i) * comb(n - K, b - i) for i in range(a, min(K, b) + 1)) / comb(n, b)
    rows.append((c, a, b, round(100 * a / b), x, y, round(100 * x / y), round(p, 2), '; '.join(names), '; '.join(sorted(missed))))
    tot = [i + j for i, j in zip(tot, (a, b, x, y))]
save('absence_test.csv', ['member', 'conflict_nights_absent', 'conflict_nights', 'pct', 'other_nights_absent', 'other_nights', 'pct_other', 'chance_of_this_many_or_more', 'names_searched', 'conflict_nights_missed'], rows)
check('absence test', ([r[:7] for r in rows], tot), ([('TUCCI', 6, 66, 9, 45, 318, 14), ('PETRACCO', 0, 24, 0, 41, 362, 11), ('ROGERS', 11, 70, 16, 18, 155, 12), ('EVANS', 0, 14, 0, 27, 374, 7), ('KELLY', 2, 19, 11, 9, 133, 7)], [19, 193, 140, 1342]))
for f, p, w in (('2017-06-20_minutes', 44, 'if all four abstained, I believe it would be a "yes" vote'), ('2017-06-20_minutes', 45, 'you should vote "no", and not abstain'),
                ('2025-09-16_minutes', 46, 'he has abstained from voting on that item'), ('2025-12-02_minutes', 44, 'COMMISSIONER TUCCI: Second'),
                ('2014-07-15_minutes', 100, "I don't believe I have a conflict, but I'm going to abstain"), ('2018-03-20_minutes', 40, 'COMMISSIONER ROGERS: Second')): packet(f, p, w)
law = lambda c: flat(q('select text from law_sections where citation=?', c)[0][0])
for c, w in (('N.J.S.A. 40:72-14', 'shall be taken by yeas and nays and entered in the minutes'), ('N.J.S.A. 10:4-14', 'the vote of each member'), ('N.J.S.A. 40A:16-3', 'without being excused from attendance by a majority of the members')): check('law ' + c, w in law(c), True)
B777 = {d: a for d, a in q("select meeting_date,sum(amount) from payments where po_number in ('25-00211','25-00890') and upper(vendor) like '%777%' group by 1")}
check('777 Bloomfield payments voted yes on', round(sum(B777[d] for d in ('2025-01-21', '2025-04-01', '2025-07-01')), 2), 3180000.0)
check('Tucci on ORD 3576', q("select vote from votes where measure_id='ORD 3576' and commissioner='TUCCI'"), [('AYE',)])

# ---------- CLAIMS_VS_RECORDS.md ----------
AUD = {y: next(f for f in FILES if f.startswith(f'undated_financial_{y}_Audit')) for y in range(2016, 2026)}
def audit_pdf(y):
    f = os.path.join(os.path.dirname(os.path.abspath(DB)), 'pdfs', AUD[y])
    if not os.path.exists(f) or not shutil.which('pdftotext'): return None
    return subprocess.run(['pdftotext', '-layout', f, '-'], capture_output=True, text=True).stdout
_POOL = concurrent.futures.ThreadPoolExecutor(3); _AJOBS = {y: _POOL.submit(audit_pdf, y) for y in range(2016, 2026)}   # read the audits while the other checks run
apage = lambda y, p: page(AUD[y], p)

# HH. unspent money from closed budgets voted into the Capital Improvement Fund
# reserve year, vote date, resolution, voted, audit amount, year and page of that audit, resolution page, note
MOVED = [
 (2018, '2019-11-07', 'RES 277-19', 1375000, 1375000, 2019, 118, 30, ''),
 (2019, '2021-01-05', 'RES 1-21', 500000, 500000, 2020, 120, 1, 'replaced RES 316-20 of December 15, 2020, which named the wrong budget year and law'),
 (2020, '2021-11-04', 'RES 285-21', 280000, 280000, 2021, 121, None, 'the same vote moved $1,400,000 into the snow removal line'),
 (2021, '2022-03-15', 'RES 98-22', 1500000, 1500000, 2022, 119, 11, 'inside the three months'),
 (2022, '2023-12-05', 'RES 309-23', 1500000, 1709000, 2023, 116, 11, 'the audit shows $209,000 more than the vote; no other vote found'),
 (2023, '2024-11-07', 'RES 327-24', 1890000, 1890000, 2024, 118, 5, 'agenda calls it RES 326-24; no minutes or marked vote sheet posted'),
 (2024, '2025-06-17', 'RES 161-25', 2000000, 2000000, 2025, 117, 13, 'same night the 2025 budget was adopted'),
 (2025, '2026-04-21', 'RES 83-26', 1500000, None, None, None, 1, 'cites 40A:4-58; the text scan garbles this amount, so it was read from the page image; no minutes posted'),
]
out = []
for y, d, m, v, a, ay, ap, rp, note in MOVED:
    late = (dt.date.fromisoformat(d) - dt.date(y + 1, 3, 31)).days
    if a:
        check(f'capital fund {y} reserves in audit', f'{a:,}.00' in apage(ay, ap), True)
    if rp and y != 2025:
        packet(f'{d}_resolution', rp, f'{v:,}.00')
    out.append((y, d, m, v, a or 'audit not yet issued', max(late, 0), note))
packet('2021-11-04_minutes', 31, 'the Capital Improvement Fund for $280,000')
packet('2026-04-21_resolution', 2, '$2,250,000.00')
check('moved into capital fund', (sum(r[3] for r in MOVED), sum(r[3] for r in MOVED if r[0] != 2021), sum(r[4] or 0 for r in MOVED)), (10545000, 9045000, 9254000))
save('capital_fund_transfers.csv', ['budget_year_unspent', 'vote_date', 'resolution', 'amount_voted', 'amount_in_audit', 'days_after_march_31', 'note'], out)
for c, w in (('N.J.S.A. 40A:4-59', 'If, during the first 3 months of any fiscal year'), ('N.J.S.A. 40A:4-59', 'insufficient to pay the claims authorized or incurred during said preceding year'),
             ('N.J.S.A. 40A:4-60', 'all remaining unexpended balances shall forthwith lapse'), ('N.J.S.A. 40A:4-62.1', 'Unexpended balances budgeted annually for storm recovery may be lapsed into the reserve')):
    check('law ' + c, w in law(c), True)
check('audits citing 40A:4-59', q("select count(*) from pages where source_file like 'undated_financial_20%_Audit%' and text like '%4-59%'")[0][0], 0)
packet('undated_financial_2025_Adopted_User_Friendly_Budget', 2, '42,828,417.20'); packet('2025-06-17_resolution', 4, '43,876,408.12')
check('municipal levy rise 2025', round(43876408.12 - 42828417.20, 2), 1047990.92)
for p, w in ((101, '1,412,025.00'), (101, '1,709,000.00')): check('2023 audit ' + w, w in apage(2023, p), True)
for y, p, w in ((2021, 103, '1,455,796.55'), (2021, 105, '1,450,000.00'), (2021, 34, '1,839,514.08'), (2021, 34, '984,342.06'), (2020, 104, '580,000.00'), (2018, 99, '550,000.00'), (2023, 101, '200,000.00'), (2025, 99, '300,000.00')):
    check(f'{y} audit p.{p} {w}', w in apage(y, p), True)
packet('2026-01-20_resolution', 14, '5,467,081.35')
check('pension bills 2026', (paid("po_number='26-00744'"), paid("po_number='26-01107'"), round(5467081.35 - 4745909, 2)), (721172.35, 4745909.0, 721172.35))

# II. Roche-site tax deals: collected against the tax without the deal
RATE = {2019: (1.283, .557, 1.768, 3.608), 2020: (1.292, .584, 1.806, 3.682), 2021: (1.283, .594, 1.835, 3.712), 2022: (1.308, .620, 1.936, 3.864),
        2023: (.878, .405, 1.293, 2.576), 2024: (.897, .398, 1.337, 2.632), 2025: (.919, .397, 1.383, 2.699)}
deals, S = [], {}
for y, (mu, co, sc, tot) in RATE.items():
    T, pos = '', []
    for p, t in q('select page_number,text from pages where source_file=? order by 1', AUD[y]):
        pos.append((len(T), p)); T += ' ' + flat(t)
    num = lambda s: float(s.replace(',', ''))
    for m in re.finditer(r'The Township (?:collected|recognized revenue in the amount of) \$([\d,]+\.\d\d).{0,900}?taxes which would have been paid on (?:this property|these two properties) for \d{4} without the abatement would have been \$([\d,]+\.\d\d) of which \$([\d,]+\.\d\d)', T):
        who = re.findall(r'Seton Hall|100 Metro|200 Metro|senior citizen', T[max(0, m.start() - 3200):m.end()], re.I)[-1]
        if who.lower().startswith('senior'):
            continue
        c, f, u = map(num, m.groups()); local = f * (mu + sc) / tot
        check(f'{who} {y} municipal share follows the tax rate', abs(f * mu / tot - u) / u < .012, True)
        pg = [p for o, p in pos if o <= m.end()][-1]
        deals.append((y, {'Seton Hall': 'medical school'}.get(who, who + ' Boulevard'), c, f, round(local, 2), round(c - local, 2), f'{100 * c / local:.0f}%', pg))
        s = S.setdefault(y, [0, 0, 0, 0]); s[0] += c; s[1] += f; s[2] += local; s[3] += c * .95 * sc / (mu + sc)
save('roche_tax_deals.csv', ['year', 'property', 'collected', 'full_tax_without_deal', 'municipal_and_school_part_of_full_tax', 'collected_minus_that_part', 'collected_as_share', 'audit_page'], deals)
part = lambda ys, i: sum(S[y][i] for y in ys)
check('tax deals 2019-2025', (len(deals), round(part(S, 0), 2), round(part(S, 1), 2)), (17, 14185721.61, 18136481.27))
check('tax deals against local tax', (round(part((2019, 2020, 2021, 2022), 0) - part((2019, 2020, 2021, 2022), 2)), round(part((2023, 2024, 2025), 0) - part((2023, 2024, 2025), 2)), round(S[2025][0] - S[2025][2]), round(100 * S[2025][0] / S[2025][2])),
      (207034, -1354898, -626010, 81))
check('school-rate part', round(part(S, 3), -5), 8000000)
for y, p, w in ((2025, 82, 'such amount to increase by 5 percent every 5 years'), (2025, 83, 'such amount to increase by 2 percent each year'), (2025, 84, '1,173,967'), (2023, 14, '1,050,000.00'), (2025, 13, '332,817.78'),
                (2025, 85, 'a copy of the related tax abatement agreement was not available'), (2024, 164, 'separate billing analysis'), (2025, 164, 'have been resolved')):
    check(f'{y} audit p.{p}: {w}', w.lower() in apage(y, p).lower(), True)
check('school building ordinances', [bool(q("select 1 from agenda_items where measure_id=? and description like ? and description like '%BOARD OF EDUCATION BUILDINGS%'", m, f'%{a}%')) for m, a in (('ORD 3519', '600,000'), ('ORD 3527', '450,000'), ('ORD 3592', '700,000'))], [True] * 3)
check('money sent to the schools', [paid('po_number=?', p) for p in ('23-03402', '23-03893', '26-01501')], [600000.0, 100000.0, 700000.0])

# KK. what the October 2023 bonds cost, allowing for the premium
PR, CP = [425, 450, 465, 475, 500, 525, 550, 565, 585, 600], [5] * 7 + [4] * 3
flow = [(h / 2, a * 1000 * k / 200) for i, (a, k) in enumerate(zip(PR, CP)) for h in range(1, 2 * i + 3)] + [(i + 1, a * 1000) for i, a in enumerate(PR)]
lo, hi = 0.0, .1
for _ in range(80):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if sum(v / (1 + mid / 2) ** (2 * t) for t, v in flow) > sum(PR) * 1000 + 255225.20 else (lo, mid)
net = sum(v for t, v in flow) - sum(PR) * 1000 - 255225.20
check('2023 bonds', (sum(PR), round(100 * mid, 2), round(net), round(sum(sum(PR[i:]) for i in range(10)) * 25)), (5140, 3.52, 1082175, 747625))
for y, p, w in ((2023, 57, '5,140,000'), (2023, 89, '255,225.20'), (2023, 55, '13,106,000'), (2023, 55, '9,591,000')): check(f'{y} audit p.{p} {w}', w in apage(y, p), True)
for w in ('7,152,247.74', '7,861,662.64', '8,298,080.82'): check('surplus ' + w, any(w in flat(t) for y in (2022, 2023, 2024, 2025) for t, in q('select text from pages where source_file=? and page_number between 8 and 15', AUD[y])), True)
check('777 note repaid', paid("meeting_date='2026-03-03' and amount=8339055.55"), 8339055.55)

# statements tested: date, speaker, minutes page, words, result, what the record shows
E9 = 'Evans'
CLAIMS = [
 ('2025-06-17', E9, 42, 'required by the -- by statute is to move certain balances around to a combined account that relate to the prior year', 'Contradicted', 'The law allows such transfers; it does not require them, and gives three months'),
 ('2022-11-01', E9, 135, '100 percent of the local taxes', 'Held up then, not since', 'All three deals together matched through 2022, then fell $1,485,962 short in 2023-2025'),
 ('2022-11-01', E9, 135, 'a 2 percent escalator', 'Partly', 'Two minimums rise 2% a year; the medical school base rises 5% every five years'),
 ('2020-05-05', E9, 13, 'as well as a piece that goes to the schools for this, which is allocated separately', 'Not supported', 'The audits show no school share set aside; the first school payment found is November 2023'),
 ('2025-05-06', E9, 63, "They're all municipal revenues", 'Conflicts with earlier statements', 'In 2018, 2020 and 2022 the same speaker said the deals include school tax'),
 ('2025-07-01', E9, 116, 'There were a couple of recommendations, which was to continue to incorporate technology into', 'Left something out', 'The second recommendation was about reconciling the tax-deal bills to the contracts'),
 ('2023-09-19', E9, 39, 'very close to 2.5 percent', 'Forecast missed', 'About 3.52% after counting the premium'),
 ('2023-09-19', E9, 39, "so our outstanding debt won't go up", 'Contradicted', 'General bonds rose from $9,591,000 to $13,106,000 that year'),
 ('2025-01-07', E9, 16, 'about the amount of the interest cost on the debt', 'Close', 'Interest was $339,055.55, or $240,303.53 after the premium, against $220,000 of rent'),
 ('2025-05-06', 'township auditor', 57, '8.2 million', 'Held up', 'The audits show surplus of $7.15, $7.86 and $8.30 million for 2022 to 2024, slightly better than stated'),
 ('2025-06-03', 'Petracco', 25, 'at no cost to the Township', "Can't tell", 'Township fee income from these jobs fell from $255,432.50 in 2020 to $74,717.85 in 2024'),
]
for d, who, p, w, r, rec in CLAIMS:
    packet(d + '_minutes', p, w)
save('claims_checked.csv', ['date', 'speaker', 'minutes_page', 'words', 'result', 'what_the_record_shows'], CLAIMS)
for f, p, w in (('2018-11-07_minutes', 135, 'had to pay 100 percent of the municipal and school tax'), ('2018-12-18_minutes', 17, '2 percent a year'), ('2020-03-06_minutes', 6, 'money we set aside for the pilot that are due to the school'),
                ('2025-06-17_minutes', 31, 'of which the municipal share is $93')): packet(f, p, w)

# ---------- tenth review: PATTERNS_AND_PRICES.md ----------
norm = lambda s: re.sub(r'[^A-Z0-9]', '', s.upper())
def ident(prefix, p, vin):
    r = q('select text from pages where source_file like ? and page_number=?', prefix + '%', p)
    check(f'vehicle ID {vin} on {prefix} p.{p}', any(norm(vin) in norm(t) for t, in r), True)
BOTH = [
 ('2003 Ford E-250', '1FTNE24L53HA91070', '2021-08-17', 'RES 192-21', 5, 1661.00, 'Jersey One Auto Sales', '2022-02-01', 'RES 48-22', 27, 6508.50, 'Storm Ida, September 1, 2021'),
 ('2002 GMC Yukon', '1GKEK13Z82J176845', '2021-08-17', 'RES 192-21', 5, 1561.00, 'Jersey One Auto Sales', '2022-02-01', 'RES 48-22', 27, 4759.50, 'Storm Ida, September 1, 2021'),
 ('2018 Dodge Charger', '2C3CDXKTXJH248906', '2024-01-16', 'RES 09-24', 3, '', 'Bibbs Auto Recycling ($3,000 for seven vehicles)', '2022-05-17', 'RES 144-22', 4, 33063.59, 'accident, March 13, 2022'),
]
for v in BOTH:
    ident(v[2] + '_resolution', v[4], v[1]); ident(v[7] + '_resolution', v[9], v[1])
    packet(v[7] + '_resolution', v[9], f'{v[10]:,.2f}')
    if v[5]: packet(v[2] + '_resolution', v[4], f'{v[5]:,.2f}')
check('claims on the three', round(sum(v[10] for v in BOTH), 2), 44331.59)
check('storm pair sold', BOTH[0][5] + BOTH[1][5], 3222.0)
check('storm pair claimed', BOTH[0][10] + BOTH[1][10], 11268.0)
save('vehicles_sold_and_insured.csv', ['vehicle', 'vin', 'sale_date', 'sale_resolution', 'sale_page', 'sale_price', 'buyer', 'claim_date', 'claim_resolution', 'claim_page', 'insurance_value', 'cause_of_loss'], BOTH)
packet('2022-02-01_resolution', 27, 'were destroyed by the flood from Tropical Storm Ida while located at the Township Garage')
packet('2022-05-17_resolution', 4, 'pick up the vehicle at 1 Tremont Place')
packet('2022-05-17_minutes', 37, 'just to save some time')
packet('2024-01-16_resolution', 3, 'is in possession of')
packet('2022-08-02_resolution', 3, 'to be used for parts')
TWINS = [
 ('2012 Dodge Charger', '2C3CDXAT9CH260971', '2021-12-21', 10, 46635.50, '2C3CDXAT0CH260972', '2024-01-16', 3, '$3,000 for seven'),
 ('2012 Dodge Charger', '2C3CDXAT9CH260971', '2021-12-21', 10, 46635.50, '2C3CDXAT2CH260973', '2025-08-19', 10, '$2,500 for six'),
 ('2013 Dodge Charger', '2C3CDXAT2DH661313', '2021-12-21', 10, 48117.50, '2C3CDXAT7DH661310', '2024-01-16', 3, '$3,000 for seven'),
 ('2013 Dodge Charger', '2C3CDXAT2DH661313', '2021-12-21', 10, 48117.50, '2C3CDXAT0DH661312', '2024-01-16', 3, '$3,000 for seven'),
 ('2013 Dodge Charger', '2C3CDXAT2DH661313', '2021-12-21', 10, 48117.50, '2C3CDXAT9DH661311', '2025-08-19', 10, '$2,500 for six'),
 ('2008 Crown Victoria', '2FAFP71V48X152486', '2021-12-21', 10, 16149.50, '2FAFP71V08X152484', '2025-08-19', 10, '$2,500 for six'),
 ('2003 International truck', '3HTMNAAL73N585191', '2022-02-01', 27, 18819.50, '3HTMNAAL53N585190', '2022-08-16', 11, '$2,222.00'),
 ('2005 Ford Ranger', '1FTYR15E25PA72481', '2022-02-01', 27, 8636.50, '1FTYR15E04PA72480', '2022-11-14', 6, '$2,353.99'),
]
serial = lambda p, d, s: check(f'serial {s} on {d} p.{p}', any(s in norm(t).replace('O', '0') for t, in q('select text from pages where source_file like ? and page_number=?', d + '_resolution%', p)), True)
for v in TWINS:
    serial(v[3], v[2], v[1][-6:]); serial(v[7], v[6], v[5][-6:]); packet(v[2] + '_resolution', v[3], f'{v[4]:,.2f}')
save('near_twin_vehicles.csv', ['vehicle', 'insured_vin', 'claim_vote', 'claim_page', 'insurance_value', 'sold_vin', 'sale_vote', 'sale_page', 'sale_price'], TWINS)
check('police vehicle claim adds up', round(sum((48117.50, 4878.50, 5867.50, 46635.50, 46929.50, 4736.00, 16149.50, 3308.33, 15437.00, 21225.00, 22607.50)), 2), 235891.83)
REPL = ('22-00933', '22-00960', '22-00984', '22-00996', '22-04195', '22-04197', '22-04206', '21-03200')
check('eight replacement orders', round(sum(paid('po_number=? and public_safety>0', x) for x in REPL), 2), 316917.72)
check('order 22-00984 is twice 22-00933', paid("po_number='22-00984'"), 2 * paid("po_number='22-00933'"))
check('paid February 20, 2024', q("select count(distinct po_number) from payments where meeting_date='2024-02-20' and po_number in ('22-00996','22-04195','22-04197','22-04206')")[0][0], 4)

# the State form on increases over 20 percent, against the votes
votes20 = {}
for d, pro, amt in q("select meeting_date,professional,change_amount from change_orders where change_amount>0 and percent_of_original>20.05 and meeting_date between '2013' and '2026'"):
    a = votes20.setdefault(d[:4], [0, 0, 0.0]); a[0] += 1; a[1] += (not pro); a[2] += amt
rows = []
for y, src, p, n, says, box in q('select list_year,source_file,page_number,row_count,state,box from (select list_year,source_file,page_number,' + ','.join(f'"{x[1]}" as {a}' for x, a in zip(q('pragma table_info(change_order_list_pages)')[3:6], ('row_count', 'state', 'box'))) + ' from change_order_list_pages) where list_year between 2013 and 2025 order by 1,2,3'):
    a = votes20.get(str(y), [0, 0, 0.0]); rows.append((y, src, p, says, box or 'not read', n, a[0], a[1], round(a[2], 2)))
save('change_order_forms.csv', ['increases_in_year', 'budget_file', 'page', 'form_says', 'none_box', 'rows_listed', 'increases_over_20_percent', 'of_those_not_professional', 'total_of_those_increases'], rows)
check('increases over 20% by year', {y: a[0] for y, a in votes20.items()}, {'2013': 7, '2014': 9, '2015': 5, '2016': 9, '2017': 3, '2018': 6, '2019': 13, '2020': 7, '2021': 11, '2022': 13, '2023': 3, '2024': 7, '2025': 8})
check('2020 and 2021 totals', (round(votes20['2020'][2], 2), round(votes20['2021'][2], 2), votes20['2020'][1], votes20['2021'][1]), (211979.73, 241155.39, 1, 0))
check('2020 forms all ticked and blank', {(r[3], r[4]) for r in rows if r[0] == 2020}, {('blank', 'ticked')})
quote('2020-05-05_resolution_Resolutions_a481c5.pdf', 5, 'for a total adjusted contract amount of $120,000.00')
check('exact 20%', len([1 for a, b in q('select percent_this_order,percent_of_original from change_orders where change_amount>0 and professional=0') if any(x is not None and abs(x - 20) < .02 for x in (a, b))]), 8)
check('non-professional increases', q('select count(*) from change_orders where change_amount>0 and professional=0')[0][0], 74)

# leaf and brush recycling by department and order year; 23-00655 paid a 2022 bill
LIMIT = {'20': 75000.0, '21': 76500.0, '22': 81253.18, '23': 107634.65, '24': 100000.0, '25': 81155.80}
leaf = {y: [0.0, 0.0] for y in LIMIT}
for po, amt, w in q("select po_number,amount,public_works from payments where upper(vendor) like '%ROTONDI%' and po_number>='20-' and po_number<'26-'"):
    y = '22' if po == '23-00655' else po[:2]
    leaf[y][0 if w else 1] += amt
rows = [('20' + y, round(a, 2), round(b, 2), round(a + b, 2), LIMIT[y]) for y, (a, b) in sorted(leaf.items())]
save('leaf_recycling_by_department.csv', ['orders_from', 'public_works', 'parks', 'total', 'limit_voted_with_increases'], rows)
check('leaf totals', [r[1:4] for r in rows], [(76872.6, 45453.35, 122325.95), (69455.15, 15957.0, 85412.15), (76732.25, 17730.0, 94462.25), (106700.9, 28830.7, 135531.6), (86686.0, 29971.5, 116657.5), (81155.8, 19415.5, 100571.3)])
check('Parks six years', round(sum(r[2] for r in rows), 2), 157358.05)
check('Parks 2020 whole yards', sum(abs(a / 9.85 - round(a / 9.85)) < .001 for a, in q("select amount from payments where upper(vendor) like '%ROTONDI%' and po_number like '20-%' and parks_property>0")), 10)
for d, p, w in (('2019-12-03', 13, 'not to exceed $75,000.00'), ('2020-12-15', 19, '$75,000.00'), ('2022-02-15', 6, '$1,500.00'), ('2023-02-21', 15, '$6,253.18'), ('2023-12-05', 13, '$95,000.00'), ('2024-02-20', 7, '$12,634.65'),
                ('2024-02-06', 25, '$80,000.00'), ('2024-12-03', 10, '$20,000.00'), ('2026-04-07', 13, 'total adjusted contract amount of $81,155.80'), ('2025-12-16', 41, '$8.44 per cubic yard')): packet(d + '_resolution', p, w)

# counsel's rate, library jobs, uniforms, electrical work, Viridian
packet('2025-12-16_resolution', 14, 'has submitted a 2026 fee schedule to provide such services at an hourly rate of $250.00')
packet('2026-04-21_resolution', 18, 'incorrectly stated the hourly rate'); packet('2026-04-21_resolution', 18, 'intended and correct rate was $295.00')
packet('2024-12-17_resolution', 25, '$250.00'); packet('2023-11-09_resolution', 25, '$215.00'); packet('2025-07-01_resolution', 19, 'hourly rate of $295.00')
packet('2022-12-06_resolution', 6, 'were received and opened on Wednesday, September 7, 2022'); packet('2023-01-17_resolution', 2, 'as a result of Value Engineering between the Architect and Contractor')
packet('2021-09-21_resolution', 30, 'went out of business after signing a contract'); packet('2021-09-21_resolution', 30, '249,340.00')
days = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
check('library waits', (days('2022-09-07', '2022-12-06'), days('2020-10-14', '2021-09-21'), days('2021-08-17', '2021-09-01')), (90, 342, 15))
check('library paid', (paid("po_number='23-00726'"), paid("po_number='21-03397'")), (800000.0, 280400.0))
packet('2024-12-03_resolution', 14, '$147,000.00'); packet('2024-12-03_resolution', 14, '$12,500.00')
packet('2024-06-06_agenda', 3, 'Total Amount: $60,500.00'); packet('2026-01-20_agenda', 3, 'Total: $168,500.00')
check('uniforms paid', [paid("upper(vendor) like '%TURNOUT%' and meeting_date like ?", y + '%') for y in ('2025', '2026')], [75691.64, 73287.52])
check('DNT paid', q("select count(*),sum(amount) from payments where upper(vendor) like 'DNT %' and meeting_date like '2026%'")[0], (8, 16125.0))
vir = {}
for a, d, m, amt, orig in q("select award_measure,meeting_date,measure_id,change_amount,original_amount from change_orders where contractor_family='VIRIDIAN' and change_amount>0 order by 1,2"):
    vir.setdefault(a, [orig, orig, 0]); vir[a][1] += amt; vir[a][2] += 1
save('viridian_contracts.csv', ['first_vote', 'started_at', 'increases', 'ended_at'], [(a, o, n, round(t, 2)) for a, (o, t, n) in sorted(vir.items())])
check('Viridian contracts', [round(vir[a][1], 2) for a in ('RES 45-19', 'RES 163-18', 'RES 80-17')], [42383.75, 32995.98, 30441.56])
check('Viridian paid', paid("replace(upper(vendor),' ','') like '%VIRIDIAN%' or replace(upper(vendor),' ','') like '%VERIDIAN%'"), 350949.65)

# ---------- eleventh review: TAX_DEALS_AND_RESERVES.md ----------
# TT. guaranteed minimum payments. 100 Metro's year one is 2019: its 2020 payment fits to the dollar. 200 Metro's is 2022, the year it opened.
BASE = {'100 Metro Boulevard': 927241, '200 Metro Boulevard': 1173967}
BUDGET = {('100 Metro Boulevard', 2023): 1003675.00, ('200 Metro Boulevard', 2023): 1270740.00}
BILLED = {('100 Metro Boulevard', 2023): 1228678.68, ('200 Metro Boulevard', 2023): 1043060.83, ('100 Metro Boulevard', 2024): 1246447.72, ('200 Metro Boulevard', 2024): 1277414.28}
low = {(w, y): round(b * 1.02 ** (y - 2019), 2) for w, b in BASE.items() for y in range(2019, 2026)}
YEAR1 = {'100 Metro Boulevard': 2019, '200 Metro Boulevard': 2022}
# land tax on the building's own lot, by the year taxed: State sale-file values before the 2023 revaluation, then $1 million an acre
LANDTAX = {(w, y): round(v * r, 2) for w, old, new in (('100 Metro Boulevard', 828000, 1381000), ('200 Metro Boulevard', 672000, 1119000)) for y, v, r in ((2022, old, .03864), (2023, new, 1695873.54 / 66953600), (2024, new, .02632))}
rows = []
for y, w, c, f, l, d, s, pg in deals:
    if w not in BASE: continue
    m = round(BASE[w] * 1.02 ** (y - YEAR1[w]), 2); cr = LANDTAX.get((w, y - 1), '')
    rows.append((w, y, YEAR1[w], m, cr, BUDGET.get((w, y), ''), BILLED.get((w, y), ''), c, round(c - m, 2), round(c - m + cr, 2) if cr else '', pg))
save('tax_deal_minimums.csv', ['building', 'year', 'year_one', 'minimum_for_a_full_year', 'land_tax_credit_my_estimate', 'township_budget_expected', 'billed_on_state_form', 'collected', 'collected_minus_minimum', 'collected_minus_minimum_after_credit', 'audit_page'], sorted(rows))
gap = {(r[0][:3], r[1]): r[8] for r in rows}; net = {(r[0][:3], r[1]): r[9] for r in rows}
check('200 Metro against a 2019 start, my first and mistaken test', [round(r[7] - low[r[0], r[1]]) for r in sorted(rows) if r[0][:3] == '200' and r[1] > 2022], [-97875, -100817, 29175])
check('200 Metro from 2022, after a land-tax credit', [round(net['200', y]) for y in (2023, 2024, 2025)], [1384, 2286, 134882])
check('200 Metro expected payments', [(round(r[3]), round(r[4]), round(r[3] - r[4])) for r in sorted(rows) if r[0][:3] == '200' and r[1] > 2022], [(1197446, 25966, 1171480), (1221395, 28343, 1193052), (1245823, 29452, 1216371)])
check('200 Metro 2022 payment in months', round(12 * 922633.98 / 1173967, 1), 9.4)
check('100 Metro 2025 with a credit', (round(LANDTAX['100 Metro Boulevard', 2024]), round(net['100', 2025])), (36348, 3635))
check('share of rent', round(.135 * 7245828, -3), 978000.0)   # the rent is from a search summary of the owner's federal filing
packet('2022-02-16_planning_board_Planning_Board_attachment_150', 19, '1.119 ACRES'); packet('2022-02-16_planning_board_Planning_Board_attachment_150', 19, '1.381 ACRES')
packet('2022-03-15_resolution', 22, 'No. 93-22'); packet('2022-03-15_resolution', 23, 'Block 201, Lot 1.02 (200 Metro Boulevard, Phase 2)'); packet('2022-03-14_news_14555', 1, 'at 200 Metro Boulevard')
packet('undated_financial_2025_Audit', 84, '13.50% of the annual gross revenue'); packet('undated_financial_2025_Audit', 83, '11.92% of the annual gross revenue')
check('100 Metro against minimum', [round(gap['100', y]) for y in (2023, 2024, 2025)], [225003, 237843, -32713])
check('200 Metro two years under, by the mistaken 2019 start', round(1172864.33 + 1195337.75 - low['200 Metro Boulevard', 2023] - low['200 Metro Boulevard', 2024]), -198692)
check('minimums match the 2023 budget', [round(low[k]) for k in BUDGET], [int(v) for v in BUDGET.values()])
check('100 Metro 2020 is the minimum', (round(961660.96 - 15875.09, 2), low['100 Metro Boulevard', 2020]), (945785.87, 945785.82))
check('100 Metro over in total', round(sum(r[8] for r in rows if r[0].startswith('100'))), 918716)
check('billed under the minimum', round(low['200 Metro Boulevard', 2023] - 1043060.83), 227679)
check('200 Metro if year one is 2022', [round(c - 1173967 * 1.02 ** (y - 2022)) for y, c in ((2023, 1172864.33), (2024, 1195337.75), (2025, 1351252.85))], [-24582, -26058, 105430])
for y, p, w in ((2025, 83, 'equal to $927,241'), (2025, 84, 'equal to $1,173,967'), (2023, 16, '1,003,675.00'), (2023, 16, '1,270,740.00'), (2023, 16, '156,518.89'), (2022, 19, '31,308.14'), (2023, 18, '7,931.84'), (2024, 19, '55,604.36'), (2025, 18, '42,651.11'),
                (2024, 164, 'has not prepared a separate billing analysis that is agreed to the tax abatement contracts'), (2022, 87, 'PB-200 Metro Urban Renewal'), (2025, 84, 'PB-200 Metro Urban Renewal')):
    # the 2023 audit's page 16 was scanned sideways and its text is stored backwards
    check(f'{y} audit p.{p}: {w}', w.lower() in apage(y, p).lower() or w[::-1] in apage(y, p), True)
packet('2019-03-05_minutes', 92, 'downside protection with the minimum annual service charge payments'); packet('2019-03-05_minutes', 95, "that's the minimum that we would collect")
packet('2019-03-05_minutes', 95, 'on file with the clerks'); packet('2019-03-05_minutes', 106, 'remove that risk to the township'); packet('2022-11-01_minutes', 135, '2 percent annual fee')
packet('2022-02-15_resolution', 11, 'No. 58-22'); packet('2022-02-15_resolution', 13, 'Cantor Fitzgerald Income Trust')
uf = lambda y: q("select distinct source_file from pages where source_file like ?", f'undated_financial_{y}_Adopted_User_Friendly%')[0][0]
quote(uf(2024), 7, '$1,043,060.83'); quote(uf(2025), 7, '$1,277,414.28')
check('land tax credit law', 'credit for the amount, without interest, of the real estate taxes on land paid by it in the last four preceding quarterly installments' in law('N.J.S.A. 40A:20-12'), True)
check('owner audit law', 'within 90 days after the close of its fiscal year' in law('N.J.S.A. 40A:20-9'), True)

# UU. 119 Chestnut Street
R25, R26 = '2025-12-02_resolution', '2026-11-05_resolution'
save('rescue_building_timeline.csv', ['date', 'item', 'what', 'amount', 'source', 'page'], [
    ('2024-11-07', 'RES 323-24', 'Architect Dassa-Haines, municipal chambers and emergency building', 38000.00, 'resolution packet', 11),
    ('2025-10-07', 'RES 265-25', 'Architect Dassa-Haines, fire headquarters (agenda said $25,000)', 19750.00, 'resolution packet', 13),
    ('2025-11-17', 'RES 330-25', 'Fire and ambulance salary money moved to spending', 300000.00, 'resolution packet', 37),
    ('2025-12-02', 'RES 343-25', 'Murray Contracting through a purchasing co-op', 242231.72, 'resolution packet', '16-17'),
    ('2026-03-03', 'RES 54-26', 'Architect Dassa-Haines, 119 Chestnut Street', 10900.00, 'resolution packet', 20),
    ('2026-05-05', 'RES 107-26', 'Change order on RES 54-26; on the agenda, not in the posted resolutions', 16800.00, 'agenda', 3),
    ('2026-05-19', 'RES 122-26', 'RES 54-26 rescinded', '', 'resolution packet', 2),
    ('2026-05-19', 'RES 123-26', 'Architect Dassa-Haines re-awarded', 27700.00, 'resolution packet', 3),
    ('2026-05-19', 'RES 131-26', '2024 architect contract extended back to November 7, 2025', '', 'resolution packet', 14),
    ('2026-06-04', 'RES 146-26', 'Franzone Consulting, construction closeout; plus $175 an hour', 2975.00, 'resolution packet', 16),
    ('2026-07-08', 'letter', 'Township disputes charges', 82746.61, '2026-11-05 resolution packet', 35),
    ('2026-11-05', 'RES 322-26', 'Settlement: amount to be paid (agenda: "Total refund: $82,746.61")', 159485.11, 'resolution packet', 35)])
check('Murray arithmetic', (round(242231.72 - 82746.61, 2), round(100 * 82746.61 / 242231.72), 10900 + 16800), (159485.11, 34, 27700))
check('architect contracts', 38000 + 19750 + 6750 + 27700 + 28750, 120950)
check('RES 343-25 vote', sorted(v for v, in q("select vote from votes where measure_id='RES 343-25' and meeting_date='2025-12-02'")), ['AYE'] * 5)
check('Murray not paid', q("select count(*) from payments where upper(vendor) like 'MURRAY%' or upper(vendor) like '%MURRAY CON%' or upper(vendor) like '%MURRAY PAV%'")[0][0], 0)
for d, p, w in ((R25, 16, '23/24-38'), (R25, 16, 'consistent with pricing under ESCNJ Contract No.23/24-28'), (R25, 17, '$242,231.72'), ('2025-11-17_resolution', 37, '$300,000.00'), ('2026-03-03_resolution', 20, '$10,900.00'), ('2026-05-05_agenda', 3, 'Total: $16,800.00'),
                ('2026-05-19_resolution', 3, '$27,700.00'), ('2026-06-04_resolution', 16, 'construction closeout resolution'), (R26, 35, 'by correspondence dated July 8, 2026'), (R26, 35, 'the Township will pay $159,485.11 in full and final settlement'), ('2026-11-05_agenda', 5, 'Total refund: $82,746.61')): packet(d, p, w)

# VV. storm reserve. Columns: leftover budget money in, what the snow lines had left, other money in, spent, balance
STORM = [(2017, 0, '', 0, 0, 493825.62), (2018, 550000, 49109.28, 0, 0, 1043825.62), (2019, 0, '', 0, 0, 1043825.62), (2020, 580000, 38646.64, 1132440.09, 1771923.65, 984342.06), (2021, 1450000, 1497750.05, 14061, 608888.98, 1839514.08),
         (2022, 0, '', 250000, 234178.88, 1855335.20), (2023, 200000, 68218.73, 0, 249841.99, 1805493.21), (2024, 0, '', 0, 86845, 1718648.21), (2025, 300000, 36607.58, 0, 915, 2017733.21)]
save('storm_reserve.csv', ['year', 'leftover_budget_money_in', 'left_in_snow_lines', 'federal_money_in', 'spent', 'year_end_balance'], STORM)
for a, b in zip(STORM, STORM[1:]): check(f'storm reserve {b[0]} adds up', round(a[5] + b[1] + b[3] - b[4], 2), b[5])
check('storm totals', (sum(s[1] for s in STORM), round(sum(s[4] for s in STORM), 2)), (3080000, 2952593.50))
check('storm money not from snow lines', round(sum(s[1] - s[2] for s in STORM if s[1] and s[0] != 2021) + 1400000, 2), 2837417.77)
for y, p, w in ((2018, 99, '550,000.00'), (2018, 97, '26,891.11'), (2020, 104, '580,000.00'), (2020, 102, '22,500.00'), (2020, 93, '181,554.70'), (2020, 107, '1,132,440.09'), (2020, 108, '1,590,368.95'), (2021, 105, '1,450,000.00'), (2021, 93, '14,061.00'), (2021, 94, '336,328.42'),
                (2021, 109, '272,560.56'), (2022, 91, '250,000.00'), (2022, 107, '234,178.88'), (2023, 101, '200,000.00'), (2023, 99, '30,845.73'), (2023, 104, '249,841.99'), (2024, 106, '86,845.00'), (2025, 99, '300,000.00'), (2025, 97, '30,957.58'), (2025, 31, '2,017,733.21')):
    check(f'{y} audit p.{p} {w}', w in apage(y, p), True)
check('storm reserve law', [w in law('N.J.S.A. 40A:4-62.1') for w in ('budgeted annually for storm recovery', 'passage of a resolution of the governing body')], [True, True])
packet('2009-05-19_minutes', 7, 'Snow Removal Reserve')
hits = [(f, p) for f, p, t in q("select source_file,page_number,text from pages where source_file>='2014' and source_file<'2027' and (source_file like '%_resolution%' or source_file like '%_agenda%') and text like '%storm%'") if re.search(r'storm (recovery )?(reserve|trust|fund\b)|reserve for storm', flat(t), re.I)]
check('no resolution or agenda names a storm reserve', hits, [])

# WW. five reserves, and leftover budget money moved to savings
RES5 = {'Pending tax appeals': [(11, '3,500,000.00'), (13, '7,200,983.59')], 'Capital improvement fund': [(103, '774,757.00'), (35, '5,922,451.00')], 'Storm recovery': [(31, ''), (31, '2,017,733.21')], 'Economic development project': [(35, '328,000.00'), (35, '1,227,977.72')], 'Paving': [(35, '20,900.00'), (35, '605,995.12')]}
BAL = {'Pending tax appeals': (3500000, 4509000, 6487522.57, 6833006.51, 6414024.52, 6402251.42, 6730680.29, 6730680.29, 6750325.83, 7200983.59), 'Capital improvement fund': (774757, 895241, 995241, 2456766, 3080441, 3133612, 3237296, 3858446, 5037451, 5922451),
       'Storm recovery': (493825.62,) + tuple(s[5] for s in STORM), 'Economic development project': (328000, 403150, 553150, 580350, 661845, 920694.97, 1110477.72, 1110477.72, 1227977.72, 1227977.72), 'Paving': (20900, 21697.32, 96153.34, 196153.34, 205995.12, 305995.12, 405995.12, 605995.12, 605995.12, 605995.12)}
save('reserve_balances.csv', ['account'] + [f'end_{y}' for y in range(2016, 2026)], [(k, *v) for k, v in BAL.items()] + [('Total', *(round(sum(v[i] for v in BAL.values()), 2) for i in range(10)))])
check('five accounts', [round(sum(v[i] for v in BAL.values()), 2) for i in (0, 3, 9)], [5117482.62, 11110101.47, 16975140.64])
for k, ((a, x), (b, z)) in RES5.items(): check(k + ' on audit pages', (x in apage(2016, a), z in apage(2025, b)), (True, True))
PAIDOUT = {2017: (84, 16287.33), 2018: (88, 78477.43), 2019: (91, 4516.06), 2020: (93, 72247.99), 2021: (94, 11773.10), 2022: (92, 21571.13), 2024: (90, 90354.46), 2025: (90, 49342.24)}
check('tax appeal payments', (round(sum(v for _, v in PAIDOUT.values()), 2), [f'{v:,.2f}' in apage(y, p) for y, (p, v) in PAIDOUT.items()]), (344569.74, [True] * 8))
SAVED = [(2018, 99, 0, 600000, 550000, 239000, 0), (2019, 102, 1375000, 256000, 0, 0, 0), (2020, 104, 500000, 0, 580000, 0, 0), (2021, 105, 280000, 557000, 1450000, 101000, 60000), (2022, 103, 1500000, 0, 0, 0, 0), (2023, 101, 1709000, 500000, 200000, 0, 0), (2024, 100, 1890000, 0, 0, 0, 0), (2025, 99, 2000000, 400000, 300000, 240000, 60000)]
save('leftover_money_to_savings.csv', ['year', 'audit_page', 'capital_improvement_fund', 'sick_and_vacation', 'storm', 'self_insurance', 'unemployment'], SAVED)
check('leftover money', (sum(r[2] for r in SAVED), sum(sum(r[3:]) for r in SAVED)), (9254000, 6093000))
for r in SAVED:
    for v in r[2:]:
        if v: check(f'{r[0]} audit p.{r[1]} {v}', f'{v:,}.00' in apage(r[0], r[1]), True)
packet('2020-06-04_minutes', 34, "a few million dollars, but they're there for particular reasons"); packet('2020-06-04_minutes', 35, 'Not at this time'); packet('2020-06-04_minutes', 35, 'under guidance from the state')

# XX. Public Safety's year-end transfers
SHIFT = [('2018-11-07', 'RES 252-18', 14, 200000), ('2018-12-04', 'RES 306-18', 52, 300000), ('2019-12-03', 'RES 305-19', 5, 100000), ('2019-12-17', 'RES 341-19', 21, 125000), ('2021-12-21', 'RES 365-21', 3, 197000), ('2022-12-20', 'RES 366-22', 2, 140000), ('2023-01-03', 'RES 6-23', 9, 60000),
         ('2023-12-19', 'RES 328-23', 16, 200000), ('2023-12-19', 'RES 333-23', 22, 220000), ('2024-12-17', 'RES 365-24', 3, 537156.46), ('2025-11-17', 'RES 330-25', 37, 300000), ('2025-12-02', 'RES 352-25', 27, 220000)]
save('public_safety_shifts.csv', ['date', 'item', 'resolution_page', 'amount'], [(d, m, p, a) for d, m, p, a in SHIFT])
check('Public Safety shifts', round(sum(s[3] for s in SHIFT), 2), 2599156.46)
for d, m, p, a in SHIFT:
    packet(d + '_resolution', p, f'{a:,.2f}'); check(m + ' sponsor', q('select distinct sponsor from agenda_items where measure_id=? and meeting_date=?', m, d), [('PETRACCO',)])
check('spring 2025 orders', (paid("po_number in ('24-04118','24-04121')"), paid("po_number='24-04120'")), (404924.49, 90182.22))
named = [f for f, t in q("select source_file,text from pages where source_file>='2016' and source_file<'2027' and (source_file like '%_agenda%' or source_file like '%_resolution%' or source_file like '%_minutes%') and (text like '%techtr%' or text like '%mobile tech%' or text like '%casciano%')") if re.search(r'mobile\s+tech(tr|\b(?!nolog))|casciano', t, re.I)]
check('two vendors never named', named, [])

# YY. agendas against votes
MIS = [('2024-12-17', 'RES 365-24', 'Public Safety transfer', '$197,156.46', 4, '$537,156.46', 3), ('2026-11-05', 'RES 322-26', 'rescue squad building settlement', 'refund: $82,746.61', 5, '$159,485.11', 35), ('2026-06-04', 'RES 147-26', 'internet service (agenda says per month; resolution per year)', '$16,973.76 per month', 4, '$84,868.80', 17),
       ('2023-10-03', 'RES 223-23', 'tax refund', '$12,914.34', 3, '$490.29', 5), ('2026-05-19', 'RES 121-26', 'tax refunds', '$7,348.57', 3, '$13,030.26', 1), ('2025-10-07', 'RES 265-25', 'architect', '$25,000.00', 4, '$19,750.00', 13), ('2026-10-06', 'RES 273-26', 'payroll help', '$4,500.00', 2, '$6,000', 18), ('2025-12-16', 'RES 363-25', 'Parks transfer', '$85,000.00', 3, '$89,000.00', 19)]
save('agenda_mismatches.csv', ['date', 'item', 'subject', 'agenda_said', 'agenda_page', 'approved', 'resolution_page'], MIS)
for d, m, s, a, ap, r, rp in MIS: packet(d + '_agenda', ap, a); packet(d + '_resolution', rp, r)
check('internet service is yearly', round(84868.80 / 16973.76, 6), 5.0)

# smaller items
check('fireworks', [paid('po_number=?', p) for p in ('25-01934', '26-01849', '26-02942')], [24200.0, 40000.0, 2600.0])
packet('2026-07-07_minutes', 12, 'right before they were about to leave with the fireworks'); packet('2026-09-15_resolution', 28, '$2,600.00')
check('IPS 2026 orders', paid("po_number in ('26-00076','26-01628','26-02794') and upper(vendor) like '%IPS%'"), 35687.77)
packet('2026-07-07_resolution', 10, '$35,000.00'); packet('2026-07-21_resolution', 1, 'allowable uses, compliance and procedural issues')
check('late approvals', [days(a, b) for a, b in (('2017-01-01', '2017-10-03'), ('2021-01-01', '2021-11-30'), ('2021-01-01', '2021-09-21'), ('2024-02-07', '2024-08-20'))], [275, 333, 263, 195])

# ---------- twelfth review: HOUSING_SEWER_AND_TRUST_FUNDS.md ----------
# ZZ. housing fund. Columns: year, taken in, spent (all administration), year-end balance, all from the Township's own yearly fund reports
HOUSE = [(2020, 265777.80, 11482.43, 886926.91), (2021, 48399.44, 26386.22, 908940.13), (2022, 57899.96, 11409.51, 955430.58), (2023, 72846.74, 3563.00, 1024714.32), (2024, 54144.97, 16890.04, 1061969.25), (2025, 218633.44, 28939.96, 1251662.73)]
save('housing_trust_fund.csv', ['year', 'taken_in', 'payments_in_lieu', 'spent_on_administration', 'spent_on_housing', 'spent_on_affordability_assistance', 'year_end_balance'], [(y, a, 200000.00 if y == 2020 else 0.0, b, 0.0, 0.0, e) for y, a, b, e in HOUSE])
fund = lambda y: page(q('select distinct source_file from pages where source_file like ?', f'undated_financial_{y}_Trust_Fund_Monitoring%')[0][0], 1)
bal = 632631.54
for y, a, b, e in HOUSE:
    check(f'housing fund {y} adds up', round(bal + a - b, 2), e); bal = e
    t = fund(y)
    check(f'housing fund report {y}', [w in t for w in (f'${a:,.2f}', f'${b:,.2f}', f'${e:,.2f}', 'Housing Activity $0.00 $0.00 $0.00', 'Affordability Assistance $0.00 $0.00 $0.00', 'Payments in Lieu of Construction ' + ('$0.00 $200,000.00 $200,000.00' if y == 2020 else '$200,000.00 $0.00 $200,000.00'))], [True] * 6)
check('housing fund since inception', ['$1,482,699.14' in fund(2025), '$231,036.41' in fund(2025), round(1482699.14 - 231036.41, 2), '$1,079,174.03' in fund(2021)], [True, True, 1251662.73, True])
check('no year after 2020 could hold $250,000', max(a for y, a, b, e in HOUSE if y > 2020) < 250000, True)
check('older than four years, no commitment found', round(1079174.03 - 231036.41 - 565000, 2), 283137.62)
check('administration share', round(100 * 231036.41 / (1193303.96 + 89395.18)), 18)
save('housing_unit_payments.csv', ['project', 'zoning_board_date', 'page', 'apartments_dropped', 'payment_due', 'payments_in_lieu_shown_in_fund_through_2025'], [('551 Centre Street', '2020-06-15', 1, 4, 200000, 200000), ('434-438 Centre Street', '2020-10-19', 1, 5, 250000, 0)])
for d, p, w in (('2020-06-04_minutes', 50, 'The total contribution that has to be made to the trust fund is $450,000'), ('2020-06-04_minutes', 50, 'will be used for rehabilitation for qualifying households in Nutley'), ('2020-06-16_minutes', 42, 'help qualifying households do certain qualifying repairs'), ('2020-06-16_minutes', 42, 'very, very shortly'),
                ('2020-06-15_other_board_Zoning', 1, '($50,000 for each of the four proposed units)'), ('2020-10-19_other_board_Zoning', 1, 'totaling $250,000'), ('2020-10-19_other_board_Zoning', 1, 'The motion was passed by a vote of 7-0'), ('2017-03-20_other_board_Zoning', 1, 'Frank Oliver, Summit Properties, LLC'), ('2008-05-20_minutes', 19, 'my husband, Frank Oliver'),
                ('2012-01-17_minutes', 129, 'married to Frank Oliver'), ('2019-02-05_minutes', 35, 'one million dollars'), ('2021-03-16_resolution', 26, '64-21'), ('2024-04-16_resolution', 10, '$500,000.00 from its Affordable Housing Trust Fund'), ('2025-05-06_minutes', 84, "we're exempt")): packet(d, p, w)
check('Cocchiola last vote', q("select max(meeting_date) from votes where commissioner='COCCHIOLA'")[0][0], '2012-01-25')
check('builder settlement', ([f'{v:,}.00' in apage(y, p) for y, p, v in ((2019, 90, 300000), (2020, 92, 250000), (2021, 93, 250000), (2022, 91, 200000))], 300000 + 250000 + 250000 + 200000), ([True] * 4, 1000000))
check('no minutes for April 16, 2024', q("select count(*) from pages where source_file like '2024-04-16%minutes%'")[0][0], 0)
quote('2025-03-04_ordinance_BOC_Ord_3578_-_Adopt_f95175.pdf', 8, 'No more than 20% of all revenues collected from development fees may be expended on administration')

# AAA. the sewer shift
LEVY = {2023: 42043801.46, 2024: 42828417.20, 2025: 43876408.12, 2026: 47024396.68}
SEWER = {2023: 0, 2024: 1745072.51, 2025: round(6056947.43 + 233936.75 + 86486.01, 2)}
save('sewer_shift.csv', ['year', 'municipal_tax_levy', 'new_sewer_charges_collected', 'cost_moved_out_of_tax_budget'], [(y, v, SEWER.get(y, ''), {2024: 2673760 + 185914, 2025: 2202589 + 181461}.get(y, '')) for y, v in LEVY.items()])
for y in LEVY: check(f'{y} levy', LEVY[y] in {a for a, in q("select amount from budget_levy where budget_year=? and stage='adopted'", y)}, True)
check('sewer sums', (SEWER[2025], round(LEVY[2025] + SEWER[2025], 2), round(LEVY[2025] + SEWER[2025] - LEVY[2023], 2), round(100 * (LEVY[2025] + SEWER[2025] - LEVY[2023]) / LEVY[2023], 1)), (6377370.19, 50253778.31, 8209976.85, 19.5))
check('levy changes', (round(LEVY[2025] - LEVY[2023], 2), round(LEVY[2026] - LEVY[2025], 2), round(100 * (LEVY[2026] - LEVY[2025]) / LEVY[2025], 1), 2673760 + 185914 + 2202589 + 181461), (1832606.66, 3147988.56, 7.2, 5243724))
for y, p, w in ((2024, 43, '1,745,072.51'), (2025, 40, '6,056,947.43'), (2025, 40, '233,936.75'), (2025, 40, '86,486.01')): check(f'{y} audit p.{p} {w}', w in apage(y, p), True)
for f, p, w in (('undated_financial_2024_Municipal_Budget_Presentation', 4, '2,673,760'), ('undated_financial_2024_Municipal_Budget_Presentation', 4, '185,914'), ('undated_financial_2024_Municipal_Budget_Presentation', 4, '185,914'), ('undated_financial_2025_Adopted_Municipal_Budget_Presentation', 4, '2,202,589'), ('undated_financial_2025_Adopted_Municipal_Budget_Presentation', 4, '181,461'),
                ('undated_financial_2026_Adopted_Municipal_Budget_Presentation', 16, 'has zero impact on your tax levy'), ('undated_financial_2026_Adopted_Municipal_Budget_Presentation', 16, 'absorbed in the municipal budget without increasing the cost to taxpayers'), ('undated_financial_2026_Adopted_Municipal_Budget_Presentation', 9, 'Municipal & School W/S Usage 500,000'), ('undated_financial_2026_Adopted_Municipal_Budget_Presentation', 5, 'discontinued its $300,000 crossing guard contribution'),
                ('2025-09-16_minutes', 50, 'the taxes did not go down'), ('2025-01-21_minutes', 41, "we don't have an answer yet"), ('2024-10-01_minutes', 36, 'are subsidizing the use elsewhere'), ('2025-03-04_minutes', 21, 'avoids the deficit')): packet(f, p, w)

# BBB. rates proposed December 1, 2026
RATES = [('Water minimum, first 500 cubic feet', 22.97, 35.00), ('Sewer base charge, 1 to 4 homes', 30.00, 45.00), ('Water above the minimum, per 1,000 cubic feet', 45.94, 45.94), ('Sewer use, 1 to 4 homes, per 100 cubic feet', 5.30, 5.30)]
save('december_2026_rates.csv', ['charge', 'now', 'proposed', 'percent_change'], [(n, a, b, round(100 * (b - a) / a)) for n, a, b in RATES])
now, new = RATES[0][1] + RATES[1][1], RATES[0][2] + RATES[1][2]
check('minimum bill', (round(now, 2), new, round(new - now, 2), round(4 * (new - now), 2), round(100 * (new - now) / now), round(100 * (new - now) / (now + 5.76 + 10.50))), (52.97, 80.0, 27.03, 108.12, 51, 39))
W, S, OLD = '2026-12-01_ordinance_BOC_Ord_3634_-_Intro_58affd.pdf', '2026-12-01_ordinance_BOC_Ord_3635_-_Intro_438507.pdf', '2024-06-18_ordinance_BOC_Ord_3552_Adopt_59fb56.pdf'
quote(W, 2, '($35.00) minimum'); quote(OLD, 2, '($22.97) minimum')
check('sewer tiers', [any(w in page(f, p) for p in range(1, 5)) for f, w in ((S, '45.00'), (S, '5.30'), ('2025-05-06_ordinance_BOC_Ord_3581_-_Adopt_c69de0.pdf', '30.00'), ('2025-05-06_ordinance_BOC_Ord_3581_-_Adopt_c69de0.pdf', '10.50'))], [True] * 4)
check('no December 15 minutes', q("select count(*) from pages where source_file like '2026-12-15%minutes%'")[0][0], 0)

# CCC. the 2025 tax limit
B24, B25, B26 = 'undated_financial_2024_Adopted_Municipal_Budget_c1bd9d.pdf', 'undated_financial_2025_Adopted_Municipal_Budget_b4cf49.pdf', 'undated_financial_2026_Adopted_Municipal_Budget_7efcce.pdf'
for f, p, w in ((B25, 18, '1,862,161'), (B25, 18, '43,876,408.12'), (B25, 33, '206,936.72'), (B25, 33, '690,589.28'), (B25, 33, '876,501.98'), (B25, 71, '2,170,000.00'), (B25, 71, '307,839.00'), (B24, 26, '946,668'), (B25, 19, '1,634,438'), (B26, 11, '1,634,438'), (B26, 64, '50,000.00')): quote(f, p, w)
check('building fund', (2170000 - 307839, round(206936.72 + 690589.28 + 876501.98, 2), 639974 + 390306 + 687770), (1862161, 1774027.98, 1718050))
check('levy without the add-on', round(LEVY[2025] - (42070401.33 + 946668), 2), 859338.79)
packet('2025-05-06_minutes', 44, "didn't affect taxes"); packet('2025-05-06_minutes', 59, "every year, you've been in compliance")

# DDD. police forfeiture fund. Columns: year, in, out, year-end balance, Justice Department payments (federal fiscal year; hand-entered from its reports)
COPS = [(2021, 9941.35, 7051.36, 191427.03, 6080), (2022, 111195.63, 13365.00, 289257.66, 74521), (2023, round(348619.04 + 4957.96, 2), 16120.09, 626714.57, 328258), (2024, round(25418.74 + 146301.32, 2), 32339.33, 766095.30, 173907), (2025, round(306632.67 + 180.51 + 15382.50, 2), 96473.08, 991817.90, 254974)]
save('police_forfeiture_fund.csv', ['year', 'money_in', 'money_out', 'year_end_balance', 'justice_department_paid_federal_fiscal_year'], COPS)
for a, b in zip(COPS, COPS[1:]): check(f'police fund {b[0]} adds up', round(a[3] + b[1] - b[2], 2), b[3])
check('police fund sums', (sum(c[4] for c in COPS[1:]), round(sum(c[2] for c in COPS[1:4]), 2)), (831660, 61824.42))
for y, p, w in ((2021, 34, '191,427.03'), (2022, 34, '289,257.66'), (2022, 106, '111,195.63'), (2023, 31, '626,714.57'), (2023, 89, '348,619.04'), (2024, 32, '766,095.30'), (2024, 106, '32,339.33'), (2025, 31, '991,817.90'), (2025, 105, '96,473.08')): check(f'{y} audit p.{p} {w}', w in apage(y, p), True)
# these four pages were scanned sideways and their text is stored backwards, so both are searched for reversed
check('federal schedule pages', ['SDRAWA LAREDEF' in apage(y, p) for y, p in ((2022, 147), (2023, 144), (2024, 147), (2025, 145))], [True] * 4)
check('first federal schedule', ['Equitable'[::-1] in apage(y, p) for y, p in ((2022, 147), (2023, 144), (2024, 147), (2025, 145))], [False, False, False, True])
check('2025 federal amount', '244,937.75'[::-1] in apage(2025, 145), True)
check('Justice Department payment', paid("po_number='24-03422'"), 14648.28)

# smaller items
HAZ = [(2016, 224318.38, 75933.55, 1013422.33), (2017, 202517.47, 44725.29, 1171214.51), (2018, 129029.70, 103653.68, 1196590.53), (2019, 270535.78, 60110.61, 1407015.70), (2020, 199848.08, 262794.70, 1344069.08), (2021, 208738.18, 52602.46, 1500204.80), (2022, 190180.92, 64664.60, 1625721.12), (2023, 208731.92, 82089.14, 1752363.90), (2024, 189784.06, 370751.17, 1571396.79), (2025, 34926.72, 183950.02, 1422373.49)]
save('hazmat_fund.csv', ['year', 'money_in', 'money_out', 'year_end_balance'], HAZ)
for a, b in zip(HAZ, HAZ[1:]): check(f'hazmat fund {b[0]} adds up', round(a[3] + b[1] - b[2], 2), b[3])
check('hazmat 2025 on audit pages', ('1,422,373.49' in apage(2025, 31), '34,926.72' in apage(2025, 105)), (True, True)); packet('2026-09-01_resolution', 10, 'compensate the Township of Nutley at an amount of $157,500')
quote(B25, 15, '590,000.74')

# ---------- thirteenth review: PARK_LAND_AND_EARLY_AWARDS.md ----------
# many audit tables were scanned sideways and their text is stored backwards, so each page is searched both ways
either = lambda y, p: apage(y, p) + ' ' + apage(y, p)[::-1]
# EEE. cell tower rent. Columns: year, rent received, file, page (the 2007 and 2008 figures come from the next budget)
F = 'undated_financial_'
RENT = [(2007, 36000.00, F + '2008_Adopted_Municipal_Budget_371d38.pdf', 21), (2008, 25500.00, F + '2009_Adopted_Municipal_Budget_7f0a15.pdf', 20), (2009, 18000.00, F + '2009_Audit_b42859.pdf', 14), (2010, 18000.00, F + '2010_Audit_6721c1.pdf', 14),
        (2011, 18000.00, F + '2011_Audit_dae8db.pdf', 14), (2012, 18000.00, F + '2012_Audit_c5f3f8.pdf', 15), (2013, 18000.00, F + '2013_Audit_daea24.pdf', 15), (2014, 18000.00, F + '2014_Audit_63f5a5.pdf', 15), (2015, 18000.00, F + '2015_Audit_1d28e2.pdf', 15)]
for y, amt, f, p in RENT:
    t = page(f, p); i = t.find('Cell Phone Tower Lease')
    check(f'tower rent {y}', i >= 0 and f'{amt:,.2f}' in t[i:i + 100], True)
for y, p, amt in ((2016, 15, 18000.00), (2017, 14, 18000.00), (2018, 14, 18000.00), (2019, 15, 18000.00), (2020, 16, 18000.00), (2021, 16, 18000.00), (2022, 16, 18000.00), (2023, 16, 30009.68), (2024, 17, 30909.97), (2025, 16, 31837.27)):
    t = either(y, p); i = t.find('Cell Phone Tower Lease')
    check(f'tower rent {y}', i >= 0 and f'{amt:,.2f}' in t[i:i + 100], True)
    RENT.append((y, amt, f'{y} audit', p))
save('cell_tower_rent.csv', ['year', 'rent_received', 'source', 'page'], RENT)
check('fourteen flat years', [y for y, a, *_ in RENT if a == 18000], list(range(2009, 2023)))
check('3% steps', (round(30009.68 * 1.03, 2), round(30909.97 * 1.03, 2)), (30909.97, 31837.27))
check('rent with 3% yearly raises', round(sum(18000 * 1.03 ** k for k in range(14)) - 14 * 18000), 55554)
TOWER = [('2013-05-16', 'RES 133-13', 'Says the State found the cell tower and the recycling yard at Owens Park were a diversion of park land', '2013-05-16_minutes', 18, 'the cell tower located at the same site also constitutes a diversion of park land'),
         ('2015-11-05', 'RES 318-15', 'Updates the State park land list and leaves out part of the field', '2015-11-05_minutes', 9, 'exempting and excluding the area of Owen'),
         ('2015-11-23', 'RES 339-15', 'Calls for bids to lease space on the tower', '2016-01-19_resolution', 19, '339-15 on November 23, 2015'),
         ('2016-01-19', 'RES 28A-16', 'Cancels the bid opening until further notice', '2016-01-19_resolution', 19, 'Monopole Co-Location Lease'),
         ('2016-09-20', 'RES 221-16', 'Calls for new bids for the antenna space', '2016-09-20_resolution', 2, 'Cellular Antenna Installation'),
         ('2016-11-01', 'RES 263-16', 'Moves the bid opening to November 30, 2016', '2016-11-01_resolution', 9, 'extend the bid opening date to November 30, 2016'),
         ('2017-01-17', 'RES 27-17', 'Awards the lease to Verizon Wireless for 15 years with raises of at least 3% a year', '2017-01-17_resolution', 25, 'minimal increase of at least 3% per year'),
         ('2017-08-15', 'RES 169-17', 'Calls for bids again, seven months after the Verizon award', '2017-08-15_resolution', 2, 'Cellular Antenna Installation'),
         ('2017-10-17', 'RES 234-17', 'Moves the bid opening to November 30, 2017', '2017-10-17_resolution', 8, 'extend the bid opening date to November 30, 2017'),
         ('2017-11-21', 'RES 256-17', 'Moves the bid opening to February 14, 2018', '2017-11-21_resolution', 10, 'extend the bid opening date to February 14, 2018'),
         ('2018-01-16', 'RES 12-18', 'Cancels the Verizon award by mutual agreement', '2018-01-16_resolution', 16, 'due to the terms and conditions of the contract being non-resolved'),
         ('2018-01-16', 'RES 13-18', 'Cancels the February bid opening', '2018-01-16_resolution', 17, 'Cellular Antenna Installation')]
save('cell_tower_timeline.csv', ['date', 'measure', 'what_it_did', 'source_date_and_type', 'page'], [r[:5] for r in TOWER])
for d, m, w, f, p, words in TOWER: packet(f, p, words)
for d, p, w in (('2013-05-16_minutes', 18, 'both must be removed or relocated'), ('2013-05-16_minutes', 18, 'cannot be made until the above noted issues are resolved'), ('2015-11-05_minutes', 9, 'and not for public recreation and conservation purposes'), ('2017-01-17_resolution', 25, 'Block 9701 Lot 4')): packet(d, p, w)
check('no tower item on an agenda after February 2018', q("select count(*) from agenda_items where meeting_date>'2018-02-28' and (description like '%monopole%' or description like '%cell tower%' or description like '%cell phone tower%' or description like '%co-location lease%')")[0][0], 0)

# FFF. the Owens turf job
OWENS = [('2023-02-21', 'Board votes to apply for the two State grants', 'RES 54-23 and 55-23'), ('2023-09-19', 'Turf contract awarded through the Bergen County co-op, $1,001,196.86', 'RES 208-23'), ('2023-11-21', 'Ordinance to appropriate $1,028,755 introduced', 'ORD 3535'),
         ('2023-12-19', 'Ordinance adopted. Tucci says the project is completed', 'ORD 3535'), ('2024-01-02', 'Bill list pays $1,001,195.94', 'order 23-03411'), ('2025-10-07', 'Board authorizes signing the grant agreement with the State', 'RES 253-25'), ('2025-12-31', 'Audit still shows the full grant as owed to the Township', '2025 audit p.111')]
save('owens_turf_timeline.csv', ['date', 'event', 'record'], OWENS)
for d, p, w in (('2023-09-19_resolution', 29, '1,001,196.86'), ('2023-12-19_minutes', 22, 'the project is, in fact, completed'), ('2023-12-19_minutes', 22, 'an ordinance accepting grant monies'), ('2025-10-07_resolution', 9, 'Monsignor Owens Park'), ('2023-09-05_agenda', 4, 'resurfacing the artificial turf at Owens Field')): packet(d, p, w)
check('Owens turf payment', q("select meeting_date,amount from payments where po_number='23-03411'"), [('2024-01-02', 1001195.94)])
check('no vote on RES 183-23', q("select count(*) from votes where measure_id='RES 183-23'")[0][0], 0)
check('RES 208-23 votes', sorted(q("select distinct commissioner,vote from votes where meeting_date='2023-09-19' and measure_id='RES 208-23'")), [(n, 'AYE') for n in ('EVANS', 'KELLY', 'PETRACCO', 'SCARPELLI', 'TUCCI')])
# columns: year, opening, added, received, year-end balance, audit page
GREEN = [(2016, 248750, 84410, 183160, 150000, 103), (2017, 150000, 262586, 0, 412586, 105), (2018, 412586, 0, 0, 412586, 109), (2019, 412586, 0, 0, 412586, 112), (2020, 412586, 548370, 0, 960956, 114), (2021, 960956, 0, 0, 960956, 115), (2022, 960956, 0, 0, 960956, 113), (2023, 960956, 1028755, 0, 1989711, 110), (2024, 1989711, 0, 548370, 1441341, 112), (2025, 1441341, 0, 0, 1441341, 111)]
save('green_acres_grants_owed.csv', ['year', 'start_of_year', 'added', 'net_reduction', 'year_end', 'audit_page'], GREEN)
for y, a, b, c, e, p in GREEN:
    check(f'Green Acres {y} adds up', a + b - c, e); check(f'Green Acres {y} on p.{p}', f'{e:,}.00' in either(y, p), True)
check('what makes up the 2025 balance', 1028755 + 150000 + 262586, 1441341)
check('turf spending charged in 2024', '1,001,630.94' in either(2024, 117), True)
for w in ('Grants Receivable Canceled', '87,529.00', '117,674.50'): check(f'2025 audit p.36 {w}', w in either(2025, 36), True)
check('auditors on old grants', ('older grants receivable balances' in apage(2017, 155), 'pursue the Department of Environmental Protection grants and loans' in apage(2025, 163)), (True, True))

# GGG. contracts awarded before the Board voted the money for them
EARLY = [('Harrison Street, section 1', 'RES 177-16', '2016-06-21', 366728.60, 'ORD 3340', 245000.00, '2016-07-05', 'grant ordinance'), ('DeMuro Park', 'RES 209-20', '2020-10-06', 669350.00, 'ORD 3458', 731160.00, '2020-11-05', 'bond ordinance, so the exception may apply'),
         ('Vreeland Avenue', 'RES 202-23', '2023-09-05', 505856.14, 'ORD 3528', 532772.00, '2023-10-03', 'grant ordinance'), ('Owens turf', 'RES 208-23', '2023-09-19', 1001196.86, 'ORD 3535', 1028755.00, '2023-12-19', 'grant ordinance'), ('Glotzbach softball field', 'RES 159-25', '2025-06-17', 848981.00, 'RES 166-25', 1211000.00, '2025-07-01', 'grant added to the budget'), ('Glotzbach softball lights', 'RES 158-25', '2025-06-17', 355000.00, 'RES 166-25', 1211000.00, '2025-07-01', 'grant added to the budget'), ('Commission chambers', 'RES 389-25', '2025-12-31', 802000.00, 'ORD 3605', 302000.00, '2026-02-03', 'capital improvement fund')]
save('awards_before_ordinance.csv', ['job', 'award', 'award_date', 'contract', 'measure_that_voted_the_money', 'amount_voted', 'date_voted', 'days_early', 'kind'],
     [(j, a, d, c, o, oa, od, (dt.date.fromisoformat(od) - dt.date.fromisoformat(d)).days, k) for j, a, d, c, o, oa, od, k in EARLY])
check('days early', [(dt.date.fromisoformat(r[6]) - dt.date.fromisoformat(r[2])).days for r in EARLY], [14, 30, 28, 91, 14, 14, 34])
check('early awards, not counting bonds or Owens', round(sum(r[3] for r in EARLY if 'bond' not in r[7] and r[0] != 'Owens turf'), 2), 2878565.74)
for j, a, d, c, o, oa, od, k in EARLY:
    packet(d + '_resolution', {'RES 177-16': 18, 'RES 209-20': 14, 'RES 202-23': 25, 'RES 208-23': 29, 'RES 159-25': 16, 'RES 158-25': 15, 'RES 389-25': 4}[a], f'{c:,.2f}')
    check(f'{o} on the later agenda', q('select count(*)>0 from agenda_items where measure_id=? and meeting_date=?', o, od)[0][0], 1)
for d, p, w in (('2016-06-21_resolution', 18, 'funds are available from Ordinance #3340'), ('2025-03-18_resolution', 12, 'subject to the availability and appropriation of sufficient funds'), ('2026-03-03_resolution', 22, 'Ordinance No. 3609'), ('2025-07-01_resolution', 3, '1,211,000.00'),
                ('2025-06-17_resolution', 16, 'improvements for Monsignor Owens Field'), ('2023-02-21_resolution', 1, 'make application for such a loan'), ('2023-04-04_minutes', 29, 'The Mayor is hereby authorized to execute an agreement')): packet(d, p, w)
packet('2023-09-05_resolution', 25, 'have been certified by the Chief Financial Officer')

# ---------- fourteenth review: OVERLAP_MAP.md ----------
# III and JJJ. road contracts awarded after sealed bids, 2016 to 2026
ROADS = [('2016-04-19', 'RES 105-16', 'Safe Routes to School', 'A.J.M. Contractors', 319634.00, 7), ('2016-06-21', 'RES 176-16', '2016 Various Roadway Improvements', 'A.J.M. Contractors', 733829.95, 16),
         ('2016-06-21', 'RES 177-16', 'Harrison Street, section 1', 'Cifelli & Son', 366728.60, 18), ('2016-12-06', 'RES 327-16', 'Hancox Avenue', 'Stanziale Construction', 155774.80, 33),
         ('2017-06-20', 'RES 145-17', '2017 Various Roadway Improvements', 'D&L Paving', 430759.49, 23), ('2017-08-15', 'RES 176-17', 'Harrison Street, Franklin to Bloomfield Avenue', 'D&L Paving', 273173.99, 9),
         ('2018-04-03', 'RES 97-18', 'Princeton Street, Hunt Place and Bayard Street', 'A.J.M. Contractors', 235674.30, 20), ('2018-06-19', 'RES 157-18', '2018 Various Roadway Improvements', 'D&L Paving', 247576.27, 13),
         ('2018-08-07', 'RES 178-18', 'Harrison Street, section 4', 'A.J.M. Contractors', 373186.70, 6), ('2018-10-16', 'RES 233-18', 'Nairn Place', 'A.J.M. Contractors', 143811.00, 4),
         ('2019-05-21', 'RES 143-19', 'Ernest Street', 'Cifelli & Son', 177464.50, 12), ('2019-08-06', 'RES 195-19', '2019 Roadway Improvements', 'A.J.M. Contractors', 349515.50, 6),
         ('2019-12-17', 'RES 333-19', 'Grant Avenue, section 1', 'Cifelli & Son', 376281.00, 9), ('2020-07-09', 'RES 153-20', 'Witherspoon Street', 'A.J.M. Contractors', 131329.00, 22),
         ('2020-08-18', 'RES 182-20', 'Grant Avenue, section 2', 'Granada Construction', 552507.00, 2), ('2021-07-06', 'RES 165-21', 'Washington Avenue, section 1', 'DLS Contracting', 406157.00, 10),
         ('2021-08-03', 'RES 183-21', 'Entwistle Avenue', 'Cifelli & Son', 159570.00, 4), ('2022-08-16', 'RES 220-22', 'Chestnut Street', 'DLS Contracting', 614652.50, 4),
         ('2022-08-16', 'RES 223-22', 'King Street', 'D&L Paving', 311643.01, 9), ('2023-05-16', 'RES 124-23', 'Ravine Avenue', 'Cifelli & Son', 355721.00, 11),
         ('2023-06-20', 'RES 147-23', 'Walnut Street', 'Cifelli & Son', 202899.00, 15), ('2023-09-05', 'RES 202-23', 'Vreeland Avenue', 'D&L Paving', 505856.14, 25),
         ('2023-11-21', 'RES 297-23', 'Sunset Drive', 'DLS Contracting', 168732.30, 14), ('2024-08-06', 'RES 206-24', 'Coeyman Avenue', 'D&L Paving', 512431.38, 14),
         ('2025-03-18', 'RES 72-25', 'Prospect Street intersection', 'D&L Paving', 465184.16, 12), ('2025-10-07', 'RES 268-25', 'Franklin Avenue streetscape', 'AA Berms', 253086.30, 18),
         ('2025-12-02', 'RES 344-25', 'Bloomfield Avenue', 'DLS Contracting', 518876.50, 18), ('2026-08-04', 'RES 207-26', 'San Antonio and Van Winkle Avenues', 'D&L Paving', 182289.11, 10)]
PAVERS = {'A.J.M. Contractors': r'A\.? ?[JI]\.? ?M\.? Contr', 'D&L Paving': r'D ?& ?L Pav', 'DLS Contracting': r'D\.? ?L\.? ?S\.? (Paving|Contr)', 'Cifelli & Son': r'Cifelli (and|&) Son', 'Stanziale Construction': 'Stanziale', 'Granada Construction': 'Granada', 'AA Berms': 'AA Berms'}
HOW_MANY = r'\b(two|three|four|five|six|seven|eight|nine|ten|\d+) (sealed |responsive )?(bids|bidders|contractors)\b|only (other )?(bid|company)|sole bidder|second[- ]low|next low'
for d, m, j, w, a, p in ROADS:
    t = ' '.join(flat(x) for x, in q('select text from pages where source_file like ? and page_number=?', d + '_resolution%', p))
    check(f'{m} price', f'{a:,.2f}' in t, True)
    check(f'{m} names only the winner', [k for k, v in PAVERS.items() if re.search(v, t, re.I)], [w])
    check(f'{m} gives no number of bids', re.search(HOW_MANY, t, re.I), None)
    if m != 'RES 178-18': check(f'{m} listed', q('select count(*)>0 from agenda_items where measure_id=? and meeting_date=?', m, d)[0][0], 1)
packet('2018-08-07_minutes', 32, 'AJM Contractors, 300 Kuller Road, Clifton, New Jersey, was the low bidder')   # the agenda table misses this one
for d, p, w in (('2016-04-05_resolution', 7, 'received three bids'), ('2017-05-02_resolution', 6, 'received two bids'), ('2017-10-17_resolution', 2, 'received two bids'), ('2020-10-06_resolution', 14, 'received two bids'), ('2021-05-18_resolution', 9, 'received two bids'), ('2021-02-16_resolution', 7, 'is the only bidder')): packet(d, p, w)   # awards that do say how many bid
NOTICE = {'RES 220-22': ('Cifelli & Son', '2023-04-15_news_17026.html'), 'RES 206-24': ('Cifelli & Son', '2025-04-08_news_20964.html'), 'RES 344-25': ('Cifelli & Son', '2026-05-02_news_22624.html')}
save('road_contracts.csv', ['award_date', 'measure', 'job', 'winner', 'award', 'resolution_page', 'subcontractor_named_in_township_notice', 'notice'], [r + NOTICE.get(r[1], ('', '')) for r in ROADS])
won = {k: [r for r in ROADS if r[3] == k] for k in PAVERS}
check('road jobs won', [(k, len(v), round(sum(r[4] for r in v), 2)) for k, v in won.items()], [('A.J.M. Contractors', 7, 2286980.45), ('D&L Paving', 8, 2928913.55), ('DLS Contracting', 4, 1708418.30), ('Cifelli & Son', 6, 1638664.10), ('Stanziale Construction', 1, 155774.80), ('Granada Construction', 1, 552507.00), ('AA Berms', 1, 253086.30)])
check('road total', (len(ROADS), round(sum(r[4] for r in ROADS), 2)), (28, 9524344.50))
check('AJM last win and jobs since', (max(r[0] for r in won['A.J.M. Contractors']), sum(r[0] > '2020-07-09' for r in ROADS)), ('2020-07-09', 14))
for f, words in (('2023-04-15_news_17026.html', 'DLS Contracting, and its subcontractor Cifelli & Son Inc.'), ('2023-04-27_news_17108.html', 'DLS Contracting, and its subcontractor Cifelli & Son Inc.'), ('2025-04-08_news_20964.html', 'D&L Paving Contractors and its subcontractor Cifelli & Son Inc.'), ('2026-05-02_news_22624.html', 'DLS Contracting, and its subcontractor, Cifelli & Son Inc.'), ('2026-05-02_news_22624.html', 'Bloomfield Avenue (High Street - Raymond Avenue)')): quote(f, 1, words)
check('every notice naming a subcontractor', [f for f, in q("select source_file from pages where source_file like '%news%' and text like '%subcontractor%' order by 1")], ['2023-04-15_news_17026.html', '2023-04-27_news_17108.html', '2025-04-08_news_20964.html', '2026-05-02_news_22624.html'])
TALLY = 'undated_financial_Bid_tally_-_Bloomfield_Avenue_Improvement_Project_69fd30.pdf'
BIDS = [('2014-05-28', '2013 Various Roadway Improvements (base bid)', *r) for r in (('Stanziale Construction (withdrew: calculation error)', 510416.65), ('D&L Paving', 532121.14), ('A.J.M. Contractors (won: lowest with the extra streets added)', 556090.00), ('DLS Contracting', 608544.00), ('Cifelli & Son', 657649.00), ('Reivax Contracting', 669867.00))]
BIDS += [('2025-10-29', 'Bloomfield Avenue', *r) for r in (('DLS Contracting (won)', 518876.50), ('Cifelli & Son (later the subcontractor)', 522141.80), ('Stanziale Construction', 590227.30), ('DS Meyer Enterprises', 610603.30), ('Cedar Construction', 615943.37), ('D&L Paving', 638109.14), ('A.J.M. Contractors', 652069.80), ('Zuccaro', 710979.80))]
for d, j, b, a in BIDS[:6]: check(f'2014 bid {b}', f'{a:,.2f}' in page('2014-06-17_minutes_Minutes_16998f.pdf', 86), True)
for d, j, b, a in BIDS[6:]: check(f'2025 bid {b}', f'{a:,.2f}'[:8] in page(TALLY, 1) + page(TALLY, 2), True)
save('road_bid_tables.csv', ['bids_opened', 'job', 'bidder', 'bid'], BIDS)
check('gap between first and second', (round(522141.80 - 518876.50, 2), round(100 * (522141.80 / 518876.50 - 1), 2)), (3265.30, 0.63))
quote('2014-06-17_minutes_Minutes_16998f.pdf', 15, 'when you put all the alternates in, A.J.M. becomes the lowest bidder')
check('paving firms in the gift file', q("select count(*) from campaign_contributions where upper(contributor||' '||coalesce(employer,'')) like '%PAVING%' or upper(contributor||' '||coalesce(employer,'')) like '%CIFELLI%SON%' or upper(contributor||' '||coalesce(employer,'')) like '%DLS%' or upper(contributor||' '||coalesce(employer,'')) like '%AJM%'")[0][0], 0)
check('order 25-00886', q("select meeting_date,amount from payments where po_number='25-00886'"), [('2025-07-01', 199093.5)])
check('no minutes on file for March 18, 2025', q("select count(*) from pages where source_file like '2025-03-18_minutes%'")[0][0], 0)
check('no Cifelli & Son vote in early 2025', q("select count(*) from agenda_items where meeting_date between '2025-01-01' and '2025-07-01' and description like '%Cifelli%'")[0][0], 0)
for d, p, w in (('2018-06-19_resolution', 8, '10,000.00'), ('2025-10-21_resolution', 7, 'Contract #6, District #6'), ('2026-07-07_resolution', 5, '#6D')): packet(d, p, w)
check('co-op votes for Cifelli', [m for m, in q("select distinct measure_id from agenda_items where description like '%Cifelli%Son%' and (description like '%Morris County%' or measure_id='RES 162-26') order by meeting_date")], ['RES 154-18', 'RES 267-22', 'RES 279-25', 'RES 162-26'])
for d, p, w in (('2012-06-05_minutes', 97, 'Crossroads Pavement Maintenance, LLC, 81 Franklin Avenue'), ('2014-07-15_minutes', 166, 'Cifelli & Son General Contracting, Inc., 81 Franklin Avenue'), ('2017-06-20_resolution', 1, 'received two quotes'), ('2017-06-20_resolution', 1, 'Cross Roads Pavement Maintenance, LLC, 81 Franklin Avenue')): packet(d, p, w)
check('State law on naming subcontractors', 'Subcontractors who furnish general construction work pursuant to category (5)' in flat(law('N.J.S.A. 40A:11-16')), True)

# KKK. gifts received after a May election was already decided
ELECTIONS = {'2012-05-08': 'TUCCI EVANS PETRACCO SCARPELLI', '2016-05-10': 'TUCCI EVANS PETRACCO SCARPELLI', '2020-05-12': 'TUCCI EVANS PETRACCO SCARPELLI KELLY', '2024-05-14': 'TUCCI EVANS PETRACCO SCARPELLI KELLY'}
AFTER = []
for e, who in ELECTIONS.items():
    for m in who.split():
        g = [r for r in q('select contribution_date,amount,occupation,election_year from campaign_contributions where member_key=? and contribution_date>? and contribution_date<=?', m, e, (dt.date.fromisoformat(e) + dt.timedelta(60)).isoformat())]
        if g: AFTER.append((e, m, len(g), sum(r[1] for r in g), sum(r[1] for r in g if r[2] == 'ATTORNEY'), min(r[0] for r in g), max(r[0] for r in g), g[0][3]))
save('gifts_after_elections.csv', ['election', 'member', 'entries', 'total', 'from_lawyers', 'first_gift', 'last_gift', 'filed_under_election_year'], AFTER)
check('gifts after elections', [(r[0][:4], r[1], r[2], r[3], r[4]) for r in AFTER], [('2012', 'TUCCI', 3, 6300, 0), ('2012', 'EVANS', 1, 2500, 0), ('2016', 'TUCCI', 3, 4000, 4000), ('2016', 'SCARPELLI', 13, 3600, 1075), ('2020', 'EVANS', 1, 1000, 0), ('2024', 'TUCCI', 15, 12375, 6800), ('2024', 'PETRACCO', 1, 250, 0)])
check('first gifts of the 2028 campaign', q("select min(contribution_date),max(contribution_date),count(*),sum(amount) from campaign_contributions where member_key='TUCCI' and election_year=2028"), [('2024-06-04', '2024-07-01', 15, 12375.0)])
check('the seven lawyers', q("select row_number,amount from campaign_contributions where member_key='TUCCI' and election_year=2028 and occupation='ATTORNEY' order by 1"), [(962, 300.0), (966, 1000.0), (967, 500.0), (969, 2000.0), (970, 1000.0), (971, 1000.0), (972, 1000.0)])

# LLL. campaign spending against the gifts the public can see
SPEND = q('select member_key,election_year,total_contributions,total_expenses from campaign_finance where total_expenses>0 order by 1,2')
save('campaign_spending_vs_gifts.csv', ['member', 'election_year', 'gifts_reported', 'spending_reported', 'spending_minus_gifts'], [(m, y, g, s, round(s - g, 2)) for m, y, g, s in SPEND])
T = [(y, g, s) for m, y, g, s in SPEND if m == 'TUCCI']
check('Tucci campaigns', ([y for y, *_ in T], round(sum(g for _, g, _ in T), 2), round(sum(s for *_, s in T), 2)), ([2012, 2016, 2020, 2024, 2028], 166134.09, 418733.44))
check('share of spending covered by listed gifts', round(100 * 166134.09 / 418733.44), 40)
for y, g, s in T: check(f'Tucci {y} gifts listed one by one equal the total', round(q("select sum(amount) from campaign_contributions where member_key='TUCCI' and election_year=?", y)[0][0], 2), g)

# overlap map: firms counted by independent source, matched by the patterns below and read by eye
FIRMS = [('Gaccione Pomaco', 'lawyers', 'GACCIONE POMACO'), ('Artistic Fence', 'fences', 'ARTISTIC FENCE'), ('Inglesino firms', 'lawyers', 'INGLESINO'), ("O'Toole Scrivo", 'lawyers', "O'?TOOLE SCRIVO"), ('Dassa-Haines', 'architects', 'DASSA'), ('Pennoni', 'engineers', 'PENNONI'), ('Piro Zinna', 'lawyers', 'PIRO,? ?ZINNA'),
         ('Bruno & Ferraro', 'lawyers', 'BRUNO (&|AND) FERRARO'), ('McCarter & English', 'lawyers', 'MCCARTER'), ('Nutley Park ShopRite', 'grocer', 'SHOP ?-?RITE'), ('Kozyra & Hartz', 'lawyers', 'KOZYRA'), ('All Clear Plumbing', 'plumbing', 'ALL CLEAR'), ('Antonelli Kantor Rivera', 'lawyers', 'ANTONELLI KANTOR'), ('Iacullo Martino', 'lawyers', 'IACULLO'),
         ('Neglia', 'engineers', 'NEGLIA'), ('Genova Burns', 'lawyers', 'GENOVA BURNS'), ('Delgen Press', 'printing', 'DELGEN'), ('Bowman', 'engineers', 'BOWMAN CONSULT'), ('Ricci Planning', 'planners', 'RICCI PLAN'), ('FAR Planning', 'planners', r'\bFAR PLANN'), ('Chasan Lamparello', 'lawyers', 'CHASAN'), ('Thomas Greco Publishing', 'publishing', 'GRECO PUBL'), ('C. Walter Searle Agency', 'insurance', 'WALTER SEARLE'), ('Millennium Strategies', 'grant writing', 'MILLENNIUM STRAT'), ('Advanced Mechanical', 'heating and cooling', 'ADVANCED MECH'), ('Dujets Tree', 'tree work', 'DUJETS')]
REF = os.path.join(HERE, '..', 'reference')
rd = lambda f: list(csv.DictReader(open(f, newline='')))
SOURCES = {'township_payments': [v for v, in q('select distinct vendor from payments')], 'school_payments': [r['name'] for r in rd(os.path.join(REF, 'school_board_vendors.csv'))] + [r['vendor_as_printed'] for r in rd(os.path.join(REF, 'school_board_shared_payments.csv'))],
           'campaign_gifts': [f'{a} | {b}' for a, b in q('select contributor,employer from campaign_contributions')], 'works_for_applicants': [r['firm'] for r in rd(os.path.join(REF, 'land_use_professionals.csv'))],
           'works_for_a_land_use_board': [r['firm'] + ' | ' + r['person'] for r in rd(os.path.join(REF, 'land_use_consultants.csv'))], 'sewer_commission_lists': [r['firm'] for r in rd(os.path.join(HERE, 'data', 'sewer_commission_shared_firms.csv'))],
           'on_an_officials_disclosure': [n for n, in q('select name from disclosure_items where name is not null')]}
MAP = []
for n, k, p in FIRMS:
    hit = ['yes' if any(re.search(p, (x or '').upper().replace('.', '')) for x in v) else '' for v in SOURCES.values()]
    MAP.append((n, k, hit.count('yes'), *hit))
MAP.sort(key=lambda r: (-r[2], r[0]))
save('overlap_map_firms.csv', ['firm', 'kind', 'sources', *SOURCES], MAP)
check('firms in three or more sources', [(r[0], r[2]) for r in MAP if r[2] >= 3], [('Artistic Fence', 4), ('Gaccione Pomaco', 4), ('Inglesino firms', 4), ('All Clear Plumbing', 3), ('Bruno & Ferraro', 3), ('Dassa-Haines', 3), ('Kozyra & Hartz', 3), ('McCarter & English', 3), ('Nutley Park ShopRite', 3), ("O'Toole Scrivo", 3), ('Pennoni', 3), ('Piro Zinna', 3)])

# do vendors give to the commissioner whose department pays them?
DEPT = {'KELLY': 'public_affairs', 'EVANS': 'revenue_finance', 'PETRACCO': 'public_safety', 'SCARPELLI': 'public_works', 'TUCCI': 'parks_property'}
SAME = [('Antonelli Kantor Rivera', 'ANTONELLI'), ('Bruno & Ferraro', 'BRUNOFERR'), ('Gabriele Roofing', 'GABRIELEROOF|FRANKGABRIELE'), ('Raiders booster clubs', 'RAIDERS'), ('ShopRite', 'SHOPRITE'), ('Turnout', 'TURNOUT'), ('C. Walter Searle Agency', 'SEARLE'), ('Iacullo Martino', 'IACULLO'), ('Kennedy Tile', 'KENNEDYTILE'), ("Ralph's Pizzeria", 'RALPHS'), ('Viola Brothers', 'VIOLA'), ('Dassa-Haines', 'DASSA')]
LEFT_OUT = 'PASSAICVALLEY|VERIZON|NUTLEYHIGHSCHOOL|COLDWELL'   # public bodies, a utility, a school and a national chain
G = {r[0]: r[1:] for r in q('select row_number,member_key,amount from campaign_contributions')}
firm = {}
for k, rows, pay in q("select name_key,contribution_rows,payee_names from campaign_vendor_matches where individual=0 or name_key='JIMDANDYS'"):
    if re.search(LEFT_OUT, k): continue
    f = firm.setdefault(next((n for n, p in SAME if re.search(p, k)), k), (set(), set()))
    f[0].update(int(x) for x in rows.split(',')); f[1].update(x.strip() for x in pay.split(';'))
NICE = {'ACCENT': 'Accent', 'ALLCLEARPLUMBING': 'All Clear Plumbing', 'ARTISTICFENCE': 'Artistic Fence', 'ATLANTICSCALE': 'Atlantic Scale', 'DANAAUTOMOTIVE': 'Dana Automotive', 'GACCIONEPOMACO': 'Gaccione Pomaco', 'GELTRUDE': 'Geltrude', 'JIMDANDYS': "Jim Dandy's", 'LSGCONTRACTORS': 'LSG Contractors', 'MCCARTERENGLISH': 'McCarter & English', 'MILLENNIUMSTRATEGIES': 'Millennium Strategies', 'MINITMANINDUSTRIES': 'Minitman Industries', 'NEGLIAENGINEERING': 'Neglia Engineering', 'OTOOLESCRIVO': "O'Toole Scrivo", 'PARKWAYAUTOBODY': 'Parkway Auto Body', 'RELIANCEGRAPHICS': 'Reliance Graphics', 'THOMASGRECOPUBLISHING': 'Thomas Greco Publishing'}
spent = {v.strip(): a for v, *a in q('select vendor,' + ','.join(f'sum(coalesce({c},0))' for c in DEPT.values()) + ',sum(amount) from payments group by trim(vendor)')}
ALIGN = []
for n, (rows, pay) in sorted(firm.items()):
    tot = [sum(spent[v][i] for v in pay if v in spent) for i in range(6)]
    if tot[5] < 1000: continue
    head = list(DEPT)[max(range(5), key=lambda i: tot[i])]
    for m in DEPT:
        amt = sum(G[r][1] for r in rows if G[r][0] == m)
        if amt: ALIGN.append((NICE.get(n, n), round(tot[5], 2), head, m, amt, 'yes' if m == head else ''))
save('vendor_gifts_by_department.csv', ['firm', 'township_paid', 'commissioner_whose_department_paid_most', 'gift_went_to', 'gifts', 'same_commissioner'], ALIGN)
total, same = sum(r[4] for r in ALIGN), sum(r[4] for r in ALIGN if r[5])
check('vendor gifts tested', (len({r[0] for r in ALIGN}), total, same), (29, 53090.0, 17350.0))
rnd = random.Random(1); who = [r[3] for r in ALIGN]; beat = 0
for _ in range(5000):
    rnd.shuffle(who); beat += sum(r[4] for r, w in zip(ALIGN, who) if w == r[2]) >= same
check('chance does as well at least 1 time in 10', 0.10 < beat / 5000 < 0.30, True)
check("Tucci's share", (sum(r[4] for r in ALIGN if r[3] == 'TUCCI'), round(100 * 26425 / 53090), round(100 * 166134.09 / 563599.70)), (26425.0, 50, 29))
check('disclosure forms by year', q('select year_of_service,count(*) from disclosure_statements group by 1'), [(2020, 54), (2021, 1), (2022, 1), (2023, 1), (2024, 1), (2025, 1), (2026, 70)])

# ---------- fifteenth review: SPILL_DATA_CENTER_AND_BIDS.md ----------
# MMM. the generator, the diesel spill and the federal rescue money
GEN = q("select meeting_date,amount from payments where po_number='24-04261' order by 1,2")
check('generator payments', (len(GEN), round(sum(a for _, a in GEN), 2), GEN[0][0], GEN[-1][0]), (7, 1015300.00, '2025-02-18', '2026-02-03'))
check('unpaid generator balance equals the federal money moved', round(1124000 - 1015300, 2), 108700.0)
check('ordinance arithmetic', (round(2593645.68 - 2484945.68, 2), 117534 - 8834, 108700 + 16300), (108700.0, 108700, 125000))
for d, p, w in (('2023-01-03_resolution', 7, '228 Chestnut Street'), ('2024-05-21_resolution', 5, '1,124,000'), ('2024-05-21_resolution', 5, 'upon adoption of the 2024 Municipal Budget'), ('2026-09-01_ordinance_BOC_Ord_3625', 1, 'remediate diesel fuel contaminated soil behind the Public Safety Building'),
                ('2026-10-06_resolution', 8, 'for the sum not to exceed $120,820.00'), ('2026-10-06_resolution', 8, 'C-04-55-366-401'), ('2026-10-20_resolution', 8, 'given a series of unforeseen delays'), ('2026-10-20_resolution', 8, 'through December 31, 2026'),
                ('2026-10-20_minutes', 21, 'a spill that occurred years ago'), ('2026-10-20_minutes', 21, 'These are all grant funds'), ('2026-10-20_minutes', 21, 'This is not another'),
                ('2026-12-03_ordinance_BOC_Ord_3630', 1, 'to the extent of $2,484,945.68'), ('2026-12-03_ordinance_BOC_Ord_3630', 1, 'to the extent of $117,534'), ('2026-12-03_ordinance_BOC_Ord_3630', 1, 'to the extent of $2,593,645.68'),
                ('2026-12-03_ordinance_BOC_Ord_3631', 1, 'to the extent of $108,700, from the proceeds of a grant received by the Township from the American Rescue Plan Act'), ('2026-12-03_ordinance_BOC_Ord_3631', 1, 'to the extent of $16,300')): packet(d, p, w)
check('testing firm paid for the 2023 tank order', q("select meeting_date,amount from payments where po_number='23-00810' order by 1"), [('2023-04-04', 16964.54), ('2024-03-19', 4486.74)])
TTI = q("select meeting_date,po_number,amount from payments where replace(upper(vendor),' ','') like '%TTIENV%' order by 1,2")
check('soil firm paid so far', (len(TTI), round(sum(a for *_, a in TTI), 2), TTI[-1][0]), (4, 11561.29, '2026-12-01'))
check('generator votes on file', q("select measure_id,meeting_date,count(*) from votes where measure_id in ('RES 136-24','RES 263-26','RES 278-26','ORD 3554') and vote='AYE' group by 1,2 order by 2"), [('RES 263-26', '2026-10-06', 5), ('RES 278-26', '2026-10-20', 5)])   # the posted copies of RES 136-24 and ORD 3554 have empty vote tables
packet('2026-12-15_agenda', 6, 'December 31')
check('no votes on file for the December 3 ordinances', q("select count(*) from votes where measure_id in ('ORD 3630','ORD 3631') and meeting_date='2026-12-03'")[0][0], 0)
save('generator_spill_timeline.csv', ['date', 'event', 'amount', 'source_file_starts', 'page'], [
    ('2023-01-03', 'RES 5-23: firm hired without bidding to investigate a fuel tank area behind the Public Safety Building', 35000.00, '2023-01-03_resolution', 7),
    ('2023-02-02', 'State contaminated-site list: status date for the Public Safety Building (outside source)', '', 'State list loaded 2026-12-21', ''),
    ('2024-05-21', 'RES 136-24: generator contract awarded to Montillo Electric', 1124000.00, '2024-05-21_resolution', 5),
    ('2024-07-02', 'ORD 3554 adopted: rescue money voted for the generator and three other jobs', 2593645.68, '2024-07-02_ordinance_BOC_Ord_3554', 1),
    ('2024-12-31', 'Federal deadline to commit rescue money (outside source)', '', 'Treasury FAQ 17.19', ''),
    ('2026-02-03', 'Seventh and latest generator payment; total paid', 1015300.00, 'payments, order 24-04261', ''),
    ('2026-09-01', 'ORD 3625 adopted: local money to clean up diesel-contaminated soil', 125000.00, '2026-09-01_ordinance_BOC_Ord_3625', 1),
    ('2026-10-06', 'RES 263-26: TTI Environmental hired for the soil cleanup, up to', 120820.00, '2026-10-06_resolution', 8),
    ('2026-10-20', 'RES 278-26: generator contract extended to December 31, 2026', '', '2026-10-20_resolution', 8),
    ('2026-12-03', 'ORD 3630: rescue money taken off the generator ordinance and replaced with local money', 108700.00, '2026-12-03_ordinance_BOC_Ord_3630', 1),
    ('2026-12-03', 'ORD 3631: the same amount of rescue money put on the soil cleanup', 108700.00, '2026-12-03_ordinance_BOC_Ord_3631', 1),
    ('2026-12-31', 'Federal deadline to spend rescue money (outside source)', '', 'Treasury FAQ 17.24', '')])

# NNN. what the data center plan says and what residents were told
PLAN = '2025-07-01_attachment_Kingsland_Street_Redevelopment_Plan_b25ac3.pdf'
SAID = [(PLAN, 10, 'no site plan application can be submitted to the Planning Board unless the applicant has been designated as the redeveloper of the subject property and entered into a redevelopment agreement with the Township'),
        (PLAN, 10, 'shall be submitted to the Board Commissioners by the applicant for review'), (PLAN, 10, 'The Board of Commissioners shall have thirty (30) days to complete its review'),
        (PLAN, 10, 'shall not be amended for a period of not less than thirty (30) years from the date of approval by the Board of Commissioners without the express consent of the property owner'),
        (PLAN, 3, 'Procedure for Amending the Approved Plan'), (PLAN, 13, '"Should" means that a developer is encouraged to comply but is not required to do so'), (PLAN, 13, 'A noise study shall be provided as part of any site plan application'),
        (PLAN, 18, 'a. Data centers. b. Offices. c. Senior and assisted living.'), (PLAN, 18, 'not more than 40% of the Redevelopment Area may be improved as a sub-station'), (PLAN, 20, "Maximum Building Height: 75'-0\""),
        (PLAN, 23, 'Any stand-by emergency generators utilized should be powered by a non-diesel fuel'), (PLAN, 28, 'A third-party acoustic engineer should conduct a sound study upon completion')]
for s in SAID: quote(*s)
check('the plan has no section on amending it', [p for p, t in q('select page_number,text from pages where source_file=?', PLAN) if 'procedure for amending' in flat(t).lower()], [3])
check('no power or water limit in the plan', [p for p, t in q('select page_number,text from pages where source_file=?', PLAN) if re.search(r'megawatt|\bMW\b|gallons|potable|water (use|usage|demand|consumption)|energy (use|usage) (limit|cap)', flat(t), re.I)], [])
packet('2022-07-19_attachment_Diamond', 12, 'This Redevelopment Plan may be amended from time to time upon compliance with the requirements of State law')
packet('2022-10-04_attachment_Franklin_Ave', 13, 'shall be in effect for a period of thirty (30) years')
LOCK = sorted(f[:10] for f, in q("select distinct source_file from pages where source_file not like 'N.J.S%' and replace(replace(text,char(10),' '),'  ',' ') like '%shall not be amended for a period of not less than thirty%'"))
check('plans with the owner-consent lock', LOCK, ['2025-07-01', '2025-07-01', '2026-07-01'])
for d, p, w in (('2025-07-15_resolution', 5, 'subject to the subsequent approval and execution of a redevelopment agreement with the Township'), ('2025-07-15_resolution', 7, 'in a form acceptable to counsel for the Township'), ('2025-07-15_resolution', 8, 'the parties have made modifications to the proposed form of settlement agreement'),
                ('2025-12-02_minutes', 46, 'It would not allow for any form of housing'), ('2025-12-02_minutes', 46, 'We don\'t have a -- what they call a redeveloper\'s agreement yet on that, which is essential to be able to move forward'), ('2025-12-02_minutes', 46, '65-megawatt facility'), ('2025-12-02_minutes', 47, 'nothing\'s been done on water yet'),
                ('2025-12-16_minutes', 54, 'We do not have what they call a redeveloper\'s agreement yet'), ('2025-12-16_minutes', 54, 'does not allow any housing on that site of any kind'), ('2025-12-16_minutes', 54, 'he has to be appointed'), ('2026-07-07_minutes', 76, 'It doesn\'t come to the commissioners then? MR. REINER: Correct. It\'s the planning board that makes the decision on all site plan applications'),
                ('2026-07-07_minutes', 77, 'We do retain control'), ('2026-07-07_minutes', 77, 'we retain control over zoning and amending our zoning code'), ('2025-07-01_minutes', 80, 'data centers is one of those uses'),
                ('2026-06-03_planning_board_Planning_Board_minutes', 2, 'the Board should adopt this Ordinance'), ('2026-12-02_planning_board_Planning_Board_minutes', 3, 'might put the settlement agreement in jeopardy'), ('2026-09-16_planning_board_Planning_Board_attachment_536-544', 2, 'regulates noise only qualitatively')): packet(d, p, w)
FAQ = q("select source_file from pages where source_file like '2026-09-25_news_23273%'")[0][0]
for w in ('The settlement agreement contemplates the construction of a data center or other uses', 'the application will be heard by the planning board', 'The Township has not received an application'): quote(FAQ, 1, w)
check('FAQ leaves out the agreement and the lock', [w for w in ('redevelopment agreement', 'thirty', '30 years', 'consent') if w in page(FAQ, 1).lower()], [])
MEET = [(f, p, flat(t)) for f, p, t in q("select source_file,page_number,text from pages where source_file like '%_minutes_BOC%' and source_file>='2025-06-01' and source_file<'2026-13'")]
check('meetings searched for the lock', (len({f for f, *_ in MEET}), [f[:10] for f, p, t in MEET if re.search(r'consent of the (property )?owner|(owner|developer|Prism)[^.]{0,40}(must|has to|have to) (consent|agree) to (any )?(change|amend)|cannot be amended|not be amended|(thirty|30)[- ]year (period|term|lock|plan)', t, re.I)]), (20, []))
check('no agreement voted for the south side', q("select measure_id from agenda_items where meeting_date>='2025-07-16' and description like '%edevelopment %greement%' and (description like '%outhside%' or description like '%ata center%' or description like '%275 Kingsland%')"), [])
check('south side votes', [(m, d, n) for m, d, n in q("select measure_id,meeting_date,count(*) from votes where measure_id in ('RES 141-25','RES 188-25','RES 190-25') and vote='AYE' group by 1,2 order by 2,1")], [('RES 141-25', '2025-06-03', 5), ('RES 188-25', '2025-07-15', 5), ('RES 190-25', '2025-07-15', 5)])
check('noise ordinance never on a Board agenda since 2024', q("select count(*) from agenda_items where meeting_date>='2024' and description like '%noise%'")[0][0], 0)
save('data_center_statements.csv', ['date', 'who', 'words', 'source_file_starts', 'page', 'what_the_plan_or_record_says'], [
    ('2025-12-02', 'Evans', "It would not allow for any form of housing", '2025-12-02_minutes', 46, 'Plan p.18 permits senior and assisted living'),
    ('2025-12-16', 'Evans', 'he has to be appointed the redeveloper', '2025-12-16_minutes', '54-55', 'RES 188-25 had already named PB Nutclif Master on July 15, 2025, subject to an agreement'),
    ('2025-12-16', 'Evans', "We do not have what they call a redeveloper's agreement yet", '2025-12-16_minutes', 54, 'Matches plan p.10'),
    ('2026-07-07', 'Reiner (Township planner)', "Correct. It's the planning board that makes the decision on all site plan applications", '2026-07-07_minutes', 76, 'Plan p.10: the Board must first sign an agreement and gets 30 days to review the site plan'),
    ('2026-07-07', 'Kelly', 'we retain control over zoning and amending our zoning code', '2026-07-07_minutes', 77, "Plan p.10: no change to the plan for 30 years without the owner's express consent"),
    ('2026-09-25', 'Township FAQ', 'the application will be heard by the planning board', '2026-09-25_news_23273', 1, 'Does not mention the agreement, the 30-day review or the 30-year rule')])

# OOO. tree work: the claim against the posted bids
TREES = 'undated_financial_Bid_tally_-_Tree_Removal_Services_162b18.pdf'
TB = [('Trees Plus', 2, 350, 250, 450, 350, 1400, 1200, 3400, 3200, 50000, 42200), ('Harmony Tree Care', 5, 275, 250, 750, 650, 2400, 2250, 3400, 3100, 82425, 75850),
      ('Dujets Tree Experts', 8, 325, 325, 395, 395, 1195, 1195, 5200, 5200, 45275, 45275), ('Downes Tree Service', 11, 650, 650, 1550, 1550, 2750, 2750, 1000, 1000, 109150, 109150)]
save('tree_bids_2025.csv', ['bidder', 'tally_page', *[f'{s}_{o}' for s in ('9_to_15_in', '16_to_23_in', '24_to_35_in', '36_in_and_up') for o in ('contractor_disposal', 'township_disposal')], 'total_contractor_disposal', 'total_township_disposal'], TB)
low = lambda i: [r[0] for r in TB if r[i] == min(x[i] for x in TB)]
check('lowest per size, contractor hauls', [low(i) for i in (2, 4, 6, 8, 10)], [['Harmony Tree Care'], ['Dujets Tree Experts'], ['Dujets Tree Experts'], ['Downes Tree Service'], ['Dujets Tree Experts']])
check('lowest per size, Township hauls', [low(i) for i in (3, 5, 7, 9, 11)], [['Trees Plus', 'Harmony Tree Care'], ['Trees Plus'], ['Dujets Tree Experts'], ['Downes Tree Service'], ['Trees Plus']])
check('gap in totals', 50000 - 45275, 4725)
packet('2025-12-16_resolution', 22, 'was the low bidder'); packet('2025-12-16_minutes', 13, 'was the low bidder for Items 1 through 4')
quote(TREES, 1, 'most competitive unit prices') if 'most competitive unit prices' in page(TREES, 1) else check('bid form rule', any('most competitive unit prices' in page(TREES, p) for p in range(1, 14)), True)
check('Trees Plus paid', paid("upper(vendor) like 'TREE%PLUS%'"), 86650.00)

# PPP. ground testing that kept being extended, and results never seen
VIR = q("select meeting_date,amount from payments where replace(upper(vendor),' ','') like '%VIRIDIAN%' or replace(upper(vendor),' ','') like '%VERIDIAN%' order by 1")
check('testing firm total', (len(VIR), round(sum(a for _, a in VIR), 2), VIR[0][0][:7], VIR[-1][0][:7]), (68, 350949.65, '2016-02', '2025-08'))
packet('2018-08-07_minutes', 25, 'these two issues will be closed')
GW = [('2017-04-04', 'RES 80-17', 'Contract, 12 months', 15000.00, 1), ('2017-10-03', 'RES 218-17', 'Change order 1', 299.06, 8), ('2018-05-15', 'RES 128-18', 'Change order printed as 1', 2428.39, 3), ('2018-08-07', 'RES 180-18', 'Change order 3', 2942.50, 9),
      ('2021-07-06', 'RES 161-21', 'Change order 4', 3000.00, 12), ('2021-09-07', 'RES 218-21', 'Change order 5', 5200.00, 13), ('2022-03-15', 'RES 81-22', 'Change order 6', 4000.00, 16)]
for d, m, k, a, p in GW: packet(d + '_resolution', p, f'{a:,.2f}')
packet('2021-09-07_resolution', 13, 'at 228 Chestnut Street through Resolution No. 80-17'); packet('2021-12-21_resolution', 5, 'G-04-172-401-Ord. #3481A'); packet('2023-01-03_resolution', 8, 'G-04-172-401')
check('groundwater contract growth', (round(sum(r[3] for r in GW[1:]), 2), round(sum(r[3] for r in GW), 2), round(100 * sum(r[3] for r in GW[1:]) / 15000)), (17869.95, 32869.95, 119))
save('groundwater_change_orders.csv', ['date', 'measure', 'step', 'amount', 'resolution_page'], GW)
FC = q("select meeting_date,po_number,amount from payments where replace(upper(vendor),' ','') like 'FIRSTCALLENV%' order by 1")
check('spill cleanup firm', [(d, round(a, 2)) for d, _, a in FC], [('2022-03-01', 216638.90), ('2023-12-05', 8055.77)])
check('testing near the garage', paid("po_number='22-00738'"), 27800.00)
check('promise to share results', any('happy to share all of the information' in flat(t) for t, in q("select text from pages where source_file like '2021-11-30_minutes%' and page_number between 84 and 96")), True)

# QQQ. electrical bids with no award found
EL = 'undated_financial_Bid_tally_-_Electrical_Services_921e77.pdf'
EB = [('77 Electric', 100, 85, 45), ('DNT Electric', 100, 90, 25), ('TSUJ', 112, 102, 42), ('Montillo Electric', 125, 110, 50), ('Sal Electric', 140, 122, 75), ('Magic Touch', 150, 120.22, 100), ('Sonny Electric', 158.66, 135.61, 60.50)]
save('electrical_bids_2025.csv', ['bidder', 'first_rate', 'second_rate', 'third_rate'], EB)
check('DNT paid in 2026', q("select count(*),round(sum(amount),2),max(amount) from payments where replace(upper(vendor),' ','') like 'DNT%' and meeting_date>='2026'"), [(8, 16125.0, 6400.0)])
check('77 Electric never paid', q("select count(*) from payments where vendor like '77 ELEC%'")[0][0], 0)
check('no 2026 award found', q("select measure_id from agenda_items where meeting_date between '2025-12-01' and '2026-10-31' and description like '%lectrical%' and (description like '%award%' or description like '%contract%')"), [])

# road jobs against what was paid
CHEST = q("select meeting_date,amount from payments where po_number='22-02709' order by 1")
check('Chestnut Street paid against final price', (round(sum(a for _, a in CHEST), 2), round(sum(a for _, a in CHEST) - 645625.35, 2)), (647490.86, 1865.51))
check('Chestnut Street change orders', (round(614652.50 + 46052.45, 2), round(614652.50 + 46052.45 - 15079.60, 2)), (660704.95, 645625.35))
check('Cifelli & Son orders with no vote found', (paid("po_number='21-02825'"), paid("po_number='25-00886'"), round(345041 + 199093.5, 2)), (345041.0, 199093.5, 544134.5))

# ---------- sixteenth review: NOTICES_RATES_AND_PRICES.md ----------
def _one(sql, *a):
    r = q(sql, *a); return r[0][0] if r else ''
def _date(t, label):
    m = re.search(label + r'[: ]+([A-Z][A-Za-z]+ \d{1,2},? ?20\d\d)', t, re.I)
    for fm in ('%B %d, %Y', '%B %d %Y', '%B %d,%Y'):
        try: return dt.datetime.strptime(m.group(1).title(), fm).date()
        except (ValueError, AttributeError): pass
_rows = []
for k in range(3608, 3636):
    ad = _one("select source_file from pages where source_file like ? limit 1", f'2026-%Ord_{k}%dopt%')
    it = _one("select source_file from pages where source_file like ? order by source_file desc limit 1", f'2026-%Ord_{k}%ntro%')
    t = page(ad or it, 1) if (ad or it) else ''
    a, b = _date(t, 'INTRODUCED ON'), _date(t, 'PUBLIC HEARING')
    ni = bool(q("select 1 from pages where source_file like ? limit 1", f'undated_public_notice%Ordinance_{k}_Introduction%'))
    na = bool(q("select 1 from pages where source_file like ? limit 1", f'undated_public_notice%Ordinance_{k}_Adoption%'))
    nv = q("select count(distinct commissioner) from votes where measure_id=? and meeting_date=?", f'ORD {k}', str(b))[0][0]
    yn = lambda x: 'yes' if x else 'no'
    _rows.append((k, str(a or ''), str(b or ''), (b - a).days if a and b else '', yn(ad), yn(ni), yn(na), nv, ad or it))
save('ordinance_notices.csv', ['ordinance', 'introduced', 'hearing', 'days_between', 'adopted_copy_posted', 'introduction_notice', 'adoption_notice', 'members_with_a_recorded_vote', 'source'], _rows)
_ad = [r for r in _rows if r[4] == 'yes' or r[6] == 'yes']
check('ordinances adopted since March 2026', len(_ad), 25)
check('adopted, no adoption notice', [r[0] for r in _ad if r[6] == 'no'], [3609, 3610, 3614, 3630, 3631])
check('adopted, no vote posted anywhere', [r[0] for r in _ad if not r[7]], [3609, 3610, 3630, 3631])
check('no notice of either kind', [r[0] for r in _rows if r[5] == 'no' and r[6] == 'no'], [3621, 3630, 3631])
check('introduced, no adoption notice, December', [r[0] for r in _rows if r[0] > 3631 and r[6] == 'no'], [3634, 3635])
_gap = []
for f, t in q("select source_file, text from pages where source_file like '%_ordinance_%' and page_number=1 and source_file like '%dopt%'"):
    a, b = _date(flat(t), 'INTRODUCED ON'), _date(flat(t), 'PUBLIC HEARING')
    m = re.search(r'Ord_?-?_?(3\d{3})', f)
    if a and b: _gap.append(((b - a).days, m.group(1) if m else f))
check('adopted copies with both dates', len(_gap), 268)
check('shortest gaps', sorted(_gap)[:3], [(10, '3630'), (10, '3631'), (12, '3614')])
for f, w in (('%Special_Meeting_-_November_23_2026%', 'consider amendments to Ordinance No. 3534 (ARPA Grant Ordinance) and Ordinance No. 3625'),
             ('%Special_Meeting_-_December_3_2026%', 'public hearing for the amendments to Ordinance No. 3534 (ARPA Grant Ordinance)'),
             ('%Special_Meeting_-_December_3_2026%', 'at 9:30 A.M., via Zoom')):
    quote(_one("select source_file from pages where source_file like ? limit 1", f), 1, w)
quote('2026-12-03_ordinance_BOC_Ord_3630_-_Adopt_1a6520.pdf', 1, 'HERETOFORE ADOPTED ON JULY 2, 2024 (#3554)')
check('ORD 3534 is about parking', bool(q("select 1 from agenda_items where measure_id='ORD 3534' and lower(description) like '%handicap%' limit 1")), True)
for w in ('40:49-2',):
    t = flat(_one("select text from law_sections where citation='N.J.S.A. 40:49-2'"))
    check('law: 10 days', 'Final passage thereof shall be at least 10 days after the first reading' in t, True)
    check('law: notice of passage', 'together with a notice of the date of passage or approval, or both, shall be published at least once' in t, True)
t = flat(_one("select text from law_sections where citation='N.J.S.A. 35:3-2'"))
check('law: website notices', "shall publish or advertise the legal notice on the public entity's official Internet website" in t.replace('’', "'"), True)
check('roof paid', paid("po_number='26-01296'"), 393000.00)
quote('2026-04-07_ordinance_BOC_Ord_3609_-_Adopt_3d6cfc.pdf', 1, '395,000 FROM THE CAPITAL IMPROVEMENT FUND')
# rates
quote('2026-04-07_agenda_BOC_Agenda_-_4-7-26_2c7c9a.pdf', 3, 'ORDINANCE NO. 3606 / COMMISSIONER JOSEPH P. SCARPELLI AND COMMISSIONER THOMAS J. EVANS (TABLED)')
quote('2026-04-07_agenda_BOC_Agenda_-_4-7-26_2c7c9a.pdf', 3, 'ORDINANCE NO. 3607 / COMMISSIONER JOSEPH P. SCARPELLI AND COMMISSIONER THOMAS J. EVANS (TABLED)')
quote('2026-03-03_ordinance_BOC_Ord_3606_-_Intro_e0413d.pdf', 2, 'Forty-nine dollars and sixty-two cents ($49.62) per 1,000 cubic feet')
quote('2026-03-03_ordinance_BOC_Ord_3606_-_Intro_e0413d.pdf', 2, 'Thirty dollars ($30.00) minimum charge')
quote('2026-12-01_ordinance_BOC_Ord_3634_-_Intro_58affd.pdf', 2, 'Forty-five dollars and ninety-four cents ($45.94) per 1,000 cubic feet')
quote('2026-12-01_ordinance_BOC_Ord_3634_-_Intro_58affd.pdf', 2, 'Thirty-five dollar ($35.00) minimum charge')
quote('2026-12-01_ordinance_BOC_Ord_3634_-_Intro_58affd.pdf', 3, 'shall apply to all water and sewer billing periods commencing on or after January 1, 2027')
quote('2026-03-03_ordinance_BOC_Ord_3607_-_Intro_05ec8d.pdf', 1, 'Residential Tier 1 $6.22 $35.00 $5.72')
# garbage and carts
check('carts bought by October 2024', 'has purchased and will distribute new carts' in page('2024-10-28_news_20217.html', 1), True)
BAS = "replace(upper(vendor),' ','') like '%BASSO%'"
check('cart payments', q(f"select meeting_date, po_number, amount from payments where {BAS} and amount=269892 order by 1"),
      [('2025-03-18', '25-00901', 269892.0), ('2026-07-07', '26-01956', 269892.0)])
check('monthly fee paid many times', q(f"select count(*) from payments where {BAS} and amount=114500.66")[0][0] >= 20, True)
check('contract = 60 months + 5 cart payments', round(60 * 114500.66 + 5 * 269892, 2), 8219499.60)
check('collection only rise', round((60 * 114500.66 / 4692000 - 1) * 100), 46)
check('four cart payments left', 4 * 269892, 1079568)
quote('undated_financial_2026_Adopted_Municipal_Budget_7efcce.pdf', 81, 'PURCHASE OF GARBAGE CARTS 6 1,079,568.00')
quote('undated_financial_2025_Adopted_Municipal_Budget_Presentation_4df622.pdf', 4, 'Trash Carts -First of 5 Installment Payments 270,000')
quote('2026-05-05_ordinance_BOC_Ord_3610_-_Adopt_b78fbc.pdf', 1, 'purchase new garbage and recycling carts')
quote('2026-05-19_ordinance_BOC_Ord_3613_-_Adopt_d94b8e.pdf', 1, "satisfy our 2026 obligation under the Township's carting system")
# heating contract
_h = []
for yr, lim, add, po in ((2023, 100000, 20000, '23-00732'), (2024, 120000, 0, '24-00534'), (2025, 120000, 24000, '25-00817'), (2026, 120000, 24000, '26-00023')):
    _h.append((yr, lim, add, lim + add, po, paid('po_number=?', po), round(lim + add - paid('po_number=?', po), 2)))
save('heating_contract.csv', ['year', 'award', 'increase', 'limit', 'order', 'paid', 'left'], _h)
check('heating 2025', _h[2][5:], (143996.56, 3.44))
check('heating 2026 so far', _h[3][5], 101225.33)
quote('2026-11-05_resolution_BOC_Resolutions_-_11-5-26_37c895.pdf', 27, 'with the option to renew for one additional term not to exceed two years')
# pay ceilings
_c = []
for f, d in (('2018-06-19_ordinance_Ord_3385_Adopt_bc7fc8.pdf', '2018-06-19'), ('2020-01-02_ordinance_Ord_3431_Adopt_9f13ae.pdf', '2020-01-02'),
             ('2025-08-19_ordinance_BOC_Ord_3597_-_Adopt_8c543a.pdf', '2025-08-19'), ('2026-08-18_ordinance_BOC_Ord_3620_-_Adopt_5697ec.pdf', '2026-08-18')):
    for ti in ('Superintendent of Recreation', 'Township Clerk', 'Township Attorney', 'Chief Financial Officer'):
        for p, t in q('select page_number, text from pages where source_file=?', f):
            m = re.search(ti + r'\s+\$([\d,]+\.\d\d)\s+\$([\d,]+\.\d\d)', flat(t))
            if m:
                _c.append((d, ti, m.group(1).replace(',', ''), m.group(2).replace(',', ''), f, p)); break
save('pay_ceilings.csv', ['adopted', 'title', 'minimum', 'maximum', 'source', 'page'], _c)
_m = {(a, b): float(d) for a, b, _, d, _, _ in _c}
check('pay ceilings found', len(_c), 16)
check('recreation ceilings', [_m.get((d, 'Superintendent of Recreation')) for d in ('2018-06-19', '2020-01-02', '2025-08-19', '2026-08-18')], [122400.0, 140000.0, 191700.0, 195000.0])
check('attorney ceilings', [_m.get((d, 'Township Attorney')) for d in ('2018-06-19', '2025-08-19', '2026-08-18')], [100000.0, 125000.0, 150000.0])
check('finance chief ceilings', [_m.get((d, 'Chief Financial Officer')) for d in ('2018-06-19', '2025-08-19', '2026-08-18')], [155000.0, 165000.0, 185000.0])
check('clerk ceilings', [_m.get((d, 'Township Clerk')) for d in ('2018-06-19', '2025-08-19', '2026-08-18')], [115000.0, 155000.0, 175000.0])
# redevelopment counsel
quote('2026-06-04_resolution_BOC_Resolutions_-_6-4-26_616019.pdf', 8, 'legal services provided in 2025')
check('2027 counsel on three agendas', sorted({(d, m) for d, m in q("select meeting_date, measure_id from agenda_items where measure_id in ('RES 307-26','RES 367-26','RES 397-26') and description like '%Scrivo%'")}),
      [('2026-11-05', 'RES 307-26'), ('2026-12-01', 'RES 367-26'), ('2026-12-15', 'RES 397-26')])
# Windsor Place
quote('2025-07-15_ordinance_BOC_Ord_3591_-_Adopt_c71e34.pdf', 1, 'following the execution of a settlement agreement between PB and the Township')
quote('2025-07-15_ordinance_BOC_Ord_3591_-_Adopt_c71e34.pdf', 1, 'those rights or privileges are expressly reserved from vacation')

# ---------- seventeenth review: EARLIER_RESEARCH_REVIEW.md ----------
_J = '2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf'
_B = '2025-01-07_ordinance_BOC_Ord_3574_-_Adopt_9a7f17.pdf'
_A = 'undated_financial_2025_Audit_14b4b2.pdf'
S7 = "replace(upper(vendor),' ','') like '%777NUTLEY%'"
SAID = {'2025-01-21': ('Aye, no exception', 6), '2025-04-01': ('Aye, no exception', 6), '2025-05-06': ('Abstained on this order', 6), '2025-05-20': ('Absent', 12),
        '2025-06-03': ('Abstained on this order', 10), '2025-06-17': ('Abstained on this order', 14), '2025-07-01': ('Aye, no exception', 6),
        '2025-07-15': ('Abstained on this order', 9), '2025-08-05': ('Absent', 6), '2026-02-03': ('Aye, no exception', 7)}
_r, _run = [], 0
for d, po, amt, src, pg in q(f'select meeting_date, po_number, amount, source_file, page_number from payments where {S7} order by meeting_date'):
    _run += amt; said, mp = SAID.get(d, ('No minutes on file', ''))
    _r.append((d, po, f'{amt:.2f}', f'{_run:.2f}', said, mp, src, pg))
    if said.startswith('Abstained'):
        t = flat(_one("select text from pages where source_file like ? and page_number=?", d + '_minutes%', mp))
        check('tucci excluded the order ' + d, bool(re.search(r'exception of Item Number 25-?00890', t)), True)
    elif said.startswith('Aye'):
        t = flat(_one("select text from pages where source_file like ? and page_number=?", d + '_minutes%', mp))
        check('tucci plain aye ' + d, 'COMMISSIONER TUCCI: Aye.' in t and 'exception of Item' not in t, True)
    elif said == 'Absent':
        check('tucci absent ' + d, q("select vote from votes where meeting_date=? and measure_id='BILLS' and commissioner='TUCCI'", d), [('ABSENT',)])
save('purchase_777_timeline.csv', ['bill_list_date', 'order', 'amount', 'running_total', 'tucci_on_the_bill_list', 'minutes_page', 'source', 'page'], _r)
check('777 paid in 2025', paid(S7 + " and meeting_date<'2026'"), 9030000.0)
check('777 bill lists in 2025', len([x for x in _r if x[0] < '2026']), 11)
check('777 first payment', _r[0][:3], ('2025-01-21', '25-00211', '2500000.00'))
check('777 last payment', _r[-1][:3], ('2026-12-01', '26-04166', '15000.00'))
check('bills Jan 21 all aye', sorted(x[0] for x in q("select vote from votes where meeting_date='2025-01-21' and measure_id='BILLS'")), ['AYE'] * 5)
check('no April 15 bill list', q("select count(*) from pages where source_file like '2025-04-15_bill_list%'"), [(0,)])
check('title company bill', q("select po_number, amount from payments where upper(vendor) like 'GUARDIAN TITLE%'"), [('25-04024', 24442.0)])
quote('2025-12-02_minutes_BOC_Minutes_-_12-2-25_4d9c5b.pdf', 5, 'with the exception of Item Number 25-04024')
quote(_B, 4, 'shall take effect twenty (20) days after the first publication thereof after final adoption')
quote(_B, 1, 'PUBLISHED: JANUARY 16, 2025')
quote(_B, 1, 'including the sum of $1,800,000 as the down payment')
quote(_B, 1, 'the reimbursement of expenditures heretofore or hereafter made')
quote(_B, 2, 'Lot 2304 in Block 18 and Lot 2304 in Block 17')
check('bond ordinance start', (dt.date(2025, 1, 16) + dt.timedelta(20)).isoformat(), '2025-02-05')
quote(_J, 19, "we're not going to buy the")
quote(_J, 20, "building tomorrow, we will buy the building once it's fully renovated; however, we're advancing the costs to do the renovations")
quote(_J, 20, "the initial asset -- for about $2.8 million")
quote(_J, 21, "We're not actually financing the renovation. It will be work that's completed and then payments that are made")
quote(_A, 55, 'General Improvements 03/14/25 03/14/26 4.25% $8,000,000')
quote(_A, 110, 'Improvement Authorization Expenditures 14,730,776.85')
check('audit: 3574 fully spent', '3574 Acquisition of Lands and the Buildings and Structures Thereon 01/07/25 9,800,000.00 $ 8,000,000.00 $ 1,800,000.00 9,800,000.00' in page(_A, 116)[::-1], True)
check('audit: column total is the cash paid', '14,730,776.85' in page(_A, 116)[::-1], True)
quote('2025-04-15_minutes_BOC_Minutes_-_4-15-25_0f0fae.pdf', 5, 'Revenue and Finance, $4,404,195.99')
quote('2025-04-15_minutes_BOC_Minutes_-_4-15-25_0f0fae.pdf', 6, 'COMMISSIONER TUCCI: Aye.')
quote('2025-01-21_minutes_BOC_Meeting_Minutes_-_1-21-25_9219d1.pdf', 11, "would be covered by the lease agreement with 777, so it won't affect the municipal budget")
_M = 'undated_financial_2026_Adopted_Municipal_Budget_7efcce.pdf'
quote(_M, 27, 'BOE Lease Payment - 777 Building 08-250 220,000.00')
quote(_M, 27, 'Reserve Payment of Debt Service 08-227 98,752.00')
quote(_M, 66, 'Interest on Notes 45-935 340,104.37')
quote('undated_financial_2026_Adopted_Municipal_Budget_Presentation_with_Certified_Tax_Rate_b0b9f4.pdf', 14, '$340,104 ~2.5%')
check('interest left', round(340104.37 - 98752 - 220000, 2), 21352.37)
check('note repaid at 4.25%', (q("select amount from payments where po_number='26-00662' and amount>8000000"), round(8e6 + 8e6 * .0425 * 359 / 360, 1)), ([(8339055.55,)], 8339055.6))
t = law('N.J.S.A. 40A:12-5')
check('law: repairs as a condition', 'may require the construction or repair of any capital improvement as a condition of acquisition' in t, True)
check('law: installment authorization', 'shall not be subject to any of the provisions of the "Local Bond Law,"' in t, True)
# Diamond Spring
quote('2025-08-27_planning_board_Planning_Board_attachment_777-789_Bloomfield_Avenue_5ad221.pdf', 2, 'Gerard Tucci')
quote('2025-08-27_planning_board_Planning_Board_attachment_777-789_Bloomfield_Avenue_5ad221.pdf', 2, 'Robert Grogan')
quote('2023-12-06_planning_board_Planning_Board_attachment_Diamond_Springs_-_Application_2a80aa.pdf', 2, 'Robert Grogan')
quote('2023-12-06_planning_board_Planning_Board_attachment_Diamond_Springs_-_Application_2a80aa.pdf', 2, 'John Canolla')
DS = [('2020-08-18', 'RES 184-20'), ('2020-10-06', 'RES 221-20'), ('2021-01-05', 'RES 6-21'), ('2021-07-20', 'RES 171-21'), ('2021-09-21', 'RES 250-21'),
      ('2021-11-04', 'RES 290-21'), ('2022-02-01', 'RES 50-22'), ('2022-05-03', 'RES 137-22'), ('2022-06-21', 'ORD 3495'), ('2022-08-16', 'ORD 3497'),
      ('2022-12-20', 'RES 371-22'), ('2023-07-06', 'RES 154-23'), ('2023-10-03', 'RES 228-23'), ('2024-03-19', 'RES 66-24'), ('2024-06-06', 'RES 144-24'),
      ('2024-09-03', 'ORD 3562'), ('2024-12-17', 'RES 383-24'), ('2025-01-07', 'ORD 3576'), ('2025-04-01', 'RES 93-25')]
_d = []
for d, m in DS:
    v, src, pg = q("select vote, source_file, page_number from votes where meeting_date=? and measure_id=? and commissioner='TUCCI' order by source_file limit 1", d, m)[0]
    _d.append((d, m, flat(_one('select description from agenda_items where meeting_date=? and measure_id=? limit 1', d, m))[:180], v, src, pg))
save('diamond_spring_votes.csv', ['date', 'measure', 'what', 'tucci', 'source', 'page'], _d)
check('Diamond Spring votes', [x[3] for x in _d], ['AYE'] * 12 + ['ABSENT', 'AYE', 'ABSTAIN', 'ABSTAIN', 'ABSENT', 'AYE', 'AYE'])
check('Diamond Spring sale', q("select event_date, price from property_deals where deal like '116 Harrison%' order by event_date limit 1"), [('2024-08-22', 6150000.0)])
check('777 bought', q("select event_date, price from property_deals where buyer='777 Nutley, LLC'"), [('2023-12-18', 1700000.0)])
quote(_J, 33, 'The Diamond Springs property was sold to a new owner')
check('Tucci seconds 154-23 and 3576', ('SIONER TUCCI: Second.' in page('2023-07-06_minutes_BOC_Minutes_-_7-6-23_81eb37.pdf', 33), 'COMMISSIONER TUCCI: Second.' in page(_J, 34)), (True, True))
# Evans and Hackensack Meridian
quote('undated_township_page_commissioner-thomas-j-evans.html', 1, 'a current member of the Hackensack University Medical Center Foundation Board and the Advisory Board for the Hackensack Meridian Health - John Theurer Cancer Center')
quote('2024-03-05_minutes_BOC_Minutes_-_3-5-24_7983f4.pdf', 33, "I'm a member of the advisory board")
for d, m in (('2016-08-16', 'ORD 3346'), ('2018-05-15', 'RES 132-18')):
    check('Evans ' + m, q("select distinct vote from votes where commissioner='EVANS' and measure_id=? and meeting_date=?", m, d), [('AYE',)])
_t = [r for r in csv.DictReader(open(os.path.join(HERE, 'data', 'roche_tax_deals.csv'))) if r['year'] == '2025' and r['property'] == 'medical school'][0]
check('medical school 2025', (_t['collected'], _t['municipal_and_school_part_of_full_tax'], _t['collected_minus_that_part'], _t['collected_as_share']), ('382454.88', '587419.75', '-204964.87', '65%'))
check('Hackensack Meridian Works', paid("upper(vendor) like '%HACKENSACK MERIDIAN WORKS%'"), 32932.0)
# Ferraro
quote('2026-07-07_resolution_BOC_Resolutions_-_7-7-26_c38cec.pdf', 29, 'Salvatore Ferraro is hereby named the Public Works Manager')
quote('2026-02-18_minutes_PB_Minutes_-_2-18-26_b988d7.pdf', 3, 'Commissioner Scarpelli asked Sal Ferraro to talk about the coalition')
quote('2023-11-09_resolution_BOC_Resolutions_-_11-9-23_29358f.pdf', 19, 'Salvatore Ferraro is a full-time employee of the Township of Belleville')
quote('2026-08-18_ordinance_BOC_Ord_3620_-_Adopt_5697ec.pdf', 4, 'Assistant Director of Public Works $100,000.00 $180,000.00')
check('new pay line', q("select min(source_file) from pages where text like '%Assistant Director of Public Works $%' and source_file like '%ordinance%'")[0][0][:10], '2026-08-04')
check('law: school officials', 'direct or indirect financial involvement that might reasonably be expected to impair his objectivity' in law('N.J.S.A. 18A:12-24'), True)
check('law: who cannot serve', 'shall he hold office as mayor or as a member of the governing body of a municipality' in law('N.J.S.A. 18A:12-2'), True)
# architect
quote('2025-08-27_planning_board_Planning_Board_attachment_777-789_Bloomfield_Avenue_5ad221.pdf', 4, "Joseph Haines, AIA, PP, Dassa Haines Architectural Group")
quote('2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf', 2, 'Mr. Haines was called up')
quote('2025-10-07_resolution_BOC_Resolutions_-_10-7-25_93619a.pdf', 13, 'for the sum not to exceed $19,750.00')
check('Tucci on RES 265-25', q("select distinct vote from votes where commissioner='TUCCI' and measure_id='RES 265-25'"), [('AYE',)])
# the official seat
quote(_one("select source_file from pages where source_file like '2025-08-19_resolution%' limit 1"), 12, 'due to the retirement of Kathy Rempusheski')
check('law: Class II term', 'The terms of the members composing Class II and Class III shall be for one year or terminate at the completion of their respective terms of office, whichever occurs first' in law('N.J.S.A. 40:55D-23'), True)
_k = {}
for d in ('2025-10-29', '2025-11-06', '2025-11-12', '2025-12-03'):
    t = ' '.join(flat(x) for x, in q("select text from pages where source_file like ? and source_file like '%Planning_Board_minutes%' order by page_number", d + '%'))
    _k[d] = len(re.findall(r'Rempusheski\s*[-–—]+\s*Yes', t))
check('votes after retiring', _k, {'2025-10-29': 1, '2025-11-06': 3, '2025-11-12': 1, '2025-12-03': 2})
# older claims settled
for p in (24, 36):
    check(f'Tucci abstains p.{p}', bool(re.search(r'TUCCI: Abstain', page(_J, p))), True)
check('ORD 3566 is parking meters', bool(q("select 1 from agenda_items where measure_id='ORD 3566' and lower(description) like '%parking%' limit 1")), True)

# ---------- eighteenth review: DEBT_BUDGET_FORMS_AND_LEAVE_PAY.md ----------
FIN = lambda y, tail: _one("select source_file from pages where source_file like ? order by source_file limit 1", f'undated_financial_{y}_{tail}')
num = lambda s: float(s.replace(',', ''))
SL = FIN(2026, 'Adopted_Municipal_Budget_Presentation%')
quote(SL, 12, "net debt dropped by $3.6 million")
quote(SL, 12, 'from $25.4M to $21.8M')
quote(SL, 13, 'Debt reduced by $3.6M in one year')
quote(SL, 13, 'from $25.4M in 2024')
quote(SL, 14, '~2.5%'); quote(SL, 14, '$340,104')
check('interest rate on the 777 note', round(340104.37 / 8000000 * 100, 2), 4.25)
quote('2026-05-08_news_22772.html', 1, 'has decreased year-over-year by approximately $3 million')
# sworn statement (page 1) against the audit
DEBT = {2020: ('14,209,023.88', 57, '14,209,024'), 2021: ('20,697,688.27', 57, '20,493,159'), 2022: ('15,754,995.20', 57, '15,701,800'),
        2023: ('15,768,418.20', 54, '12,966,481'), 2024: ('25,432,159.52', 54, '13,637,790'), 2025: ('21,787,325.36', 53, '21,603,288')}
_r = []
for y, (st, ap, au) in DEBT.items():
    f = FIN(y, 'Annual_Debt_Statement%'); quote(f, 1, st); quote(AUD[y], ap, au)
    _r.append((y, f'{num(st):.2f}', f'{num(au):.0f}', f'{num(st) - num(au):.2f}', f, 1, AUD[y], ap))
save('net_debt_by_source.csv', ['december_31', 'sworn_statement_net_debt', 'audit_net_debt', 'difference', 'statement_file', 'statement_page', 'audit_file', 'audit_page'], _r)
check('audit rise in 2025', num(DEBT[2025][2]) - num(DEBT[2024][2]), 7965498.0)
check('statement fall in 2025', round(num(DEBT[2024][0]) - num(DEBT[2025][0]), 2), 3644834.16)
A24 = FIN(2024, 'Annual_Debt_Statement%')
quote(A24, 1, '3,565,736.40'); quote(A24, 1, '21,866,423.12'); quote(A24, 1, '1/13/2025')
quote(A24, 4, 'Deficit in Revenues (Line 7 minus Line 1) $437,713.26')
quote(A24, 5, 'Acquisition of Land and Buildings and Structures Thereon $8,000,000.00')
check('utility debt counted', round(178286.82 * 20, 2), 3565736.40)
check('utility share of the drop', round(3565736.40 / 3644834.16 * 100), 98)
check('general debt change', round(21866423.12 - 21787325.36, 2), 79097.76)
quote(AUD[2024], 55, '382,111')
for y, p in ((2023, 55), (2024, 55), (2025, 54)):
    quote(AUD[y], p, 'in agreement with the Annual Debt Statement')
check('law: debt statement date', 'under oath, as of the last day of the preceding fiscal year' in law('N.J.S.A. 40A:2-40'), True)
check('ORD 3574 adopted', q("select distinct meeting_date from votes where measure_id='ORD 3574' order by 1")[-1][0], '2025-01-07')
quote('2025-05-06_minutes_BOC_Minutes_-_5-6-25_c1dd0a.pdf', 48, "That's less than $15 million")
# the plain-language budget forms
UF = lambda y: FIN(y, 'Adopted_User%')
ERR = [(2023, 8, '17,710,110.33', 'Pensions on the staffing page', '5,656,356.00', 'Pension lines in the adopted budget'),
       (2024, 8, '19,016,334.84', 'Pensions on the staffing page', '5,930,790.00', 'Pension lines in the adopted budget'),
       (2025, 9, '18,650,169.50', 'Pensions on the staffing page', '5,825,370.00', 'Pension lines in the adopted budget'),
       (2025, 16, '35,432,185.94', 'Net debt', '13,637,790.00', '2024 audit p.54'),
       (2025, 10, '226,044.00', 'Health cost for 63 retired couples', '2,260,944.00', '2026 form p.10'),
       (2021, 8, '25,234,434.71', 'Total staff cost', '32,821,822.71', 'Sum of the columns on the same page'),
       (2016, 10, '3,620,435.47', 'Unused leave owed', '1,936,673.88', 'Sum of the two funds on the same page')]
_r = []
for y, p, got, what, should, src in ERR:
    quote(UF(y), p, got); _r.append((y, UF(y), p, what, f'{num(got):.2f}', f'{num(should):.2f}', f'{num(got) - num(should):.2f}', src))
_r.append((2023, UF(2023), 10, 'Money set aside for unused leave (read from the page image)', '1698012.75', '1048012.75', '650000.00', '2022 audit p.34'))
save('budget_form_errors.csv', ['budget_year', 'form', 'page', 'item', 'printed', 'other_record', 'difference', 'where_the_other_figure_is'], _r)
quote(UF(2026), 9, '6,351,075.00'); quote(UF(2025), 10, '3,588.00'); quote(UF(2026), 10, '35,888.00'); quote(UF(2025), 16, '1,175.47')
quote(UF(2018), 8, '4,093,287.00')
check('2021 base pay left out', round(num('3,360,734.00') + num('4,226,654.00'), 2), 7587388.0)
for w in ('3,360,734.00', '4,226,654.00'): quote(UF(2021), 8, w)
check('2016 two funds', round(num('1,683,761.59') + num('252,912.29'), 2), 1936673.88)
for w in ('4,443,047.00', '1,487,743.00'): check('2024 pension line ' + w, any(w in page(FIN(2024, 'Adopted_Municipal_Budget%'), p) for p in (67, 68)), True)
for w in ('4,047,885.00', '1,382,760.00', '47,599.00', '178,112.00'): check('2023 pension line ' + w, any(w in page(FIN(2024, 'Adopted_Municipal_Budget%'), p) for p in (67, 68)), True)
check('2023 pension lines', 4047885 + 1382760 + 47599 + 178112, 5656356)
check('2024 pension lines', 4443047 + 1487743, 5930790)
B25 = '%s' % FIN(2025, 'Adopted_Municipal_Budget_b%')
for w in ('4,365,072.00', '1,460,298.00'): quote(B25, 59, w)
quote(B25, 17, '11,668,064.00')
for y, p in ((2024, 16), (2025, 18), (2026, 18)): quote(UF(y), p, 'Amount Paid Total $0.00')
for y, amt in ((2024, 79103.29), (2025, 58053.88), (2026, 79098.87)):
    check(f'Bloomfield {y}', paid("upper(vendor)='TOWNSHIP OF BLOOMFIELD' and meeting_date like ?", f'{y}%'), amt)
quote(UF(2025), 11, '12,060.53'); quote(UF(2025), 11, '137,880.97'); quote(UF(2024), 10, '1,068.50'); quote(UF(2024), 10, '7,639.50')
for y, t, p in ((2009, 'Adopted_Municipal%', 10), (2010, 'Adopted_Municipal%', 9), (2011, 'Introduced_Municipal%', 9)): quote(FIN(y, t), p, '2,016,510.12')
for y, t, p in ((2012, 'Adopted_Municipal_Budget_e%', 12), (2013, 'Adopted_Municipal%', 11), (2014, 'Adopted_Municipal%', 10)): quote(FIN(y, t), p, '2,341,691.43')
# unused leave: owed, set aside, paid out
LEAVE = {2016: (70, '2,140,920', 31, '1,931,478.14', 97, '170,942.48'), 2017: (71, '2,033,010', 32, '1,620,194.99', 99, '311,283.15'),
         2018: (71, '2,134,660', 32, '2,023,936.18', 103, '196,258.81'), 2019: (72, '1,887,905', 33, '1,738,315.08', 106, '541,621.10'),
         2020: (73, '2,237,760', 34, '1,505,120.13', 108, '233,194.95'), 2021: (74, '2,722,230', 34, '1,655,230.42', 109, '406,889.71'),
         2022: (74, '2,482,020', 34, '1,048,012.75', 107, '607,217.67'), 2023: (71, '2,771,955', 31, '1,098,794.01', 104, '449,218.74'),
         2024: (71, '2,462,041', 32, '1,288,610.99', 106, '310,183.02'), 2025: (70, '2,895,225', 31, '896,005.58', 105, '792,605.41')}
_r, _out = [], 0
for y, (p1, owed, p2, res, p3, out) in LEAVE.items():
    quote(AUD[y], p1, owed)
    for p, w in ((p2, res), (p3, out)):
        t = either(y, p); check(f'leave {y} p.{p}', w in t or w in t.replace(' ', ''), True)
    _out += num(out); _r.append((y, f'{num(owed):.0f}', p1, f'{num(res):.2f}', p2, f'{num(res) / num(owed) * 100:.0f}', f'{num(out):.2f}', p3, AUD[y]))
save('unused_leave_owed_and_reserved.csv', ['december_31', 'owed', 'owed_page', 'set_aside', 'set_aside_page', 'percent_covered', 'paid_out', 'paid_out_page', 'audit'], _r)
check('leave paid out in ten years', round(_out, 2), 4019415.04)
check('leave covered', [x[5] for x in _r], ['90', '80', '95', '92', '67', '61', '42', '40', '52', '31'])
check('leave rise in 2025', round((2895224.63 / 2462041.21 - 1) * 100), 18)
quote('2018-05-01_minutes_Minutes_bc0a0d.pdf', 15, '80 percent of it is fully funded. There is another 20 percent that we will fund over time')
quote('2018-09-04_minutes_Minutes_8fb05d.pdf', 4, "has since been struck. And it's back to the way that I believe it should have been from the beginning")
for y, p in ((2020, 164), (2021, 165), (2022, 163)): quote(AUD[y], p, 'are in accordance with New Jersey statutes regarding unused sick and vacation leave')
CAP = [('ORD 3385', '2018-06-19', '2018-06-19_ordinance_Ord_3385_Adopt_bc7fc8.pdf', 8, 'shall be capped at the level that is "in the bank" as of May 1, 2012', 'All non-union staff; those over $15,000 held at their May 1, 2012 level'),
       ('ORD 3393', '2018-10-02', '2018-10-02_ordinance_Ord_3393_Adopt_b7e5ea.pdf', 1, 'All non-union employees hired on or after May 21, 2010, shall have a cap of $15,000', 'Non-union staff hired on or after May 21, 2010'),
       ('ORD 3421', '2019-07-16', '2019-07-16_ordinance_Ord_3421_Adopt_7cb2b7.pdf', 1, 'Effective March 22, 2010, all non-union employees with $15,000 or less in accrued sick leave', 'Non-union staff with $15,000 or less on March 22, 2010'),
       ('ORD 3431', '2020-01-02', '2020-01-02_ordinance_Ord_3431_Adopt_9f13ae.pdf', 8, 'will be capped at $15,000.00 for employees hired after May 21, 2010', 'Employees hired after May 21, 2010')]
_r = []
for m, d, f, p, words, who in CAP:
    quote(f, p, words); vv = dict(q('select commissioner,vote from votes where measure_id=? and meeting_date=?', m, d))
    _r.append((m, d, who, sum(x == 'AYE' for x in vv.values()), ', '.join(k.title() for k, x in sorted(vv.items()) if x == 'ABSENT'), f, p))
    check('no 2007 law in ' + m, any(re.search(r'2007, ?c\. ?92', flat(t)) for t, in q('select text from pages where source_file=?', f)), False)
save('sick_pay_cap_ordinances.csv', ['ordinance', 'adopted', 'who_the_limit_covers', 'ayes', 'absent', 'source', 'page'], _r)
check('law: 2007 limit covers department heads', 'department heads' in law('N.J.A.C. 5:30-15.6'), True)
check('law: payouts by contract or ordinance', 'A provision in a local ordinance or enabling resolution' in law('N.J.A.C. 5:30-15.4'), True)
check('law: count of limited staff', 'that are subject to restrictions on accumulated absence compensation' in law('N.J.A.C. 5:30-15.3'), True)
# contracts past their limits
TOP = {'RES 133-17': 50000, 'RES 196-18': 50000, 'RES 15-19': 64200, 'RES 111-19': 1900, 'RES 152-19': 50000, 'RES 224-19': 23000, 'RES 181-20': 50000, 'RES 293-21': 50000}
_t, _a = paid("upper(vendor) like '%TOPOLOGY%'"), paid("po_number='24-00807' and upper(vendor) like '%ANTONELLI%'")
check('Topology', (sum(TOP.values()), _t, round(_t - sum(TOP.values()), 2)), (339100, 349452.15, 10352.15))
check('labor firm order', (_a, round(_a - 75000, 2)), (79782.5, 4782.5))
save('contracts_over_cap.csv', ['firm', 'orders', 'limits_voted', 'limit_total', 'paid', 'over', 'likely_innocent_answer'],
     [('Antonelli, Kantor and Rivera', '24-00807', 'RES 305-23', '75000.00', f'{_a:.2f}', f'{_a - 75000:.2f}', 'Some bills may belong to the earlier contract, which ended $11,545.00 under its limit'),
      ('Topology LLC', 'all orders since 2017', '; '.join(TOP), f'{sum(TOP.values()):.2f}', f'{_t:.2f}', f'{_t - sum(TOP.values()):.2f}', 'Developer escrow money may sit outside the limit')])

# ---------- nineteenth review: WATER_AND_BUILDING_PERMITS.md ----------
M107 = _one("select distinct source_file from pages where source_file like '2025-01-07_minutes%'")
quote(M107, 20, 'we\'re actually buying the asset -- the initial asset -- for about $2.8 million')
quote(M107, 20, "The remaining amount, $7 million, is what it's going to take to gut the building and completely renovate it")
quote(M107, 21, "we're saving about a million and a half to do it this way")
quote(M107, 21, 'the payments will be made upon benchmarks being completed')
quote('2025-01-09_news_20572.html', 1, 'for $9.8 million, including renovation costs and compliance with prevailing wage laws')
quote('2025-05-06_minutes_BOC_Minutes_-_5-6-25_c1dd0a.pdf', 75, "it's a fixed contract price that basically says")
quote('2025-05-06_minutes_BOC_Minutes_-_5-6-25_c1dd0a.pdf', 75, "which we're not required to do because it's a capital purchase")
quote('2025-05-06_minutes_BOC_Minutes_-_5-6-25_c1dd0a.pdf', 74, 'was there a triple bid')
quote('2025-09-02_news_21625.html', 1, 'On September 3, 2025, the Nutley Early Childhood Center will open its doors for the first time')
quote('2026-09-28_news_23287.html', 1, 'The $1.9 million in middle school renovations')
check('Tucci on the 777 purchase', sorted(q("select measure_id,vote from votes where meeting_date='2025-01-07' and commissioner like '%TUCCI%' and measure_id in ('RES 1-25','ORD 3574','ORD 3575')")), [('ORD 3574', 'ABSTAIN'), ('ORD 3575', 'ABSTAIN'), ('RES 1-25', 'ABSTAIN')])
with open(os.path.join(HERE, 'data', 'public_building_permits.csv'), newline='') as f: PB = list(csv.DictReader(f))
_s = lambda job: round(sum(float(r['declared_construction_cost']) for r in PB if r['job'].startswith(job)), 2)
check('777 permits', (len([r for r in PB if r['job'].startswith('777')]), _s('777')), (7, 1256000.0))
check('777 price left over', round(9800000 - 2800000 - _s('777')), 5744000)
_g = paid("po_number='26-00590' and upper(vendor) like '%GARGIULO%'")
check('chambers builder paid within its limit', (_g, _g <= 802000), (765003.78, True))
JOBS = [('Commission chambers', 802000.0, 105), ('Middle school', 1900000.0, 93),
        ('Heating and cooling', paid("po_number='21-02818' and upper(vendor) like '%ADVANCED%'"), 88), ('Library', paid("po_number='23-00726' and upper(vendor) like '%ADVANCED%'"), 23), ('777', 7000000.0, 18)]
for job, cost, share in JOBS: check('permit share: ' + job, round(_s(job) / cost * 100), share)
check('contract totals used', (JOBS[2][1], JOBS[3][1]), (1188205.0, 800000.0))
check('777 cost at the library rate', round(_s('777') / (_s('Library') / 800000) / 1e6, 1), 5.4)
quote(_one("select distinct source_file from pages where source_file like '2025-12-31_resolution%' and page_number=4"), 4, 'in an amount not to exceed $802,000.00')
for y, f in ((2023, '2023-06-23_news_17458.html'), (2024, '2024-06-21_news_19526.html')): quote(f, 1, 'our drinking water is safe and meets all federal and state requirements')
# no Township record posted since 2018 names the federal orders or their subjects (the town-wide storm plan is mentioned in 2015-2016)
_w = ('risk and resilience', 'emergency response plan', 'UCMR', 'unregulated contaminant')
check('no posted record on the federal orders', q("select source_file,page_number from pages where source_file>='2018' and source_file not like 'N.J.%' and (" + ' or '.join(['text like ?'] * len(_w)) + ')', *[f'%{k}%' for k in _w]), [])
days = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
with open(os.path.join(HERE, 'data', 'water_violations.csv'), newline='') as f: WV = {r['epa_violation_id']: r for r in csv.DictReader(f)}
check('water notices', (len(WV), days(WV['5045']['public_notice_requested'], '2024-09-20'), days(WV['5048']['public_notice_requested'], '2024-09-05'), WV['5054']['public_notice_received'], WV['5055']['epa_status']), (35, 364, 220, '', 'Unaddressed'))
check('missed corrosion tests, every half-year since July 2021', sorted(r['period_start'] for r in WV.values() if r['subject'] == 'Lead and copper' and r['kind'].startswith('Missed') and r['period_start'] >= '2021-07-01' and r['period_start'][5:] in ('01-01', '07-01')),
      [f'{y}-{m}-01' for y in range(2021, 2026) for m in ('01', '07') if (y, m) != (2021, '01')])
check('roof payment', q("select meeting_date,amount from payments where po_number='26-01296'"), [('2026-05-05', 393000.0)])
check('roof permit gaps', (days('2026-03-03', '2026-09-29'), days('2026-05-05', '2026-09-29')), (210, 147))
check('2021 federal spending (page scanned sideways, text stored backwards)', '196,744.60'[::-1] in page(AUD[2021], 149), True)
check('training company', paid("upper(vendor) like '%STREET COP%'"), 5526.0)

# ---------- twentieth review: PARTY_COMMITTEES_AND_SOURCES.md ----------
O3403 = '2018-12-04_ordinance_Ord_3403_Adopt_becc10.pdf'
quote(O3403, 3, 'to any Township of Nutley or County of Essex political committee or political party committee')
quote(O3403, 4, '$300 per calendar year to a political committee or political party committee of the; Township of Nutley (ii) $500 maximum')
quote('2024-01-16_minutes_BOC_Minutes_-_1-16-24_68f889.pdf', 11, "it's eliminating redundancy")
quote('2023-12-19_ordinance_BOC_Ord_3539_Intro_5d81f3.pdf', 1, 'the Local Finance Board has directed municipalities to repeal')
check('ORD 3539 votes', sorted(q("select action,vote,count(*) from votes where measure_id='ORD 3539' group by 1,2")), [('adoption', 'ABSENT', 1), ('adoption', 'AYE', 4), ('introduction', 'AYE', 5)])
check('19:5-2 members', 'shall consist of the elected members of the county committee resident in the respective municipalities' in law('N.J.S.A. 19:5-2'), True)
check('no-bid test names only candidate committees now', [w in law('N.J.S.A. 19:44A-20.5').split('4. Notwithstanding', 1)[1] for w in ('candidate committee of any person', 'committee of a political party')], [True, False])
U26, M26 = '2026-01-20_resolution_BOC_Resolutions_-_1-20-26_db6ec7.pdf', '2026-01-20_minutes_BOC_Minutes_-_1-20-26_f16d49.pdf'
quote(U26, 6, 'was the most advantageous for the Township'); quote(M26, 24, 'is the better bidder based on the prices')
quote(M26, 25, "it would be subject to the adoption of the '26 budget"); quote(U26, 7, 'Not to exceed $168,500')
check('better bidder not in the signed packet', q("select page_number from pages where source_file=? and lower(text) like '%better bidder%'", U26), [])
check('most advantageous never said aloud', q("select page_number from pages where source_file=? and lower(text) like '%most advantageous%'", M26), [])
quote('2024-06-06_resolution_06.06.24_RESOLUTIONS_cae380.pdf', 7, 'Turnout Uniforms is the better bidder based on their prices')
quote('2024-12-03_resolution_BOC_Resolutions_-_12-3-24_190284.pdf', 14, 'Turnout Uniforms is the better bidder based on their prices')
check('no payments to Norris McLaughlin', paid("upper(vendor) like '%NORRIS%LAUGHLIN%'"), 0)
with open(os.path.join(HERE, 'data', 'party_committee_overlap.csv'), newline='') as f: PC = list(csv.DictReader(f))
with open(os.path.join(HERE, '..', 'reference', 'board_rosters.csv'), newline='') as f:
    _pb = [r['person_name'].split()[-1].strip() for r in csv.DictReader(f) if r['body'] == 'Planning Board' and (r['term_end'] or '') >= '2026-12-24' and 'Attorney' not in r['role'] and 'Recording' not in r['role']]
check('Planning Board names and party ballots', (len(_pb), len([r for r in PC if 'Planning Board' in r['public_role'] and 'until December 2025' not in r['public_role']])), (12, 7))
with open(os.path.join(HERE, 'data', 'older_repo_sources_checked.csv'), newline='') as f: OS = [r['result'] for r in csv.DictReader(f)]
check('older repo sources', [OS.count(k) for k in ('Already on file', 'Already used', 'New and checked', 'Not opened', 'Gone')], [30, 2, 12, 4, 1])

# ---------- twenty-first review: HEALTH_COSTS_AND_AMBULANCE_BILLING.md ----------
# QQQQ ambulance billing
J20 = '2020-07-21_minutes_Minutes_c07e39.pdf'
quote(J20, 35, 'We were being quoted 6 to 7 percent'); quote(J20, 35, 'Commissioner Petracco called our chief, furious')
quote(J20, 36, 'does so much for the town, and this is an election year, and that we could not switch billing providers')
quote(J20, 36, 'this billing agency finally did come down to 9 percent'); quote(J20, 41, 'stop making things up because you want to smear me')
quote(J20, 41, 'bring the person that I said it to and bring them to the meeting'); quote(J20, 43, "But you're also an employee, right?")
A21, M21 = '2021-04-06_resolution_BOC_Resolutions_-_4-6-21_329f5a.pdf', '2021-05-04_resolution_BOC_Resolutions_-_5-4-21_f917d0.pdf'
quote(A21, 12, 'is currently utilizing Revenue Guard'); quote(A21, 12, 'replies to this RFP are due in Municipal Clerk\'s Office on April 7, 2021')
quote(M21, 4, 'as a non-fair and open contract'); quote(M21, 4, 'is May 4, 2021 through May 4, 2022 and may be extended as approved by this governing body')
quote(M21, 5, 'Amount: $75,000.00')
check('billing measures since 2021', sorted({m for m, in q("select measure_id from agenda_items where meeting_date>='2021-01-01' and (lower(description) like '%ambulance%billing%' or lower(description) like '%revenue guard%' or lower(description) like '%coronis%' or lower(description) like '%ems billing%')")}), ['RES 111-21', 'RES 67-21', 'RES 78-21'])
check('billing firm not named outside bill lists after May 2021', q("select count(*) from pages where source_file>'2021-05-05' and source_file<'2027' and source_file not like '%ill_%ist%' and (lower(text) like '%coronis%' or lower(text) like '%revenue guard%')"), [(0,)])
check('no gift from the billing firm', q("select count(*) from campaign_contributions where upper(coalesce(employer,'')||' '||contributor) like '%REVENUE GUARD%' or upper(coalesce(employer,'')||' '||contributor) like '%CORONIS%'"), [(0,)])
_co = dict(q("select substr(meeting_date,1,4),round(sum(amount),2) from payments where upper(vendor) like '%CORONIS%' group by 1"))
check('billing firm paid', round(sum(_co.values()), 2), 320025.60)
check('billing firm paid after May 4, 2022', paid("upper(vendor) like '%CORONIS%' and meeting_date>'2022-05-04'"), 291578.50)
check('competitive contracting list', 'n. Emergency medical billing services' in law('N.J.S.A. 40A:11-4.1'), True)
check('contract length', 'shall be awarded for a period not to exceed 24 consecutive months' in law('N.J.S.A. 40A:11-15'), True)
# The database skips some sideways audit pages. Where the PDFs are present (data/pdfs, not in git), read those pages directly.
APDF = {y: j.result() for y, j in _AJOBS.items()}   # started at the top, because they take a while
if None in APDF.values(): print('note: audit PDFs not present, so the figures on sideways audit pages were not rechecked')
SKIPPED = [0]
def in_audit(y, label, *amounts):   # every amount is printed on one line that starts with the label
    if APDF[y] is None: SKIPPED[0] += 1
    else:
        check(f'{label} {y}', any(label in l and all(f'{a:,.2f}' in l for a in amounts) for l in APDF[y].split('\n')), True)
_ems = {2021: 246605.28, 2022: 718832.92, 2023: 727916.87, 2024: 746283.07, 2025: 735389.31}
for y, v in _ems.items(): in_audit(y, 'Emergency Management Services Transportation Billing', v)
save('ambulance_billing.csv', ['year', 'ambulance_income_in_audit', 'paid_to_billing_firm', 'paid_as_percent_of_income', 'vote_found_naming_the_firm'],
     [(y, f'{_ems[y]:.2f}' if y in _ems else 'not audited yet', f"{_co[str(y)]:.2f}", f'{100*_co[str(y)]/_ems[y]:.1f}' if y in _ems else '', 'RES 78-21 and RES 111-21 (as Revenue Guard)' if y == 2021 else 'none') for y in range(2021, 2027)])
check('2022-2025 rate', (round(sum(_co[str(y)] for y in range(2022, 2026)), 2), round(100*sum(_co[str(y)] for y in range(2022, 2026))/sum(_ems[y] for y in range(2022, 2026)), 1)), (249975.50, 8.5))

# RRRR and SSSS health insurance budget: the audits' Group Insurance lines
def _gi(y):  # (adopted, modified, charged, reserved) rows, then the prior year's (opening, after transfers, paid, lapsed) rows
    out = []
    for t, in q('select text from pages where source_file=? order by page_number', AUD[y]):
        for m in re.finditer(r'Group Insurance Plan for Employees(?: \(P\. ?L\. ?2007, C\. ?62\))?((?:\s+[\d,]+\.\d\d)+)', t): out.append([num(x) for x in m.group(1).split()])
    return out
HB = {2016: (7006400.00, 6921700.00, 204399.20, 23105.50), 2017: (7387857.00, 7356707.00, 667915.59, 34165.40), 2018: (7387857.00, 7324657.00, 834866.28, 33468.41),
      2019: (6758375.00, 6687375.00, 1097852.62, 30320.80), 2020: (6626261.00, 6460261.00, 1243644.10, 49510.70), 2021: (6312000.00, 6075500.00, 476729.30, 29651.40),
      2022: (6527493.00, 6366493.00, 137363.67, 129626.90), 2023: (8017910.00, 7971385.15, 478399.79, 28000.00), 2024: (8652769.60, 8397159.60, 802928.66, 213495.23)}
_all = {y: {v for row in _gi(y) for v in row} for y in range(2017, 2026)}
GI = 'Group Insurance Plan for Employees'
for y, (a, b, c, d) in HB.items():   # 2016, 2023 and 2024 are sums of the lines inside and outside the spending cap
    if y in range(2017, 2023): in_audit(y, GI, a, b)
    if y in range(2016, 2024): check(f'health reserve {y}', (c in _all[y + 1], d in _all[y + 1]), (True, True))
in_audit(2016, GI, 6891481.00, 6806781.00); in_audit(2023, GI, 7107968.00, 7061443.15); in_audit(2023, GI, 909942.00)
in_audit(2024, GI, 8380160.60, 8124550.60); in_audit(2024, GI, 272609.00); in_audit(2025, GI, 9925764.00, 9428330.68, 751810.35)
check('2024 reserves', all(v in _all[2025] for v in (624505.04, 178423.62, 35075.03, 178420.20)), True)
check('2024 sums', (round(8380160.60 + 272609, 2), round(8124550.60 + 272609, 2), round(624505.04 + 178423.62, 2), round(35075.03 + 178420.20, 2)), HB[2024])
_final = {y: round(b - c + d, 2) for y, (a, b, c, d) in HB.items()}; _final[2025] = round(9428330.68 - 770000, 2)
_adopt = {y: v[0] for y, v in HB.items()}; _adopt[2025] = 9925764.00
_left = {y: round(_adopt[y] - _final[y], 2) for y in _adopt}
check('left over in 2025', _left[2025], 1267433.32); check('left over 2016-2025', round(sum(_left.values()), 2), 7755873.04)
check('2025 leftover beats the levy rise', _left[2025] > 1047990.92, True)
S26 = '2026-04-21_resolution_BOC_Resolutions_-_4-21-26_e29a85.pdf'
quote(S26, 2, 'Group Insurance Plans O/E 5-01- -526-200 770,000.00'); quote(S26, 1, '750,000.00')
for src, p, w in (('2025-11-05_resolution', 12, '$150,000.00'), ('2025-12-02_resolution', 6, '90,000.00'), ('2025-12-16_resolution', 19, '$89,000.00'), ('2025-12-31_resolution', 1, '$168,433.32')):
    f = _one('select source_file from pages where source_file like ? order by source_file limit 1', src + '%'); quote(f, p, w)
check('2025 in-year moves', (round(150000 + 90000 + 89000 + 168433.32, 2), round(9925764.00 - 9428330.68, 2)), (497433.32, 497433.32))
M17 = '2017-03-10_minutes_Minutes_911e62.pdf'
quote(M17, 18, 'group insurance increase $466,000'); quote(M17, 19, 'The rate actually came down'); quote(M17, 19, "there's also an anticipation in the event that someone has a child")
quote('2025-05-06_minutes_BOC_Minutes_-_5-6-25_c1dd0a.pdf', 59, 'You had extraordinary increases in health insurance')
_ex = {2023: 1247833, 2024: 432967, 2025: 1209191, 2026: 3224489}
for y, base, rate in ((2023, 6366493.00, .196), (2024, 8017910.00, .054), (2025, 8397159.60, .144), (2026, 9428330.68, .342)): check(f'cap formula {y}', round(base * rate), _ex[y])
CAPS = {2022: ('Certified_Municipal', 23), 2023: ('Adopted_Municipal', 21), 2024: ('Adopted_Municipal', 25), 2025: ('Adopted_Municipal', 18), 2026: ('Adopted_Municipal', 12)}
_cancel = {2021: 64883.89, 2022: 2337.57, 2023: 4605.81, 2024: 3523.18, 2025: 0.51}; _ded = {2022: 64884, 2023: 2337, 2024: 4605, 2025: 4030, 2026: 1}
for y, (kind, p) in CAPS.items():
    f = next(x for x, in q("select distinct source_file from pages where source_file like ? and source_file not like '%Presentation%'", f'undated_financial_{y}_{kind}_Budget%'))
    quote(f, p, f'{_ded[y]:,}.00')
    if y in _ex: quote(f, p, f'{_ex[y]:,}.00')
for y, v in _cancel.items(): in_audit(y, 'Total Municipal Debt Service Excluded from "CAPS"', v)
quote(FIN(2025, 'Adopted_Municipal_Budget_b%'), 17, '11,668,064'); quote(FIN(2025, 'Adopted_Municipal_Budget_b%'), 17, '10,193,064')
check('unspent exclusions law', 'Any cancelled or unexpended appropriation for any exclusion' in law('N.J.S.A. 40A:4-45.45'), True)
quote(FIN(2026, 'Adopted_Municipal_Budget_7%'), 11, '1,900,898')
check('levy cap law wording', 'actual increase in total health care costs' in law('N.J.S.A. 40A:4-45.45'), True)
quote('2026-05-08_news_22772.html', 1, 'The most significant factor driving the cost increase')
quote(M17, 18, 'Medicare went up 25 percent')
check('2025 line rise and cost rise', (round(_adopt[2025] - _adopt[2024], 2), round(_final[2025] - _final[2024], 2)), (1272994.40, 850604.51))
check('future room if deducted', 1900898 - (1209191 - 1), 691708)
save('health_insurance_budget.csv', ['year', 'adopted_budget', 'final_cost', 'not_needed', 'percent_not_needed', 'tax_cap_exclusion_claimed', 'next_year_worksheet_deduction', 'debt_service_cancelled_that_year'],
     [(y, f'{_adopt[y]:.2f}', f'{_final[y]:.2f}', f'{_left[y]:.2f}', f'{100*_left[y]/_adopt[y]:.1f}', _ex.get(y, 182265 if y == 2022 else ''), _ded.get(y + 1, ''), _cancel.get(y, '')) for y in sorted(_adopt)])

# TTTT elected officials' coverage
quote(UF(2026), 10, '($4,823.62)'); quote(UF(2026), 10, '$135,733.94'); quote(UF(2026), 9, '$11,750.00'); quote(UF(2025), 10, '($148.57)'); quote(UF(2025), 10, '$103,747.43'); quote(UF(2025), 9, '$65,560.00'); quote(UF(2024), 9, '$86,138.47'); quote(UF(2024), 8, '$65,560.00')
_band = lambda s, m, f: round(round(s * .045, 2) + round(m * .035, 2) + round(f * .03, 2), 2)
EC = [(2021, 11270.64, 22541.28, 31445.04, 2239.47), (2024, 15405.84, 30811.56, 42982.20, 3061.13), (2025, 17944.00, 35888.00, 50064.00, 148.57), (2026, 24275.88, 48551.88, 67729.80, 4823.62)]
check('lowest band', [_band(*r[1:4]) for r in EC], [2239.47, 3061.13, 3565.48, 4823.62])
check('one pay period of 24', round(3565.48 / 24, 2), 148.56)
check('officials share', round(100 * 4823.62 / (24275.88 + 48551.88 + 67729.80), 1), 3.4); check('employees share', round(100 * 2531011.31 / (1505104.56 + 695262.72 + 2136282.72 + 5079735.00), 1), 26.9)
_l = law('N.J.S.A. 52:14-17.26'); check('35 hours or covered since 2010', ('full-time appointive or elective officer whose hours of work are fixed at 35 or more per week' in _l, 'on that effective date and continuously thereafter' in _l), (True, True))
_c = law('N.J.S.A. 52:14-17.28c'); check('contribution bands', all(w in _c for w in ('less than $25,000 shall pay 3 percent', 'less than $20,000 shall pay 4.5 percent', 'less than $25,000 shall pay 3.5 percent')), True)
check('in office since 2008', sorted({p for p, in q("select person from member_offices where start_date<='2010-05-21' and person in (select person from member_offices where end_date is null)")}), ['Alphonse Petracco', 'Joseph P. Scarpelli', 'Mauro G. Tucci', 'Thomas J. Evans'])
quote(M17, 19, 'the part-timers are still receiving benefits here'); quote(M17, 24, 'We never set the')
save('elected_officials_health_coverage.csv', ['budget_year', 'officials_covered', 'total_premium', 'paid_by_officials', 'paid_by_township', 'share_paid_by_officials_percent', 'lowest_State_band_would_be'],
     [(y, 3, f'{s+m+f:.2f}', f'{c:.2f}', f'{s+m+f-c:.2f}', f'{100*c/(s+m+f):.1f}', f'{_band(s, m, f):.2f}') for y, s, m, f, c in EC])

# UUUU vendors over the State bid limit only when small orders are added up
_lim = lambda y: 53000 if y >= 2026 else 44000 if y >= 2021 else 40000
rows = []
for name, pat in (('National Fuel Oil', '%NATIONALFUEL%'), ('Coronis Health RCM (ambulance billing)', '%CORONIS%'), ('Setcon Industries', '%SETCON%'), ('Viola Brothers', '%VIOLA BRO%'), ('Morton Salt', '%MORTON SALT%')):
    ys = q("select cast(substr(meeting_date,1,4) as int),round(sum(amount),2),count(*) from payments where (upper(vendor) like ? or replace(upper(vendor),' ','') like ?) and meeting_date>='2016' group by 1", pat, pat)
    big = _one("select max(s) from (select sum(amount) s from payments where (upper(vendor) like ? or replace(upper(vendor),' ','') like ?) and meeting_date>='2016' group by po_number)", pat, pat)
    check(f'{name} on an agenda', _one("select count(*) from agenda_items where replace(upper(description),' ','') like ?", pat.replace(' ', '')), 0)
    over = [y for y, a, n in ys if a > _lim(y)]
    rows.append((name, f'{sum(a for y, a, n in ys):.2f}', sum(n for y, a, n in ys), f'{big:.2f}', len(over), f'{max(a for y, a, n in ys):.2f}'))
save('small_orders_large_totals.csv', ['vendor', 'paid_2016_2026', 'payments', 'largest_single_order', 'years_over_State_bid_limit', 'highest_year'], rows)
check('fuel', (rows[0][1], rows[0][2], rows[0][4], rows[0][3]), ('3529084.19', 649, 11, '27315.94'))
quote('2015-12-01_minutes_Minutes_413703.pdf', 64, 'National Fuel')

# VVVV yearly bank plan
check('bank plan law', 'shall be approved annually by majority vote of the governing body' in law('N.J.S.A. 40A:5-14'), True)
_bp = sorted({s[:4] for s, in q("select distinct source_file from pages where source_file>='2016-06' and source_file<'2027' and (lower(text) like '%cash management plan%' or lower(text) like '%bank depositories%' or lower(text) like '%designate as a depository%')")})
check('bank plan years found', _bp, ['2020', '2024', '2026'])

# ---------- twenty-second review: STATE_CHECKLIST_LEAD_AND_HOUSING.md ----------
# Figures from State, federal and Census files are typed in; only the Township side is rechecked.
# WWWW repeated audit advice
A15 = 'undated_financial_2015_Audit_1d28e2.pdf'
quote(A15, 155, '2a, 3a and 5a are included in the current year recommendations')
quote(AUD[2016], 155, '2a and 3a are included in the current year recommendations'); quote(AUD[2016], 155, 'It is recommended that a Water Utility Collector be appointed')
quote(AUD[2016], 154, 'all older unexpended improvement authorizations continue to be reviewed'); quote(AUD[2016], 154, 'assigned but not issued tickets and special complaints over six months old')
quote(AUD[2017], 157, '2a and 3a are included in the current year recommendations la, 2a and 4a')
quote(AUD[2018], 158, 'the unresolved portion of recommendation 1b are included in the current year audit report')
quote(AUD[2019], 159, 'the unresolved portion of recommendation 1b are included in the current year audit report')
quote(AUD[2024], 166, '1. The Township continue to implement the full capacity of the financial technology system'); quote(AUD[2024], 166, '2. The Township prepare a separate billing analysis')
BP19 = '2019-10-15_report_2019_Best_Practices_Inventory_a44b98.pdf'
quote(BP19, 4, 'Did Not Answer No'); quote(BP19, 14, 'the developer, Prism, has agreed to')
quote('2017-11-08_minutes_Minutes_971b6e.pdf', 10, 'we have exceeded the minimum requirement')
quote('2025-10-21_minutes_BOC_Minutes_-_10-21-25_da84a1.pdf', 17, 'We scored a 40 on it, and the minimum score was 32'); quote('2025-10-21_minutes_BOC_Minutes_-_10-21-25_da84a1.pdf', 17, "we've consistently operated above the minimum")
quote('2024-10-15_minutes_BOC_Minutes_-_10-15-24_2fedb3.pdf', 9, 'our score was forty-one and a half')
quote('2018-11-20_minutes_Minutes_ed21be.pdf', 39, 'We achieved an 87 percent'); check('87 percent is 53 of 61: 38 yes, 10 not applicable and 5 prospective', (38 + 10 + 5, round(100 * 53 / 61)), (53, 87))
quote(FIN(2016, 'Adopted_User%'), 9, '$31,343.40 $62,686.80'); quote(FIN(2018, 'Adopted_User%'), 9, 'Subtotal 3.00 $80,099.06 3.00 $80,131.24'); quote(FIN(2017, 'Adopted_User%'), 8, '$80,131.00')
quote('undated_financial_2017_Adopted_Municipal_Budget_90aa5f.pdf', 11, '179,300.00'); quote('undated_financial_2017_Adopted_Municipal_Budget_90aa5f.pdf', 11, '2,468,330.00')
check('2017 aid at risk', (179300 + 2468330, round((179300 + 2468330) * .05 * .25, 2)), (2647630, 33095.38))
quote('2012-09-18_minutes_Minutes_25af1c.pdf', 41, 'vehicle use policy prohibiting personal use'); quote('2013-11-07_minutes_Minutes_421ac4.pdf', 88, 'vehicle use policy prohibiting personal use')
check('vehicle policy pages', q("select distinct source_file from pages where source_file not like 'N.J.%' and (lower(text) like '%vehicle use policy%' or lower(text) like '%vehicle policy%') order by 1"), [('2012-09-18_minutes_Minutes_25af1c.pdf',), ('2013-11-07_minutes_Minutes_421ac4.pdf',), (BP19,)])
save('state_checklist_answers.csv', ['checklist_year', 'question', 'topic', 'answer_in_State_file', 'what_the_record_shows', 'record', 'effect_on_score'], [
 (2016, 'Q10', 'audit findings not repeated (2014 to 2015)', 'Yes', 'four recommendations carried over', '2015 audit p.155', '23 to 22; minimum 22'),
 (2017, 'Q9', 'audit findings not repeated (2015 to 2016)', 'Yes', 'three recommendations carried over', '2016 audit p.155', '21 to 20; minimum 21'),
 (2017, 'Q17', 'part-time elected officials kept off the health plan', 'Yes', 'three elected officials covered', '2018 adopted user-friendly budget p.9, prior-year columns', '20 to 19; minimum 21'),
 (2018, 'Q10', 'audit findings not repeated (2016 to 2017)', 'Yes', 'three recommendations carried over', '2017 audit p.157', '53 to 52; minimum 46'),
 (2018, 'Q52', 'part-time elected officials kept off the health plan', 'Yes', 'three elected officials covered', '2018 adopted user-friendly budget p.9', '52 to 51; minimum 46'),
 (2019, 'Q18', 'audit findings not repeated (2017 to 2018)', 'Yes', 'one recommendation and part of another carried over', '2018 audit p.158', 'still above the minimum'),
 (2021, 'Q24', 'audit findings not repeated (2018 to 2019)', 'Yes', 'one recommendation and part of another carried over', '2019 audit p.159', 'still above the minimum'),
 (2022, 'Q30', 'audit findings not repeated (2020 to 2021)', 'Yes', 'correct; the 2021 audit made none', '2021 audit', 'none'),
 (2025, 'Q20', 'audit findings not repeated (2023 to 2024)', 'N/A', 'the 2024 audit made two recommendations', '2024 audit p.166', 'still above the minimum'),
 (2025, 'Q3', 'budget adopted by the extended date', 'Yes', 'adopted June 17, 2025; next regular meeting after April 30 was May 6', 'RES 163-25', 'still above the minimum'),
 ('2021-2023', 'Q16, Q37, Q47', 'anti-nepotism policy set by ordinance', 'Yes', 'a policy is cited, but no ordinance found', 'agendas October 2020 to October 2023', 'still above the minimum'),
 ('2020-2022', 'Q21, Q15, Q20', 'old project balances reviewed', 'Yes', 'audits for 2020 to 2024 each suggest a review', 'audits', 'still above the minimum')])
# AAAAA smaller answers
for y, p in ((2020, 164), (2021, 165), (2022, 163), (2023, 161), (2024, 164)): quote(AUD[y], p, 'We suggest that the Township review these various older improvement authorizations')
check('2025 budget adopted', q("select distinct meeting_date from votes where measure_id='RES 163-25'"), [('2025-06-17',)])
check('regular meeting after April 30, 2025', _one("select min(meeting_date) from agenda_items where meeting_date>'2025-04-30'"), '2025-05-06')
check('no nepotism ordinance on an agenda', _one("select count(*) from agenda_items where lower(description) like '%nepotism%'"), 0)
quote('2024-08-06_resolution_BOC_Resolutions_-_8-6-24_860c2d.pdf', 22, 'Nepotism and Conflict of Interest Policy') if 'Nepotism and Conflict of Interest Policy' in page('2024-08-06_resolution_BOC_Resolutions_-_8-6-24_860c2d.pdf', 22) else quote('2024-08-06_resolution_BOC_Resolutions_-_8-6-24_860c2d.pdf', 21, 'Nepotism and Conflict of Interest Policy')

# XXXX lead inspections
quote('2023-07-06_minutes_BOC_Minutes_-_7-6-23_81eb37.pdf', 19, 'to offset the cost of lead investigations in homes')
quote('2023-07-06_resolution_BOC_Resolutions_-_7-6-23_435701.pdf', 1, 'must hire a lead evaluation contractor')
quote(AUD[2025], 102, 'Lead Program 28,500.00 28,500.00')
check('no lead firm paid', _one("select count(*) from payments where meeting_date>='2022-07-01' and (upper(vendor) like '%LEAD %' or upper(vendor) like '%LEW ENV%' or upper(vendor) like '%LEAD-%')"), 0)
_older = {'1960-1979': (26, 328), '1940-1959': (136, 472), '1939 or earlier': (150, 419)}   # one home; two to four homes
check('older small-building rentals', (sum(a + b for a, b in _older.values()), 907 + 977 + 753), (1531, 2637)); check('share inspected', round(100 * 121 / 1531), 8)
save('lead_inspection_answers.csv', ['checklist_year', 'own_inspection_agency', 'contractor_retained', 'visual_inspections_since_2022', 'lead_safe_certificates_since_2022', 'all_turnover_units_inspected', 'twenty_dollar_fee_collected'], [
 (2022, 'No local agency', 'No', 0, 6, 'Yes, if an application was requested', 'not asked'), (2023, 'UCC Construction Code Enforcement', 'Yes', 20, 0, 'Yes', 'not asked'),
 (2024, 'No local agency', 'N/A: currently in the process to retain one', 78, 0, 'Yes', 'Prospective'), (2025, 'No local agency', 'No', 121, 121, 'Yes', 'No')])

# YYYY the 65 affordable apartments
R98 = '2024-04-16_resolution_BOC_Resolutions_-_4-16-24_a5d86e.pdf'
quote(R98, 9, 'the primary funding sources for this development are tax credits'); quote(R98, 9, 'on or about May 1, 2024'); quote(R98, 9, 'after conducting due diligence, the Township has selected a qualified developer'); quote(R98, 10, 'no more than $500,000.00')
quote('2018-10-16_minutes_Minutes_430bd8.pdf', 45, 'our only obligation is the 55 units on that site')
quote('2024-05-01_planning_board_Planning_Board_minutes_PB_Minutes_-_5-1-24_923f63.pdf', 2, 'Consent Order dated April 18, 2024'); quote('2025-05-06_minutes_BOC_Minutes_-_5-6-25_c1dd0a.pdf', 83, 'I have every expectation that we will, we will move on that')
quote('2025-06-10_news_21305.html', 1, 'includes provisions for affordable housing')
check('RES 57-24 vote', len(aye('RES 57-24')), 5); check('RES 98-24 votes on file', _one("select count(*) from votes where measure_id='RES 98-24'"), 0)
check('no minutes for April 16, 2024', _one("select count(*) from pages where source_file like '2024-04-16_minutes%'"), 0)
save('housing_tax_credit_lists.csv', ['State_round', 'applicant_projects_listed', 'Nutley_or_Kingsland_Street_listed', 'lists_read'], [
 ('2024', 10, 'no', 'applicants, points, ranking, reservations; application letter F is missing from the list'), ('2025 spring', 6, 'no', 'applicants, points, ranking, reservations'),
 ('2025 fall', 18, 'no', 'applicants, points, ranking, reservations'), ('2026 spring', 23, 'no', 'applicants, points, ranking, reservations')])

# ZZZZ opioid settlement money
_ov = {'RES 344-22': ('2022-12-06_resolution_BOC_Resolutions_-_12-6-22_567e8e.pdf', 12, 11796.50), 'RES 314-24': ('2024-11-07_resolution_BOC_Resolutions_-_11-7-24_307a8a.pdf', 17, 69437.92),
       'RES 178-25': ('2025-07-01_resolution_BOC_Resolutions_-_7-1-25_0359db.pdf', 17, 20759.20), 'RES 200-26': ('2026-08-04_resolution_BOC_Resolutions_-_8-4-26_ab53d1.pdf', 20, 16504.14)}
for f, p, a in _ov.values(): quote(f, p, f'{a:,.2f}')
check('opioid votes', round(sum(a for f, p, a in _ov.values()), 2), 118497.76)
quote(AUD[2023], 13, 'National Opioids Settlement 10,718.63'); quote(AUD[2023], 13, 'National Opioids Settlement 19,352.69'); quote(AUD[2024], 96, 'National Opioids Settlement 69,437.92 50,085.23 19,352.69')
quote(AUD[2025], 95, 'National Opioids Settlement 20,759.20'); quote(AUD[2025], 102, '15,806.89'); quote(AUD[2025], 102, 'Prior Years 10,718.63 10,718.63'); quote(AUD[2025], 103, 'National Opioids Settlement 14,662.30')
check('received by December 2025', round(11796.50 + 19352.69 + 50085.23 + 20759.20 + 14662.30, 2), 116655.92); check('spent by end of 2023', round(11796.50 - 10718.63, 2), 1077.87)
check('State totals fall', round(146651.64 - 118497.74, 2), 28153.90)
save('opioid_money.csv', ['State_report_through', 'received_in_period', 'total_received_since_2022', 'spent_in_period', 'unspent_reported', 'audits_total_received_by_December_2025'], [
 ('2023-06-30', '', '24137.67', '0.00', '', ''), ('2024-06-30', '50664.31', '74801.98', '0.00', '66946.75', ''),
 ('2025-06-30', '71849.66', '146651.64', '10718.63', '61131.03', '116655.92'), ('2026-06-30', '18006.42', '118497.74', '21308.97', '85266.16', '')])

# ---------- twenty-third review: DISTRESS_AID_AND_CLOSED_SESSIONS.md ----------
# Words and amounts from the State aid applications are typed in; only the Township side is rechecked.
# BBBBB hotel bills in the 24 months before each application
_H = ('HOTEL', 'CASINO', 'RESORT', 'BORGATA', 'CAESAR', 'HARRAH', 'TROPICANA', 'SHERATON', 'MARRIOTT', 'HILTON', 'HOLIDAY INN', 'GOLDEN NUGGET', 'HYATT', 'WYNDHAM')
_hot = [(d, po, a, v, f, p) for d, po, a, v, f, p in q("select meeting_date,po_number,amount,vendor,source_file,page_number from payments where meeting_date between '2016-01-01' and '2021-12-31' and (" + ' or '.join(f"upper(vendor) like '%{w}%'" for w in _H) + ") order by 1,2")]
_min = [('2014-05-06_minutes_Minutes_65b708.pdf', 145, '14-00892', 'CEAN PLACE RESORT', 781.92), ('2014-08-05_minutes_Minutes_dc8469.pdf', 176, '14-02072', 'GRAND HOTEL', 738), ('2015-02-03_minutes_Minutes_ccfca6.pdf', 151, '14-04597', 'LAQUINTA HOTEL', 207),
 ('2015-07-21_minutes_Minutes_fe5eee.pdf', 46, '15-01862', 'THE GRAND HOTEL', 760), ('2015-10-06_minutes_Minutes_d32387.pdf', 196, '15-02765', 'BORGATA CASINO', 1020), ('2015-10-06_minutes_Minutes_d32387.pdf', 196, '15-02755', 'BORGATA CASINO', 1530),
 ('2015-10-06_minutes_Minutes_d32387.pdf', 206, '15-02963', 'TROPICANA CASINO', 570), ('2015-10-20_minutes_Minutes_7792b2.pdf', 59, '15-03554', 'RESORTS CASINO HOTEL', 736), ('2015-10-20_minutes_Minutes_7792b2.pdf', 61, '15-03081', 'TROPICANA CASINO', 190),
 ('2015-11-05_minutes_Minutes_a17076.pdf', 52, '15-02808', "SALLY'S ATLANTIC CITY", 274), ('2015-11-05_minutes_Minutes_a17076.pdf', 54, '15-02828', "BALLY'S ATLANTIC CITY", 274),
 ('2015-11-05_minutes_Minutes_a17076.pdf', 56, '15-03595', 'THE WATERCLUB AT BORGATA', 350), ('2015-11-05_minutes_Minutes_a17076.pdf', 56, '15-02814', 'BORGOTA HOTEL CASINO', 310)]
for f, p, po, v, a in _min: quote(f, p, f'{v} {a:,.2f}')
_all = sorted([(f[:10], po, float(a), v, f, p) for f, p, po, v, a in _min] + _hot)
_app = {2016: '2016-04-26', 2017: '2017-03-31', 2018: '2018-05-25', 2019: '2019-06-04', 2020: '2020-04-03', 2021: '2021-04-09'}
_win = {}
for y, d in _app.items():
    lo = (dt.date.fromisoformat(d) - dt.timedelta(days=730)).isoformat(); x = [r for r in _all if lo <= r[0] <= d]; _win[y] = (lo, len(x), round(sum(r[2] for r in x), 2))
check('hotel bills before each application', _win, {2016: ('2014-04-27', 13, 7740.92), 2017: ('2015-04-01', 20, 10314.28), 2018: ('2016-05-25', 25, 11128.07), 2019: ('2017-06-04', 27, 11745.0), 2020: ('2018-04-04', 23, 8079.68), 2021: ('2019-04-10', 12, 3492.68)})
save('hotel_payments.csv', ['meeting_date', 'purchase_order', 'amount', 'payee_as_printed', 'source_file', 'page'], [(d, po, f'{a:.2f}', v, f, p) for d, po, a, v, f, p in _all if d <= '2021-04-09'])
quote('2020-06-04_minutes_Minutes_faf86a.pdf', 67, 'each commissioner makes those decisions based upon need in their departments'); quote('2020-06-04_minutes_Minutes_faf86a.pdf', 66, 'Twenty-seven people going to Atlantic City')
quote('2018-05-01_minutes_Minutes_bc0a0d.pdf', 70, "annual Municipal Clerk's Association meeting in Atlantic City")
# health coverage left out of the same applications (2016 figure read from the scanned page)
check('2016 officials coverage', round(20109.24 + 2 * 31343.40, 2), 82796.04)
quote(FIN(2021, 'Adopted_User%'), 9, '$61,872.72'); quote(FIN(2021, 'Adopted_User%'), 9, '$63,017.49')
# CCCCC medical school
quote('2016-08-02_minutes_Minutes_d42b3e.pdf', 29, 'Nutley will essentially be made whole'); quote('2016-08-02_minutes_Minutes_d42b3e.pdf', 46, 'pretty close in some cases exactly the same amount as regular taxes would pay')
quote('2018-10-16_minutes_Minutes_430bd8.pdf', 22, 'results in this medical school paying full taxation on the site'); quote('2018-11-07_minutes_Minutes_cc8525.pdf', 135, 'had to pay 100 percent of the municipal and school tax')
quote('2020-05-05_minutes_Minutes_5abbea.pdf', 13, 'we negotiated them at 100% coverage for our local tax'); quote('2020-04-21_minutes_Minutes_356b99.pdf', 40, 'it does take up 11 acres'); quote('2020-04-21_minutes_Minutes_356b99.pdf', 40, 'we obtained a commitment from the state')
for y, v in ((2019, 330089.08), (2020, 334762.36), (2021, 326846.44)): in_audit(y, 'Seton Hall University Medical School', v)
quote(AUD[2025], 82, 'in lieu of taxes on the improvements'); quote(AUD[2025], 82, 'equal to $379,663')
check('regular State aid', (2600000 + 2647630, 5310204 - 2647630), (5247630, 2662574)); in_audit(2021, 'Consolidated Municipal Property Tax Relief Aid', 2600000); in_audit(2021, 'Energy Receipts Tax', 2647630); in_audit(2025, 'Energy Receipts Tax', 5310204.38)
quote('2018-10-02_minutes_Minutes_dc93bd.pdf', 34, '$21,525,000'); check('aid to 2018', 2750000 + 5500000 + 5500000 + 3675000 + 4100000, 21525000); check('aid to 2020', 21525000 + 2 * 3250000, 28025000)
quote('2021-08-17_minutes_BOC_Minutes_-_8-17-21_6c8278.pdf', 19, 'Half of that has been allocated to the school')
# DDDDD savings while aid came in
_sur = {2016: 6383923.22, 2017: 6317397.81, 2018: 6378126.57, 2019: 6428478.82, 2020: 6264513.26, 2021: 6605369.76}
_sav = {2016: 5117482.62, 2017: 6322913.94, 2018: 9175892.53, 2019: 11110101.47, 2020: 11346647.70, 2021: 12602067.59}
_res = {int(k[4:]): float(v) for k, v in [r for r in csv.DictReader(open(os.path.join(HERE, 'data', 'reserve_balances.csv'))) if r['account'] == 'Total'][0].items() if k != 'account'}
check('five savings accounts', {y: _res[y] for y in _sav}, _sav)
for y, p in ((2016, 13), (2017, 12), (2018, 12), (2019, 13), (2020, 14), (2021, 14)): quote(AUD[y], p, f'{_sur[y]:,.2f}')
check('savings and surplus grew', round(_sur[2020] + _sav[2020] - _sur[2016] - _sav[2016], 2), 6109755.12); check('aid 2017 to 2020', 3675000 + 4100000 + 3250000 + 3250000, 14275000)
check('32 days', (dt.date(2020, 5, 5) - dt.date(2020, 4, 3)).days, 32); quote('2020-05-05_minutes_Minutes_5abbea.pdf', 13, 'has historically been financially very strong')
quote('2020-06-04_minutes_Minutes_faf86a.pdf', 34, 'a few million dollars'); quote('2020-06-04_minutes_Minutes_faf86a.pdf', 35, 'Not at this time')
_bo = {2015: {'ORD 3321': 783750, 'ORD 3323': 1279393, 'ORD 3331': 855900, 'ORD 3332': 3333000}, 2016: {'ORD 3344': 933375, 'ORD 3345': 437000}, 2017: {'ORD 3369': 87529, 'ORD 3371': 388550, 'ORD 3372': 1122234},
       2018: {'ORD 3407': 313500, 'ORD 3408': 1586500}, 2019: {'ORD 3423': 365750, 'ORD 3425': 1810650}, 2020: {'ORD 3455': 2020175, 'ORD 3456': 380000, 'ORD 3458': 182790}}
for y, O in _bo.items():
    for m, a in O.items():
        check(f'{m} amount', _one("select count(*) from agenda_items where measure_id=? and description like ?", m, f'%{a:,}%') > 0, True)
        if m != 'ORD 3331': check(f'{m} adopted', _one("select count(*) from votes where measure_id=? and action='adoption' and vote='AYE'", m) >= 3, True)
quote('2015-12-15_minutes_Minutes_394e43.pdf', 132, 'finally adopted on December 15, 2015 (#3331)')
check('borrowing approved', {y: sum(O.values()) for y, O in _bo.items()}, {2015: 6252043, 2016: 1370375, 2017: 1598313, 2018: 1900000, 2019: 2176400, 2020: 2582965}); check('land bonds', 855900 + 3333000, 4188900)
save('distress_aid_answers.csv', ['application', 'signed', 'asked', 'awarded_per_State_page', 'surplus_at_year_end', 'five_savings_accounts_at_year_end', 'health_benefits_for_officials_disclosed', 'officials_covered_on_budget_forms', 'hotel_answer', 'hotel_bills_found_in_24_months', 'hotel_total', 'yearly_borrowing_promise', 'general_borrowing_approved'],
 [(y, _app[y], ask, aw, f'{_sur[y]:.2f}', f'{_sav[y]:.2f}', 'no', cov, 'N/A', _win[y][1], f'{_win[y][2]:.2f}', pr, sum(_bo[y].values()) if y in _bo else '') for y, ask, aw, cov, pr in
  ((2016, 5500000, 5500000, 3, '$1.2-$1.4 million'), (2017, 4675000, 3675000, 3, '$1.5 million'), (2018, 5500000, 4100000, 3, '$1.5 million'), (2019, 4100000, 3250000, 'form not fully posted', 'no figure'), (2020, 4100000, 3250000, 3, 'no figure'), (2021, 3250000, 162500, 3, 'no figure'))])
# EEEEE closed sessions
_MON = 'january february march april may june july august september october november december'.split()
def _dates(T, yr):
    out = [[_MON.index(m.group(1).lower()) + 1, int(m.group(2)), m.group(3)] for m in re.finditer(r'(' + '|'.join(_MON) + r')\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(20\d\d)?', T, re.I)]
    out += [[int(m.group(1)), int(m.group(2)), ('20' + m.group(3))[-4:]] for m in re.finditer(r'\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b', T)]
    y = None
    for o in reversed(out):      # a missing year is filled from the next year given
        if o[2]: y = o[2]
        else: o[2] = y or yr
    return ['%s-%02d-%02d' % (o[2], o[0], o[1]) for o in out]
_mt = {}
for f, p, t in q("select source_file,page_number,text from pages where source_file>='2015' and source_file<'2027' and source_file like '%minutes%' and source_file not like '%planning%' and source_file not like '%zoning%' order by 1,2"): _mt.setdefault(f, []).append((p, flat(t)))
_cl = {}
for f, L in _mt.items():
    T = ''; idx = []
    for p, t in L: idx.append((len(T), p)); T += t + ' '
    for m in re.finditer(r'(clos\w*,? (executive )?session|executive session|excluded from (the )?discussions?)[^.]{0,60}?(to|discuss\w*)[^.]{0,220}\.', T, re.I):
        w = m.group(0)
        if not re.search(r'discuss', w, re.I) or re.search('minutes', w[:60], re.I): continue
        _cl.setdefault(f[:10], (f, [p for a, p in idx if a <= m.start()][-1]))
_ok = {}
for kind in ('agenda', 'minutes'):
    for f, p, t in q("select source_file,page_number,text from pages where source_file>='2014' and source_file<'2027' and source_file like ? and source_file not like '%planning%' and lower(text) like '%executive session%' order by 1,2", f'%{kind}%'):
        T = flat(t)
        for m in re.finditer(r'executive session (meeting )?minutes?|minutes[^.]{0,40}executive session|executive session[^.]{0,30}minutes', T, re.I):
            seg = re.split(r'COMMISSIONER \w+: (Move|So move|I move)|Communications|Proclamation|Correspond|Reports? ?:|Public (Hearing|Comment)', T[m.end():m.end() + 420])[0]
            for x in _dates(seg, f[:4]):
                if x <= f[:10]: _ok.setdefault(x, []).append((f[:10], f, p))
_cr = []
for d, (f, p) in sorted(_cl.items()):
    a = min(_ok[d]) if d in _ok else None
    _cr.append((d, f, p, a[0] if a else '', (dt.date.fromisoformat(a[0]) - dt.date.fromisoformat(d)).days if a else ''))
_w = sorted(r[4] for r in _cr if r[4] != '')
check('closed nights, approvals, middle wait', (len(_cr), len(_w), (_w[63] + _w[64]) / 2), (180, 128, 37.0))
check('slowest approvals', {r[0]: r[3:] for r in _cr if r[4] != '' and r[4] >= 133}, {'2025-07-15': ('2026-02-03', 203), '2024-10-01': ('2025-02-18', 140), '2025-01-07': ('2025-05-20', 133), '2025-05-06': ('2025-09-16', 133), '2018-08-07': ('2018-12-18', 133)})
save('closed_sessions.csv', ['night', 'minutes_file', 'page', 'first_later_approval_found', 'days'], _cr)
check('law on closed sessions', 'Stating as precisely as possible, the time when and the circumstances under which' in flat(law('N.J.S.A. 10:4-13')), True)
quote('2022-02-15_minutes_BOC_Minutes_-_2-15-22_a27ed0.pdf', 36, 'the closed session minutes are made public')
_j23 = _one("select distinct source_file from pages where source_file like '2023-06-20_minutes%'"); _d23 = _one("select distinct source_file from pages where source_file like '2023-12-19_minutes%'")
quote(_j23, 13, 'The time is now 7:23'); quote(_j23, 13, 'The time is now 10:43'); quote(_j23, 12, 'without adversely affecting the Township of Nutley'); quote(_d23, 13, 'The time is 7:13'); quote(_d23, 13, 'The time is now 8:59')
# FFFFF rescue squad
quote('2021-03-16_minutes_BOC_Minutes_-_3-16-21_2b84ab.pdf', 30, 'there was some wrongdoings up there by one person unfortunately'); quote('2021-04-06_minutes_BOC_Minutes_-_4-6-21_1c5978.pdf', 11, '$203,500')
check('no fraud named near the squad', [f for f, t in q("select source_file,lower(text) from pages where source_file>='2019' and source_file<'2027' and source_file not like 'N.J.%' and (lower(text) like '%rescue squad%' or lower(text) like '%nvers%' or lower(text) like '%emergency squad%')") if re.search(r'fraud|theft|stole|misappropriat|embezz', t)], [])
quote('2013-01-03_minutes_Minutes_2fe1b1.pdf', 5, 'a result of an audit that the IRS is conducting here in Nutley')

# ---------- twenty-fourth review: STORM_MONEY_AND_OLD_PROJECTS.md ----------
# FEMA and State-rule figures are typed in; the Township side is rechecked.
# GGGGG Storm Ida: ORD 3481 and ORD 3483 together
quote('2021-11-04_minutes_BOC_Minutes_-_11-4-21_6864d8.pdf', 16, 'we will determine whether or not how much we do need to bond after we receive insurance and FEMA settlement dollars')
quote('2021-11-30_minutes_BOC_Minutes_-_11-30-21_746d66.pdf', 32, 'Whatever the reimbursements ultimately become, that will reduce the amount of ultimate bonding that would be necessary')
quote('2023-09-19_minutes_BOC_Minutes_-_9-19-23_270425.pdf', 39, 'the annual commitment for capital spending that we do each year')
check('no storm in the 2023 sale minutes', [p for p, t in q("select page_number,text from pages where source_file='2023-09-19_minutes_BOC_Minutes_-_9-19-23_270425.pdf'") if re.search(r'\bIda\b|tropical storm|hurricane', t, re.I)], [])
for w in ('$297,569 bonds', '$997,312 bonds', '(#3481)', '(#3483)'): quote('2023-09-19_resolution_BOC_Resolutions_-_9-19-23_d300f2.pdf', 4, w)
quote('2023-09-19_resolution_BOC_Resolutions_-_9-19-23_d300f2.pdf', 14, 'Wednesday, October 11, 2023'); quote('2023-09-19_resolution_BOC_Resolutions_-_9-19-23_d300f2.pdf', 10, 'maturing prior to October 1, 2031, are not subject to redemption')
def near(y, start, *amounts):    # the ordinance number, then every amount within the next two printed lines
    if APDF[y] is None: SKIPPED[0] += 1; return
    L = APDF[y].split('\n'); ok = False
    for i, l in enumerate(L):
        if re.match(rf'\s*{start}\b', l):
            n = re.findall(r'[\d,]+\.\d\d', ' '.join(L[i:i + 3]))
            ok = ok or all(f'{a:,.2f}' in n for a in amounts)
    check(f'{start} in {y} audit', ok, True)
# year: (spent 3481, spent 3483, insurance, federal aid, Township cash, bonds)
_ida = {2021: (1170553.68, 29008.93, 0, 0, 542028.62, 0), 2022: (2845723.21, 188115.36, 1225304.37, 637218.60, 0, 0), 2023: (419282.36, 190839.51, 1852588.83, 952493.05, 0, 1294881), 2024: (61619.32, 684, 0, 230877.25, 0, 0), 2025: (43864.71, 0, 0, 0, 0, 0)}
for y, a, b in ((2021, 1170553.68, 29008.93), (2022, 2845723.21, 188115.36), (2023, 419282.36, 190839.51), (2024, 61619.32, 684.0)): near(y, 3481, a); near(y, 3483, b)
near(2021, 3481, 489528.62); near(2021, 3483, 52500); near(2022, 3481, 1225304.37, 637218.60); near(2023, 3481, 297569, 1852588.83, 952493.05); near(2023, 3483, 997312); near(2024, 3481, 230877.25); near(2025, 3481, 43864.71, 1144536.44); near(2025, 3483, 641164.20)
_cash, _c = {}, 0
for y, (a, b, i, f, t, bd) in _ida.items(): _c = round(_c + i + f + t + bd - a - b, 2); _cash[y] = _c
check('storm cash by year', _cash, {2021: -657533.99, 2022: -1828849.59, 2023: 1660991.42, 2024: 1829565.35, 2025: 1785700.64}); check('printed storm cash', (round(-681025.06 + 23491.07, 2), round(-1664225.30 - 164624.29, 2), round(1019143.22 + 641848.20, 2), round(1188401.15 + 641164.20, 2), round(1144536.44 + 641164.20, 2)), tuple(_cash.values()))
near(2021, 3481, 681025.06); near(2022, 3481, 1664225.30); near(2022, 3483, 164624.29); near(2023, 3481, 1019143.22); near(2023, 3483, 641848.20); near(2024, 3481, 1188401.15)
_sp = round(sum(r[0] + r[1] for r in _ida.values()), 2); _in = round(sum(r[2] + r[3] for r in _ida.values()), 2)
check('storm totals', (_sp, round(sum(r[2] for r in _ida.values()), 2), round(sum(r[3] for r in _ida.values()), 2), _in, round(100 * _in / _sp)), (4949691.08, 3077893.20, 1820588.90, 4898482.10, 99))
check('without the bonds', (round(_cash[2023] - 1294881, 2), round(_cash[2025] - 1294881, 2)), (366110.42, 490819.64)); check('storm share of the sale', (round(100 * 1294881 / 5140000, 1), round(1082175 * 1294881 / 5140000, -3)), (25.2, 273000.0))
_fm = [r for r in csv.DictReader(open(os.path.join(HERE, 'data', 'fema_ida_projects.csv')))]
check('federal aid still due', (round(sum(float(r['federal_share']) for r in _fm), 2), round(sum(float(r['federal_share']) for r in _fm) - 1820588.90 - 522000, 2), 580000 * .9), (2404043.39, 61454.49, 522000.0))
check('days from bids to park approval', (dt.date(2023, 11, 16) - dt.date(2023, 10, 11)).days, 36)
check('law on leftover bond money', 'shall be used to pay such outstanding obligations' in flat(law('N.J.S.A. 40A:2-39')), True)
for m, a, d in (('ORD 3594', '1,805,250', '2025-08-05'), ('ORD 3616', '2,018,750', '2026-06-16')):
    check(m, (_one("select count(*) from agenda_items where measure_id=? and description like ?", m, f'%{a}%') > 0, _one("select count(*) from votes where measure_id=? and meeting_date=? and vote='AYE'", m, d) >= 3), (True, True))
check('no vote on the storm leftovers found', q("select distinct measure_id from agenda_items where meeting_date>'2023-10-01' and (description like '%3481%' or description like '%3483%')"), [])
save('storm_ida_money.csv', ['year', 'spent_ORD_3481', 'spent_ORD_3483', 'insurance', 'federal_aid', 'township_cash', 'bonds', 'cash_left_both', 'cash_left_without_the_bonds', 'source'],
 [(y, *(f'{x:.2f}' for x in r), f'{_cash[y]:.2f}', f'{_cash[y] - (1294881 if y > 2022 else 0):.2f}', f'{y} audit, general capital fund schedules C-3, C-4 and improvement authorizations') for y, r in _ida.items()])
# HHHHH Donna Court
quote('2015-02-03_minutes_Minutes_ccfca6.pdf', 80, 'This project was completed in 2013')
for y in range(2017, 2026): near(y, 3171, 413170.40)
for y in range(2016, 2026): near(y, 3172, 756759.46)
near(2025, 3171, 854500); near(2025, 3172, 1644000)
_a, _b = round(854500 - 413170.40, 2), round(1644000 - 756759.46, 2)
check('buyout', (_a, _b, round(_a + _b, 2), round(_a * .75, 2), round(_a * .75 + _b, 2), round(640875 + 1644000 - 1069012.20, 2)), (441329.60, 887240.54, 1328570.14, 330997.20, 1218237.74, 1215862.80)); check('75 percent', 640875 / 854500, .75)
check('buyout left', (round(413170.40 + 756759.46, 2), round(413170.40 + 756759.46 - 1069012.20, 2), round(1218237.74 - 1215862.80, 2), round(1069012.20 - 522000, 2)), (1169929.86, 100917.66, 2374.94, 547012.20))
quote('2016-12-20_resolution_Resolutions_00cd07.pdf', 15, 'deemed uncollectable'); check('RES 338-16', round(64740.24 + 14500.34 + 49957.69, 2), 129198.27)
save('donna_court_reconciliation.csv', ['item', 'ORD_3171_FMA_grant', 'ORD_3172_RFC_grant', 'total', 'source'], [
 ('set aside in 2011', '854500.00', '1644000.00', '2498500.00', 'ORD 3171 and ORD 3172, adopted July 5, 2011'), ('left at the end of 2025', '413170.40', '756759.46', '1169929.86', '2025 audit p.115'), ('spent', f'{_a:.2f}', f'{_b:.2f}', '1328570.14', 'worked out'),
 ('grant booked', '640875.00', '1644000.00', '2284875.00', 'ordinance titles'), ('federal share of what was spent', '330997.20', '887240.54', '1218237.74', 'worked out at 75% and 100%'), ('grant shown as owed 2014 to 2024', '', '', '1069012.20', 'audits, see flood_grant_trail.csv'), ('grant received', '', '', '1215862.80', 'worked out'), ('pond payment credited here in 2025', '', '', '522000.00', '2025 audit p.110')])
# IIIII old projects: same balance at the end of 2021 and 2025
_old = {3029: ('11/20/07', 146502.65), 3116: ('09/01/09', 57826.88), 3149: ('11/09/10', 80774.13), 3196: ('03/06/12', 1588.67), 3214: ('07/17/12', 6015.27), 3216: ('09/04/12', 3522.37), 3292: ('08/05/14', 1218.29), 3321: ('10/06/15', 36387.73), 3324: ('10/20/15', 45867.63), 3391: ('07/07/18', 36226.88)}
for o, (d, v) in _old.items(): near(2021, o, v); near(2025, o, v)
check('old projects', (len(_old), round(sum(v for d, v in _old.values()), 2)), (10, 415930.50))
save('old_project_balances.csv', ['ordinance', 'adopted_as_printed', 'balance_end_2021', 'balance_end_2025', 'note'], [(f'ORD {o}', d, f'{v:.2f}', f'{v:.2f}', '') for o, (d, v) in _old.items()] + [('ORD 3171', '07/05/11', '413170.40', '413170.40', 'Donna Court, counted separately'), ('ORD 3172', '07/05/11', '756759.46', '756759.46', 'Donna Court, counted separately')])
quote(next(f for f in FILES if f.startswith('undated_financial_2015_Audit')), 153, 'A complete review of improvement authorizations will be made')
for y, p in ((2016, 154), (2017, 155), (2020, 164), (2021, 165), (2022, 163), (2023, 161), (2024, 164)): check(f'auditor on old projects {y}', bool(re.search(r'improvement authorizations.{0,80}possible cancell?ation', page(AUD[y], p), re.I)), True)
quote(AUD[2024], 164, 'pursue collection or cancel all receivable balances older than five years in fiscal year 2025'); quote(AUD[2025], 163, 'pursue collection or cancel all DOT and DEP receivable balances')
check('2019 cleanup', round(85664.46 + 1695.47 + 51081.26 + 5087.65 + 61674.66, 2), 205203.50)
# JJJJJ income: (budgeted, collected)
_inc = {'Parking Meters': {2020: (125000, 223592), 2021: (150000, 325757.17), 2022: (151000, 341397.88), 2023: (151000, 371784.41), 2024: (300000, 340373.55), 2025: (305944, 441191.93)},
 'Municipal Court': {2020: (175000, 184649.89), 2021: (175000, 262028.64), 2022: (200000, 285559.94), 2023: (200000, 289750.69), 2024: (220000, 275993.92), 2025: (230000, 405438.09)},
 'Interest on Investments and Deposits': {2020: (100000, 148197.36), 2021: (100000, 68503.46), 2022: (65000, 176637.18), 2023: (100000, 842078.82), 2024: (712616.48, 1243471.12), 2025: (800000, 1310012.93)},
 'Uniform Construction Code Fees': {2020: (290000, 318160), 2021: (300000, 919972), 2022: (375000, 650349), 2023: (375000, 501527), 2024: (450000, 427629), 2025: (427000, 452708)}}
for k, R in _inc.items():
    for y, v in R.items(): in_audit(y, k, *v)
_ex = {y: (round(sum(_inc[k][y][0] for k in _inc)), round(sum(_inc[k][y][1] for k in _inc)), round(sum(_inc[k][y][1] - _inc[k][y][0] for k in _inc)), round(sum(max(0, _inc[k][y - 1][1] - _inc[k][y][0]) for k in _inc))) for y in range(2021, 2026)}
check('income over budget', _ex, {2021: (725000, 1576261, 851261, 149599), 2022: (791000, 1453944, 662944, 785261), 2023: (826000, 2005141, 1179141, 627944), 2024: (1682616, 2287468, 604851, 322524), 2025: (1762944, 2609351, 846407, 524524)})
check('five years of income', (round(sum(_inc[k][y][1] - _inc[k][y][0] for k in _inc for y in range(2021, 2026)), 2), round(sum(max(0, _inc[k][y - 1][1] - _inc[k][y][0]) for k in _inc for y in range(2021, 2026)))), (4144604.25, 2409853))
check('law on budgeting income', 'in excess of the amount actually realized in cash from the same source during the next preceding fiscal year' in flat(law('N.J.S.A. 40A:4-26')), True)
save('income_budgeted_vs_collected.csv', ['source', 'year', 'budgeted', 'collected', 'collected_over_budget', 'collected_the_year_before', 'room_left_under_State_cap'],
 [(k, y, f'{_inc[k][y][0]:.2f}', f'{_inc[k][y][1]:.2f}', f'{_inc[k][y][1] - _inc[k][y][0]:.2f}', f'{_inc[k][y - 1][1]:.2f}', f'{max(0, _inc[k][y - 1][1] - _inc[k][y][0]):.2f}') for k in _inc for y in range(2021, 2026)])
# KKKKK permit fees; direct costs are pay and other expenses charged, typed from the audits
_fee = {2016: 366936, 2017: 695061, 2018: 762129, 2019: 1121346, 2020: 318160, 2021: 919972, 2022: 650349, 2023: 501527, 2024: 427629, 2025: 452708}
_dir = {2016: 365842.76, 2017: 390324.74, 2018: 390613.49, 2019: 407812.76, 2020: 387436.47, 2021: 420390.03, 2022: 435827.77, 2023: 493801.48, 2024: 458763.29, 2025: 477528.84}
for y, v in _fee.items(): in_audit(y, 'Uniform Construction Code Fees', v)
_part = {2016: (292629.57, 50860.19, 22353), 2017: (331676.35, 41670.39, 16978), 2018: (320759.91, 48667.58, 21186), 2019: (353512.87, 54299.89), 2020: (352226.39, 35210.08), 2021: (387626.05, 32763.98), 2022: (374155.80, 61671.97), 2023: (448636.48, 45165.0), 2024: (410220.07, 48543.22), 2025: (428981.38, 48547.46)}
for y, P_ in _part.items(): check(f'permit office costs {y}', (round(sum(P_), 2), APDF[y] is None or all((f'{a:,.2f}' if a != 50860.19 else '9,639.81') in APDF[y] for a in P_)), (_dir[y], True))   # 2016 scan garbles 50,860.19; it is 60,500.00 less the printed 9,639.81
check('permit fees', (sum(_fee.values()), round(sum(_dir.values()) / 1e6, 1)), (6215817, 4.2))
save('permit_fees_and_costs.csv', ['year', 'fees_collected', 'direct_pay_and_expenses', 'note'], [(y, _fee[y], f'{_dir[y]:.2f}', 'includes the elevator inspection line' if y < 2019 else '') for y in _fee])
quote(next(f for f in FILES if f.startswith('2021-10-05_minutes_BOC_Minutes')), 27, "our lines got crossed")
check('plate readers', (paid("upper(vendor) like '%REKOR%'"), q("select count(*) from pages where lower(text) like '%rekor%' and source_file not like '%bill%'")[0][0]), (62400.0, 0))

# ---------- twenty-fifth review: HOW_RELIABLE_IS_THIS.md, START_HERE.md and finding LLLLL ----------
# LLLLL the mayor signed the audit affidavit, then abstained on both audit votes
_m = '2026-07-07_minutes_BOC_Minutes_-_7-7-26_e10b64.pdf'; _r = '2026-07-07_resolution_BOC_Resolutions_-_7-7-26_c38cec.pdf'
quote(_m, 23, 'MAYOR KELLY: Abstain'); quote(_m, 24, 'MAYOR KELLY: Abstain'); quote(_m, 23, 'We had a couple of corrective action reports. None of them significant')
quote(_r, 17, 'We certify that we have personally reviewed and are familiar with, as a minimum, the sections of the Ann'); quote(_r, 21, 'proper record retention and adherence to public contracts law')
_k = dict(q("select measure_id,vote from votes where commissioner='KELLY' and measure_id in ('RES 159-20','RES 172-20','RES 184-21','RES 200-22','RES 178-23','RES 177-24','RES 165-25','RES 200-25','RES 168-26','RES 169-26')"))
check('Kelly on audits', (sorted(m for m, x in _k.items() if x == 'ABSTAIN'), sum(x == 'AYE' for x in _k.values())), (['RES 168-26', 'RES 169-26'], 8))
quote('2015-10-06_minutes_Minutes_d32387.pdf', 77, 'COMMISSIONER ROGERS: Abstain'); quote('2016-09-06_minutes_Minutes_fe0b5d.pdf', 19, "Oh, I'm sorry. I abstain")
quote('2017-10-17_minutes_Minutes_fdfe87.pdf', 14, "We're looking to add two"); quote('2017-10-17_minutes_Minutes_fdfe87.pdf', 14, "you don't have an agreement yet because there's issues with renovating the space")
# tests of how well the records can be read
_BL = [0, 0, 0]   # lists with a printed total, agreeing before the fixes, agreeing after
_old = dict(q('select source_file,sum(amount) from main.payments group by 1')); _newp = dict(q('select source_file,sum(amount) from payments group by 1'))
for r in csv.DictReader(open(os.path.join(HERE, 'data', 'bill_list_check.csv'))):
    f = r['source_file']
    if abs(_old.get(f, 0) - float(r['database_lines'])) > .006 or abs(_newp.get(f, 0) - float(r['corrected_lines'])) > .006: bad.append(f'bill_list_check.csv is out of date for {f}')
    if r['gap_after']: _BL[0] += 1; _BL[1] += abs(float(r['gap_before'])) < 1; _BL[2] += abs(float(r['gap_after'])) < 1
check('bill lists that match their printed totals', _BL, [257, 223, 246])
_T = []
_P = {(f, p): flat(t) for f, p, t in q('select source_file,page_number,text from pages where source_file in (select distinct source_file from payments)')}
_n = _a = 0
for f, p, am in q('select source_file,page_number,amount from payments'):
    x = f'{abs(am):,.2f}'; t = _P.get((f, p), ''); _n += 1; _a += x in t or x.replace(',', '') in t
check('payments whose amount is printed on the cited page', (_n, _a), (55018, 54878))
_T.append(('Every payment: is its amount printed on the page the table cites?', _n, _a, 'Most of the other 140 are lines the scan garbled. This test cannot see payments that were never loaded.'))
_G = q("select distinct meeting_date,measure_id,commissioner from votes where vote='ABSTAIN' and vote_basis='certified_grid'")
check('abstentions on signed sheets', len(_G), 64)
_common = set('the of and to in for by is that on be with township board commissioner commissioners nutley resolution aye'.split())
_SYM = set('~^|\\_{}<>=*•■')
def _badly_read(t):   # a rough test: many stray letters or symbols, or hardly any common words. It also flags transcript index pages
    w = (t or '').split()
    if len(w) < 25: return False
    return sum(len(x) == 1 and x.lower() not in 'ai&-' for x in w) / len(w) > .12 or sum(not _SYM.isdisjoint(x) for x in w) / len(w) > .08 or sum(x.lower().strip('.,:;') in _common for x in w) / len(w) < .05
_R = {}
for f, t in q("select source_file,text from pages where source_file like '%_minutes_%' and source_file>='2008' and source_file<'2027'"):
    if f[10:19] != '_minutes_': continue   # other boards' minutes don't count
    r = _R.setdefault(f[:4], [0, 0]); r[0] += 1; r[1] += _badly_read(t)
_old, _new = ([sum(_R[str(y)][i] for y in ys) for i in (0, 1)] for ys in (range(2010, 2019), range(2019, 2027)))
check('badly read minutes pages', (_old, _new), ([19060, 3677], [8766, 343]))
_T.append(('Minutes pages, 2010 to 2018, that read cleanly', _old[0], _old[0] - _old[1], 'A rough test. It also flags index pages, so the true share is better.'))
_T.append(('Minutes pages, 2019 to 2026, that read cleanly', _new[0], _new[0] - _new[1], 'Same rough test.'))
_M = {f[:10] for f, in q("select distinct source_file from pages where source_file like '%_minutes_%'") if f[10:19] == '_minutes_'}
_A = {f[:10] for f, in q("select distinct source_file from pages where source_file like '20%_agenda_%'") if f[10:18] == '_agenda_'}
for y, want in (('2023', (24, 23)), ('2024', (24, 9)), ('2025', (25, 21)), ('2026', (24, 9))):
    d = [x for x in _A if x[:4] == y]; got = (len(d), sum(x in _M for x in d)); check(f'{y} nights with minutes', got, want)
    _T.append((f'{y} meeting nights with an agenda that also have minutes on file', *got, 'What was said on the other nights is unknown.' + (' One of the nine, for May 21, 2024, holds resolutions and not minutes.' if y == '2024' else '')))
_V = {(d, m) for d, m in q('select distinct meeting_date,measure_id from votes')}
for y, want in (('2023', (316, 308)), ('2024', (352, 261)), ('2025', (363, 319)), ('2026', (396, 202))):
    d = q("select distinct meeting_date,measure_id from agenda_items where measure_id like 'RES %' and meeting_date like ?", y + '%'); got = (len(d), sum(x in _V for x in d)); check(f'{y} agenda resolutions with a vote', got, want)
    _T.append((f'{y} agenda resolutions with a vote on file', *got, 'The rest may have passed. The vote isn\'t in the files.'))
_T += [('24 vote sheets picked at random, 2016 to 2025, compared by eye with the page image', 24, 24, 'Done once by hand on December 25, 2026.'),
       ('The 38 vendor names I called "not named", searched again allowing for scan errors', 38, 38, 'Done once. "Matched" means the claim held. I read the look-alikes on the page. CEMCO and Safe-T are too short for this test, so I searched only their exact spelling.'),
       ('Payroll amounts from 2018 to 2026, looked up on the page I cite', len(_PAY), sum(r['how_read'] == 'printed text' for r in _PAY), 'The rest were read by eye from poor scans.'),
       ('Nights with both a Township recording and posted minutes: do the minutes look complete against the tape?', 127, 126, 'Done once, by words of minutes for each minute of tape, with a speech detector on the ten lowest nights. The one that failed, May 19, 2020, lacks its evening minutes.'),
       ('Vote counts in the 2026 newsletter, compared with the official count', 114, 114, '111 more have no official count on file.')]
_T.insert(1, ('Every bill list with a printed total: do its lines add up to it, before my fixes?', *_BL[:2], 'The gaps came to $18,343,051.33.'))
_T.insert(2, ('The same lists after my fixes', _BL[0], _BL[2], 'The largest gap left is January 17, 2023, whose file has no payees at all.'))
save('interpretation_tests.csv', ['test', 'checked', 'matched', 'note'], _T)
# ---------- twenty-seventh review: THIRD_PARTY_VIEWS.md and PAYROLL_AND_CASH_CHECK.md ----------
for d, p, w in (
    ('2016-05-17_resolution', 22, 'Genitempo'), ('2016-06-21_resolution', 7, '$15,000.00'), ('2016-12-29_resolution', 4, '$15,500.00'), ('2016-12-29_resolution', 7, '$75,000.00'),
    ('2017-12-19_resolution', 4, '$60,000.00'), ('2017-12-19_resolution', 5, '$10,000.00'), ('2018-12-04_resolution', 31, '$50,000.00'),
    ('2013-06-18_minutes', 47, 'not five lawsuits but there are five threatened lawsuits'), ('2013-07-16_minutes', 27, 'notice of tort claim'), ('2013-07-16_minutes', 53, "I'm willing to compromise"), ('2013-07-16_minutes', 53, 'would save over $100,000'),
    ('2017-03-07_minutes', 6, "I'm not going to read it verbatim"), ('2017-03-07_minutes', 7, 'worked really diligently'), ('2017-03-07_minutes', 10, 'goes to settle litigation'),
    ('2017-03-07_resolution', 1, 'members were overpaid for work completed for "outside employment," totaling $86,385.00'), ('2017-03-07_resolution', 2, 'will not seek reimbursement'),
    ('2026-11-05_bill_list', 7, 'GRAND TOTAL: 11,036,215.08'), ('2026-11-05_bill_list', 7, '1,092,870.87'), ('2026-12-01_bill_list', 12, 'GRAND TOTAL: 10,407,218.74'), ('2026-12-01_bill_list', 12, '1,090,773.11'),
    ('2026-10-20_minutes', 6, 'we need to make a correction'), ('2021-11-30_bill_list', 10, '(Approved on 11/19/2021 - Telephone Call)'), ('2021-11-30_bill_list', 11, '(Approved on 11/19/2021 - Telephone Call)'),
    ('2021-11-30_minutes', 17, 'First one is for November 19th'), ('2025-08-19_agenda', 1, 'memorialization of phone vote taken on August 15, 2025'),
    ('2025-12-02_resolution', 17, '242,231.72'), ('2026-11-05_resolution', 35, '159,485.11'), ('2026-11-05_resolution', 35, 'agreed to credit the disputed amount'),
    ('2024-11-07_resolution', 11, '38,000'), ('2026-05-19_resolution', 14, 'through November 6, 2026'), ('2026-10-06_resolution', 18, '6,000')): packet(d, p, w)
check('payrolls left out', (round(9943344.21 + 1092870.87, 2), round(9316445.63 + 1090773.11, 2), round(1108780.18 + 1127769.53, 2)), (11036215.08, 10407218.74, 2236549.71))
check('approved by telephone', round(2830058.62 + 897439.00, 2), 3727497.62)
check('Murray settlement', (round(242231.72 - 82746.61, 2), round(100 * 82746.61 / 242231.72)), (159485.11, 34))
check('no meeting votes, November 5 to 29, 2021', q("select count(*) from votes where meeting_date between '2021-11-05' and '2021-11-29'")[0][0], 0)
check('86,385 in any minutes', q("select count(*) from pages where source_file like '2017%_minutes_%' and text like '%86,385%'")[0][0], 0)
_ev = [q("select vote from votes where meeting_date=? and measure_id=? and commissioner='EVANS'", d, m)[0][0] for d, m in (('2016-05-17', 'RES 142-16'), ('2016-06-21', 'RES 169-16'), ('2016-12-29', 'RES 353-16'), ('2016-12-29', 'RES 355-16'), ('2017-12-19', 'RES 286-17'), ('2017-12-19', 'RES 287-17'), ('2018-12-04', 'RES 293-18'))]
check('Evans on the attorney and the firm', _ev, ['AYE'] * 7)
check('five contracts', 15500 + 75000 + 60000 + 10000 + 50000, 210500)
# the cash test: what auditors say was paid out, less transfers between the Township's own accounts, against what the Board approved
_CL = list(csv.DictReader(open(os.path.join(HERE, 'data', 'cash_paid_lines.csv'))))
for x in _CL:
    if not x['audit_page']: continue
    y = int(x['year'])
    if APDF.get(y) is None: SKIPPED[0] += 1
    elif _dig(f"{abs(float(x['amount'])):.2f}") not in _dig(apage(y, int(x['audit_page']))): bad.append(f"cash line {y} {x['line']} {x['amount']} isn't on audit p.{x['audit_page']}")
for r in csv.DictReader(open(os.path.join(HERE, 'data', 'cash_paid_vs_approved.csv'))):
    g = {k: float(v) for k, v in r.items() if k not in ('year', 'note')}
    out = g['audited_cash_paid_out_after_removing_own_transfers']
    left = out - g['bills_on_file'] - g['payroll_on_file'] - g['approved_but_not_on_file']
    if abs(left - g['left_over']) > .02 or abs(100 * left / out - g['left_over_percent']) > .06 or abs(g['left_over_percent']) > 1.5: bad.append(f"cash test {r['year']} does not add up")
    # the January 17, 2023 list has no payees on file, so its total read aloud is added
    check(f"bills approved in {r['year']}", round(paid('meeting_date like ?', r['year'] + '%') + (5203815.52 if r['year'] == '2023' else 0), 2), g['bills_on_file'])
    check(f"audit lines in {r['year']}", round(sum(float(x['amount']) for x in _CL if x['year'] == r['year']), 2), out)
_nl = list(csv.DictReader(open(os.path.join(HERE, 'data', 'newsletter_votes_2026.csv'))))
check('newsletter votes', (len(_nl), sum(r['comparison'] == 'same' for r in _nl), sum(r['comparison'] == 'cannot compare' for r in _nl), len({r['meeting_date'] for r in _nl})), (225, 114, 111, 17))
for r in _nl:
    if r['comparison'] != 'same': continue
    v = [x for x, in q("select vote from (select commissioner,max(vote) vote from votes where meeting_date=? and measure_id=? group by 1)", r['meeting_date'], r['measure'])]
    if v.count('AYE') != int(r['newsletter_count'].split('-')[0]): bad.append(f"newsletter vote {r['meeting_date']} {r['measure']}: official ayes {v.count('AYE')}, newsletter {r['newsletter_count']}")
_tx = {r['town']: r for r in csv.DictReader(open(os.path.join(HERE, 'data', 'essex_tax_rates.csv')))}
_nr, _bl = _tx['NUTLEY TWP'], _tx['BLOOMFIELD TWP']
check('Nutley above Bloomfield', [y for y in map(str, range(2016, 2026)) if float(_nr[y]) > float(_bl[y])], ['2025'])
_drop = sorted(_tx, key=lambda t: float(_tx[t]['2025']) / float(_tx[t]['2016']))
check('tax rate ranks', (len(_tx), _drop.index('NUTLEY TWP') + 1, *(1 + sum(float(r[y]) > float(_nr[y]) for r in _tx.values()) for y in ('2016', '2025'))), (22, 10, 10, 8))

# ---------- twenty-eighth review: HOW_IT_UNFOLDED.md and HOW_TO_READ_THE_EVIDENCE.md ----------
import collections as _c28
BOE = 'https://boe.nutleyschools.org/sites/default/files/boeminutes/{}.pdf'
REG = 'Essex County Register'
# case | date | what happened | who | where it starts (file, link or record) | page | words on that page
TL = [
('777 Bloomfield Avenue','2014-03-18','The Board orders its first study of the old Roche land for condemnation. It covers 777, the corner lot and the condos at 800 Bloomfield (RES 67-14)','Introduced by Evans, seconded by Tucci, 5-0','2015-03-03_minutes',44,'on March 18, 2014, under Resolution No. 67-14'),
('777 Bloomfield Avenue','2015-03-03','The Board declares most of that land, including the corner lot, an area it could condemn (RES 74-15). The planner leaves out 777, 800 Bloomfield and 300 Kingsland','Introduced by Petracco, seconded by Tucci, 5-0','2015-03-03_minutes',45,'with the noted exclusion of Block 102, Lot 9; Block 2100, Lot 9; and Block 2304, Lot 18'),
('777 Bloomfield Avenue','2021-04-06','The Board orders a study of 777 Bloomfield, the corner lot beside it and three other properties, with the power to take them (RES 83-21)','Introduced by Tucci, 5-0','2021-04-06_resolution',20,'including the use of eminent domain to acquire property within the Study Area'),
('777 Bloomfield Avenue','2021-11-04','The Board hires a planner for that study, up to $25,000 (RES 286-21). Asked if the Township wants to buy, Mayor Tucci says no','Introduced by Tucci, 5-0','2021-11-04_minutes',11,'we are not trying to purchase the property'),
('777 Bloomfield Avenue','2021-11-04','The same night the Board authorizes appraisals, talks and then condemnation for much of the old Roche campus, including the corner lot (RES 299-21)','Introduced by Tucci, 5-0','2021-11-04_minutes',45,'so that Nutley can control this land'),
('777 Bloomfield Avenue','2021-11-30','The Board adds 300 Kingsland to the new study (RES 340-21). The Township Attorney says it is redevelopment from the Roche site "extending outwards". No result is on file for 777','Introduced by Tucci, 5-0','2021-11-30_minutes',108,'extending outwards'),
('777 Bloomfield Avenue','2022-11-22','The school board holds its first closed session on "property acquisition". Thirteen more follow by March 9, 2024','School board',BOE.format('2022-11-22'),'','property acquisition'),
('777 Bloomfield Avenue','2023-01-03','The Township holds a closed session that includes property acquisition','5-0','2023-01-03_minutes',35,'property acquisition'),
('777 Bloomfield Avenue','2023-03-21','The Township holds another, the night after the school board does (RES 85-23). No property is named','Introduced by Petracco, seconded by Tucci, 5-0','2023-03-21_resolution',13,'Acquisition of Property'),
('777 Bloomfield Avenue','2023-06-08','The Board sets up a school-space committee with Tucci and Evans as its Township members (RES 138-23). Tucci says what it has discussed','Introduced by Scarpelli, 4-0','2023-06-08_minutes',37,'We spoke about additional sites for pre-K'),
('777 Bloomfield Avenue','2023-12-18','Roche sells. 777 Nutley, LLC, a quarter owned by Gerard Tucci, pays $1,700,000 for 777. A related company pays $100,000 for the corner lot','Private sale',REG+', instruments 2023076853 and 2023076854','',''),
('777 Bloomfield Avenue','2024-03-09','The school board holds its last closed session on property. Two days earlier it had learned how bad its finances were','School board',BOE.format('2024-03-09'),'','property acquisition'),
('777 Bloomfield Avenue','2024-03-13','The schools confirm a shortfall of about $7 million and "immediately" tell the Board of Commissioners','School district','https://boe.nutleyschools.org/sites/default/files/boeagendas/2024-04-17DistrictFinancesFAQs.pdf',2,'became known on March 7, 2024'),
('777 Bloomfield Avenue','2024-10-01','The Board approves up to $150,000 to look into buying property (RES 271-24). No property is named','Introduced by Evans, seconded by Tucci, 5-0','2024-10-01_resolution',1,'feasibility of acquiring property for public use'),
('777 Bloomfield Avenue','2025-01-07','The Board votes to buy 777 for $9,800,000, renovated by the seller (ORD 3574, ORD 3575, RES 1-25)','Introduced by Evans, 4-0, Tucci abstains','2025-01-07_minutes',20,"public contracting law which we don't have to do"),
('777 Bloomfield Avenue','2025-01-09','A Township news release quotes Tucci praising the purchase, two days after the abstention','Township','2025-01-09_news',1,'monumental for the Township'),
('777 Bloomfield Avenue','2025-01-21','The first of 11 installments is on the bill list. They reach $9,030,000 by September 2','Bill lists','2025-01-21_bill_list',1,'2,500,000'),
('777 Bloomfield Avenue','2025-08-27','The Planning Board holds a special meeting so the sale can close on time','Planning Board','2025-08-27_planning_board',2,'to ensure that timelines were met for the completion of the sale'),
('777 Bloomfield Avenue','2025-09-16','Asked about the sale, Tucci says the only link is a brother in the group that owned it','Said in public','2025-09-16_minutes',48,'I have no interest whatsoever in that building'),
('777 Bloomfield Avenue','2025-12-01','The deed to the Township is signed, for $9,800,000','Sale',REG+', instrument 2026000770','',''),

('Pool club, Harrison Street','2020-10-06','The Board orders a study of the old pool club (RES 221-20)','Introduced by Tucci, 5-0','2020-10-06_agenda',4,'Diamond Spr'),
('Pool club, Harrison Street','2022-02-01','The Board declares it an area it could condemn (RES 50-22)','Introduced by Tucci, 5-0','2022-02-01_resolution',30,'condemnation'),
('Pool club, Harrison Street','2022-05-03','Three months later the Board settles with the owner, who may now redevelop (RES 137-22)','Introduced by Tucci, 5-0','2022-05-03_resolution',11,'to permit Diamond to redevelop'),
('Pool club, Harrison Street','2022-08-16','The Board adopts the building plan (ORD 3497). Evans names an investor who has "bought into" the company: Grogan','4-0, Petracco absent','2022-08-16_minutes',80,'is Grogan'),
('Pool club, Harrison Street','2023-07-06','The Board approves the redevelopment agreement: 85 apartments, 82 of them age-restricted (RES 154-23)','Introduced by Scarpelli, seconded by Tucci, 5-0','2023-07-06_resolution',7,'Redeveloper'),
('Pool club, Harrison Street','2023-12-05','The Township is told the company has sold the site','Recited in RES 383-24','2024-12-17_resolution',39,'the Township was notified that the Redeveloper has sold the Redevelopment Area'),
('Pool club, Harrison Street','2023-12-06','The Planning Board form lists the owners: Robert Grogan 75%, John Canella 25%. Twelve days later both are in the group that buys 777','Planning Board','2023-12-06_planning_board',2,'Grogan'),
('Pool club, Harrison Street','2024-08-22','The deed is signed, for $6,150,000','Private sale',REG+', instrument 2024057185','',''),
('Pool club, Harrison Street','2024-09-03','The Board grants the project a tax deal (ORD 3562)','Introduced by Evans, 4-0, Tucci abstains','2024-09-03_ordinance_BOC_Ord_3562',4,'Tucci'),
('Pool club, Harrison Street','2025-01-07','The Board moves the tax deal to the buyer (ORD 3576), the same night it votes to buy 777','Introduced by Evans, 5-0','2025-01-07_ordinance_BOC_Ord_3576',1,'SOHO PARK REALTY'),

('Rest of the Roche site','2015-03-03','The Board declares the campus an area it could condemn','Recited in RES 188-25','2025-07-15_resolution',4,'on March 3, 2015'),
('Rest of the Roche site','2021-10-19','The owner, Prism, has sued. The Board hires the Inglesino firm, up to $50,000 (RES 276-21)','Introduced by Tucci, 5-0','2021-10-19_resolution',12,'PB Nutclif Master, LLC. v. Township of Nutley'),
('Rest of the Roche site','2021-11-04','Sixteen days later the Board authorizes condemnation talks and says why (RES 299-21)','Introduced by Tucci, 5-0','2021-11-04_minutes',45,'piecemeal development'),
('Rest of the Roche site','2025-06-03','The Board settles every lawsuit with Prism (RES 141-25). Mayor Kelly, just before the vote: "I assume no one has any questions"','Introduced by Kelly, seconded by Tucci, 5-0','2025-06-03_minutes',11,'I assume no one has any questions'),
('Rest of the Roche site','2025-06-17','The Board approves paying Prism to settle a dispute over review fees (RES 144-25)','Introduced by Evans, 4-0','2025-06-17_agenda',3,'177,996.71'),
('Rest of the Roche site','2025-07-01','The Board adopts two plans Prism needs (ORD 3589, ORD 3590). One allows a data center and can\'t be changed for 30 years without the owner\'s consent','Introduced by Kelly, 5-0','2025-07-01_attachment_Kingsland',10,'thirty (30) years'),
('Rest of the Roche site','2025-07-15','The Board approves the settlement again, because it was changed after the first vote (RES 190-25). The resolution doesn\'t say how','Introduced by Evans, seconded by Tucci, 5-0','2025-07-15_resolution',8,'the parties have made modifications to the proposed form of settlement agreement'),
('Rest of the Roche site','2026-07-07','The Board adopts a townhouse plan for another Roche lot, 300 Kingsland Street (ORD 3617)','Introduced by Kelly, 5-0','2026-07-07_agenda',2,'TOWNHOME'),

('Rescue squad and ambulances','2020-07-09','The Board hires an accounting firm for a forensic audit of the volunteer squad (RES 154-20)','Introduced by Petracco, 5-0','2020-07-09_resolution',24,'forensic audit of the Nutley Volunteer Rescue Squad'),
('Rescue squad and ambulances','2020-07-21','Twelve days later the Board cancels that audit "to show good faith to the squad", which had called the accountant conflicted (RES 162-20). The accountant had withdrawn. The same night the Board starts an ordinance to dissolve the squad (ORD 3449)','Introduced by Petracco, 4-0','2020-07-21_minutes',23,'To show good faith to the squad'),
('Rescue squad and ambulances','2020-07-21','The same night the Township Attorney says the squad withheld records','Said in public','2020-07-21_minutes',15,'they refused to provide the documents'),
('Rescue squad and ambulances','2021-01-29','A former officer is charged with theft, after an audit','County prosecutor','Patch, January 29, 2021','',''),
('Rescue squad and ambulances','2021-03-16','The Board takes over the squad (RES 66-21). The theft isn\'t mentioned in the resolution, and the agreement isn\'t finished','Introduced by Petracco, 4-0','2021-03-16_minutes',32,'only in draft'),
('Rescue squad and ambulances','2021-04-05','Twenty days after that vote, the squad signs the agreement with the Township','Recited in RES 110-21','2021-05-04_resolution',3,'on April 5, 2021, NVERS signed a Memorandum of Agreement'),
('Rescue squad and ambulances','2021-05-04','The Board hires a billing firm for ambulance trips (RES 111-21). The contract ends May 4, 2022, and payments go on','Introduced by Petracco, 5-0','2021-05-04_resolution',4,'billing'),
('Rescue squad and ambulances','2021-06-07','Township ambulances start','Township','undated_financial_2021_Adopted_Budget_Presentation',6,'June 7'),
('Rescue squad and ambulances','2023-04-04','The squad is dissolved (ORD 3511). The theft isn\'t mentioned','Introduced by Petracco, 4-0','2023-04-04_ordinance_BOC_Ord_3511',1,'unable to continue rendering emergency medical services'),
('Rescue squad and ambulances','2025-12-02','The Board hires Murray Contracting to renovate the squad building (RES 343-25)','Introduced by Petracco, 5-0','2025-12-02_resolution',16,'interior alterations to 119 Chestnut Street'),
('Rescue squad and ambulances','2026-11-05','After the Township disputes the bill, a settlement to pay $159,485.11 of $242,231.72 goes to the Board (RES 322-26)','No vote on file','2026-11-05_resolution',35,'82,746.61'),

('Federal rescue money','2023-01-03','The Board hires a firm to look into a fuel tank area behind the Public Safety Building (RES 5-23)','Introduced by Petracco, 5-0','2023-01-03_resolution',7,'tank'),
('Federal rescue money','2024-05-21','A new generator for that building is awarded, $1,124,000 (RES 136-24)','Introduced by Tucci, no vote on file','2024-05-21_resolution',5,'1,124,000'),
('Federal rescue money','2024-07-02','Rescue money is voted for the generator, the Board\'s own chambers and two other jobs (ORD 3554)','Introduced by Evans, no vote on file','2024-07-02_ordinance_BOC_Ord_3554',1,'2,593,645.68'),
('Federal rescue money','2024-12-31','Federal deadline to commit the money to a contract','U.S. Treasury','Treasury rescue-plan rules, question 17','',''),
('Federal rescue money','2025-12-31','A year later the Board hires the chambers builder, $802,000 (RES 389-25)','Introduced by Tucci, 4-0, Kelly absent','2025-12-31_resolution',4,'802,000'),
('Federal rescue money','2026-10-06','The Board hires a firm to remove fuel-soaked soil, up to $120,820 (RES 263-26)','Introduced by Tucci, 5-0','2026-10-06_resolution',8,'120,820'),
('Federal rescue money','2026-12-03','The generator cost less than planned. The Board moves the $108,700 left over to the soil job (ORD 3630, ORD 3631)','No vote on file','2026-12-03_ordinance_BOC_Ord_3631',1,'108,700'),
('Federal rescue money','2026-12-31','Federal deadline to spend the money','U.S. Treasury','Treasury rescue-plan rules, question 17','',''),

('Storm Ida','2021-11-04','Evans says borrowing will wait until insurance and federal money are known','Said in public','2021-11-04_minutes',16,'after we receive insurance and FEMA settlement dollars'),
('Storm Ida','2023-09-19','The Board approves borrowing that includes $1,294,881 for the storm. Evans calls it the yearly capital commitment and doesn\'t mention the storm','Introduced by Evans, 5-0','2023-09-19_minutes',39,'the annual commitment for capital spending that we do each year'),
('Storm Ida','2023-12-19','The Board approves $156,579 of police and fire vehicles as an emergency (RES 346-23). The notice gives the storm\'s date, 27 months earlier','Introduced by Petracco, 5-0','2023-12-19_resolution',36,'156,579'),
('Storm Ida','2025-12-31','The storm accounts still hold $1,785,700.64, more than was borrowed','Audit','undated_financial_2025_Audit','',''),

('Affordable housing fund','2020-06-04','The Board lets two projects drop nine affordable apartments in return for $450,000 (RES 124-20)','Introduced by Evans, 4-0','2020-06-04_minutes',50,'The total contribution that has to be made to the trust fund is $450,000'),
('Affordable housing fund','2020-10-19','The Zoning Board approves the second project\'s change, which owed $250,000','Zoning Board, 7-0','2020-10-19_other_board_Zoning_Board_of_Adjustment_minutes',1,'substitute payments to the fund'),
('Affordable housing fund','2024-04-16','The Board commits up to $500,000 to 65 affordable apartments (RES 98-24)','Introduced by Evans, no vote on file','2024-04-16_resolution',10,'500,000'),
('Affordable housing fund','2025-06-03','The Board waives the housing fee for the Franklin Avenue project (RES 139-25), the same night as the Prism settlement','Introduced by Kelly, 5-0','2025-06-03_agenda',4,'waiver of Residential Development Fees'),
('Affordable housing fund','2025-12-31','The fund reports $200,000 of the $450,000, and $0 ever spent on housing','Township report','data/housing_trust_fund.csv','',''),

('Parks jobs','2020-10-06','DeMuro Park is awarded, $669,350 (RES 209-20), 30 days before the Board votes the money (ORD 3458)','Introduced by Tucci, 5-0','2020-10-06_resolution',14,'669,350'),
('Parks jobs','2023-09-19','The Owens Park turf is awarded, about $1 million (RES 208-23), 91 days before the money is voted (ORD 3535)','Introduced by Tucci, 5-0','2023-09-19_resolution',29,'1,001,196.86'),
('Parks jobs','2025-06-17','Glotzbach Field lights and softball field are awarded, $1,203,981 together (RES 158-25, 159-25), 14 days before the money is voted','Introduced by Tucci, 4-0','2025-06-17_resolution',16,'848,981'),

('Two law firms','2016-09-21','The State pension board turns down Evans\'s personal bid to join the pension system. Its minutes list "Thomas Evans; Alan Genitempo, attorney". Genitempo was Nutley\'s Township Attorney then, and is now its Municipal Judge','State pension board','https://nj.gov/treasury/pensions/documents/board-agendas/pers/pers0916.pdf','',''),
('Two law firms','2016-12-29','Three months later Evans introduces and votes for two contracts for Genitempo\'s firm, $90,500 together','Introduced by Evans, 5-0','2016-12-29_resolution',7,'75,000'),
('Two law firms','2023-10-19','The Township\'s labor law firm gives Petracco\'s campaign $300','Campaign file','State election commission file, row 301','',''),
('Two law firms','2023-12-05','The firm\'s next contract says it "has not made any reportable contributions" in the past year (RES 305-23)','Introduced by Petracco, 4-0, Kelly absent','2023-12-05_resolution',6,'has not made any reportable contributions'),
('Two law firms','2024-04-04','The firm gives Petracco $1,000 more, during that contract','Campaign file','State election commission file, row 316','',''),
('Two law firms','2024-10-15','The contract after that says the same thing (RES 294-24)','Introduced by Petracco, 5-0','2024-10-15_resolution',25,'has not made any reportable contributions'),
]
def found(prefix, p, words):   # the file for that date with these words on that page
    f = [x for x in FILES if x.startswith(prefix) and words.lower() in page(x, p).lower()]
    if not f: bad.append(f'timeline: {words!r} is not in {prefix} p.{p}'); return prefix
    return sorted(f)[0]
_tl = []
for c, d, w, who, src, p, words in TL:
    if re.match(r'20\d\d-|undated', src): src = found(src, p, words) if p else sorted(f for f in FILES if f.startswith(src))[0]
    _tl.append((c, d, w, who, src, p, words))
save('case_timeline.csv', ['case', 'date', 'what_happened', 'who_decided', 'source', 'page', 'words_there'], _tl)
check('timeline order', all(a[0] != b[0] or a[1] <= b[1] for a, b in zip(_tl, _tl[1:])), True)
check('squad agreement unfinished at the vote', 'official Memorandum of Agreement yet' in page(found('2021-03-16_minutes', 32, 'only in draft'), 32) or 'official Memorandum of Agreement yet' in page(found('2021-03-16_minutes', 32, 'only in draft'), 31), True)
packet('2021-04-06_minutes', 61, '777 Bloomfield')
packet('2024-10-01_minutes', 19, 'feasibility')
packet('2025-01-07_minutes', 25, 'Over the past two years, through sub-committees'); packet('2025-01-07_minutes', 26, 'which culminated into this event tonight')
packet('2025-09-16_minutes', 46, 'he has abstained from voting on that item'); packet('2020-07-21_minutes', 24, 'my decision to rescind'); packet('2021-03-16_minutes', 32, 'transferred its net assets to the Township as outlined in the Memorandum of Agreement')
packet('2021-11-04_minutes', 11, 'we are not trying to purchase the property'); packet('2023-09-19_minutes', 39, 'the annual commitment for capital spending')
check('Tucci, plain Aye on 777 bill lists', round(sum(paid("replace(upper(vendor),' ','') like '%777NUTLEY%' and meeting_date=?", d) for d in ('2025-01-21', '2025-04-01', '2025-07-01')), 2), 3180000.0)
packet('2025-01-07_minutes', 25, 'ad-hoc committee') if any('ad-hoc committee' in page(f, 25) for f in FILES if f.startswith('2025-01-07_minutes')) else packet('2025-01-07_minutes', 26, 'ad-hoc committee')
packet('2024-12-03_ordinance_BOC_Ord_3574', 2, '43,276')
packet('2025-09-16_minutes', 46, '20,000-square-foot building')
packet('2025-09-16_minutes', 48, 'Education Committee')
packet('2022-11-01_minutes', 122, 'never condemned any property')
packet('2022-11-01_minutes', 122, "that is exactly what we're doing")
packet('2022-11-01_minutes', 123, "I'm not attesting to anything")
packet('2025-06-03_minutes', 11, 'almost brought to fruition about a year ago')
packet('2025-06-03_resolution', 13, 'on or about June 2, 2025')
packet('2023-07-06_minutes', 30, 'the subject of litigation over the past decade or so'); packet('2023-07-06_minutes', 31, '82 of the 85 units being age restricted'); packet('2023-07-06_minutes', 32, '58,696.83')
packet('undated_financial_2021_Adopted_Budget_Presentation', 6, '203,500')
packet('2026-02-04_planning_board', 2, 'non-condemnation')
check('2021 study fees', paid("po_number='21-03338'"), 20298.41)
check('777 paid', paid("replace(upper(vendor),' ','') like '%777NUTLEY%'"), 9046750.0)
check('777 paid by September 2, 2025', (paid("replace(upper(vendor),' ','') like '%777NUTLEY%' and meeting_date<='2025-09-02'"), q("select count(*) from payments where replace(upper(vendor),' ','') like '%777NUTLEY%' and meeting_date<='2025-09-02'")[0][0]), (9030000.0, 11))
check('no gift from the 777 owners', q("select count(*) from campaign_contributions where upper(contributor) like '%GROGAN%' or upper(contributor) like '%CANELLA%' or upper(contributor) like '%GAMBINO%' or upper(contributor) like '%777 NUTLEY%' or upper(contributor) like '%DIAMOND SPRING%'")[0][0], 0)

# who introduced and how each member voted, for every measure in the case files
CASES = {'777 Bloomfield Avenue': 'RES 67-14,RES 74-15,RES 83-21,RES 286-21,RES 299-21,RES 340-21,RES 85-23,RES 138-23,RES 271-24,ORD 3574,ORD 3575,RES 1-25,RES 13-25,RES 379-25',
 'Pool club, Harrison Street': 'RES 184-20,RES 221-20,RES 50-22,RES 137-22,ORD 3497,RES 154-23,RES 144-24,ORD 3562,RES 383-24,ORD 3576',
 'Rest of the Roche site': 'RES 276-21,RES 141-25,RES 144-25,ORD 3589,ORD 3590,RES 188-25,RES 189-25,RES 190-25,ORD 3617',
 'Rescue squad and ambulances': 'RES 154-20,RES 162-20,ORD 3449,RES 66-21,RES 67-21,RES 78-21,RES 110-21,RES 111-21,RES 195-21,RES 232-21,RES 114-22,RES 158-22,ORD 3511,RES 343-25',
 'Federal rescue money': 'RES 5-23,RES 389-25,ORD 3605,RES 213-26,ORD 3625,RES 263-26,RES 278-26',
 'Storm Ida': 'ORD 3481,ORD 3483,RES 212-23,RES 213-23,RES 346-23',
 'Affordable housing fund': 'RES 124-20,RES 64-21,RES 57-24,RES 139-25',
 'Parks jobs': 'RES 209-20,ORD 3458,RES 208-23,ORD 3535,RES 158-25,RES 159-25,RES 166-25',
 'Two law firms': 'RES 142-16,RES 353-16,RES 355-16,RES 286-17,RES 287-17,RES 350-22,RES 304-23,RES 305-23,RES 294-24'}
_spon = {}
for m, d, s in q('select measure_id,meeting_date,sponsor from agenda_items order by meeting_date'):
    if s: _spon.setdefault((m, d), s.title()); _spon.setdefault(m, s.title())
_cv = []
for c, L in CASES.items():
    for m in L.split(','):
        V = {}
        for d, co, v, a in q("select meeting_date,commissioner,vote,action from votes where measure_id=? order by meeting_date", m): V.setdefault((d, a or 'adoption'), {}).setdefault(co.title(), v.title())
        if not V: bad.append(f'no vote on file for {m}')
        for (d, a), x in V.items():
            by = _spon.get((m, d)) or ('Petracco' if m == 'RES 85-23' else 'the Board' if m == 'ORD 3497' else _spon.get(m, ''))
            _cv.append((c, m, d, a, by) + tuple(x.get(n, '') for n in ('Evans', 'Kelly', 'Petracco', 'Rogers', 'Scarpelli', 'Tucci')))
save('case_votes.csv', ['case', 'measure', 'date', 'step', 'introduced_by', 'evans', 'kelly', 'petracco', 'rogers', 'scarpelli', 'tucci'], _cv)
_cc = {k: sum(r[5:].count(k) for r in _cv) for k in ('Aye', 'Nay', 'Abstain', 'Absent')}
print('case votes', len(_cv), _cc, {c: sum(r[0] == c for r in _cv) for c in CASES}, _c28.Counter(r[4] for r in _cv))
check('no votes in the case files', _cc['Nay'], 0)
_r = q("select count(distinct meeting_date),count(distinct meeting_date||measure_id||action),sum(vote in('AYE','NAY','ABSTAIN')),sum(vote='NAY') from votes where meeting_date between '2022-01-01' and '2026-08-31'")[0]
check('commissioners, January 2022 to August 2026', _r, (108, 2093, 9623, 0))
check('no votes since February 20, 2019', q("select meeting_date,measure_id,commissioner from votes where vote='NAY' and meeting_date>='2019-02-20'"), [('2026-09-15', 'RES 254-26', 'KELLY')])

# UUUUU: do contract awards say the finance chief certified the money? A test on every new award of $17,500 to $6 million
_pk = {}
for f, p, t in q("select source_file,page_number,text from pages where source_file like '%_resolution%' and source_file>='2019' order by source_file,page_number"): _pk.setdefault(f, []).append((p, flat(t)))
_RES, _CP = {}, set()
for f, L in _pk.items():
    d, cur = f[:10], None
    for p, T in L:
        m = re.search(r'\bNo\.? ?:? ?(\d{1,3}) ?[-–] ?(\d\d)\b', T[:700])
        if (re.search('AFFIDAVIT', T[:220]) or 'do hereby certify that funds are available' in T) and not re.search('Resolution Introduced by', T[:700]):   # a money certificate posted as its own page
            n = re.search(r'Res(?:olution)?\.? ?(?:#|No\.?)? ?#? ?(\d{1,3}) ?[-–] ?(\d\d)', T[:300]); k = (d, f'{int(n[1])}-{n[2]}') if n else cur
            if k: _CP.add(k)
        elif m and re.search('Introduced|Resolution', T[:700], re.I): cur = (d, f'{int(m[1])}-{m[2]}'); _RES.setdefault(cur, [f, p, '']); _RES[cur][2] += ' ' + T
        elif cur: _RES[cur][2] += ' ' + T
_EXC = r'Chapter 159|40A:4-87|40A:4-20|40A:4-19|40A:4-59|refund|raffle|grant (?:application|agreement)|accept (?:an? )?(?:award|funds|sub)|subgrant|subaward|shared services? agreement|bond anticipation|issuance of|memorandum of (?:agreement|understanding)|settlement agreement|surplus|highest bidder|amend(?:ing|ment)|change order|extension|extend(?:ing|ed)?\b|third year|second year|option year|renewal|increase|Municipal Alliance|Community Development Block|lease agreement|Arbor Hills|pistol range|HEALTHCARE NETWORK|Retarded Citizens|insurance fund|joint insurance|redeveloper|redevelopment agreement|tax appeal|PERS|salary|salaries|rescind'
_NEW = r'(?:is|be|are|and) (?:hereby )?(?:awarded|hired|retained|appointed)|award(?:ing|s)? (?:of )?(?:a |the )?(?:professional |non-?fair|service|public )?.{0,40}contract|enter into (?:a|an) (?:.{0,30})?(?:contract|agreement)|AUTHORIZING THE (?:ENGAGEMENT|AWARD|PURCHASE)|authorizes? the (?:purchase|award)|professional services? (?:contract|agreement)'
_NOT = r'ENABLING RESOLUTION|Township of Montclair|FEDERAL AID AGREEMENT|towing companies|Family Services Bureau|Recreation and Open Space Trust Fund'
_CW = r'certif\w*.{0,120}?(?:chief financial|finance officer|CFO|treasurer|availab|funds)|(?:chief financial|finance officer|CFO|treasurer|funds?|availab\w+).{0,160}?certif'
_sp = {}
for d, m, s in q("select meeting_date,measure_id,sponsor from agenda_items where measure_id like 'RES %' and meeting_date>='2019'"): _sp.setdefault((d, re.sub('^RES 0*', '', m)), s)
_aw = []
for k, (f, p, T) in _RES.items():
    if re.search(_EXC, T[:1500], re.I) or not re.search(_NEW, T, re.I) or re.search(_NOT, T, re.I): continue
    a = max([float(x.replace(',', '')) for x in re.findall(r'\$ ?(\d{1,3}(?:,\d{3})+(?:\.\d\d)?)', T)] or [0])
    if not 17500 <= a <= 6000000: continue
    m = re.search(r'Introduced by:? ?.{0,60}?(Tucci|Evans|Scarpelli|Petracco|Kelly|Rogers)', T[:500], re.I)
    U = re.sub(r'Business Entity Disclosure Certification.{0,260}|(?:Township|Municipal) Clerk of.{0,300}', '', T, flags=re.I)
    _aw.append((k[0], 'RES ' + k[1], ((_sp.get(k) or (m[1] if m else '')) or 'not readable').title(), f'{a:.2f}', 'yes' if re.search(_CW, U, re.I) or k in _CP else 'no', 'yes' if k in _CP else 'no', f, p))
save('award_certifications.csv', ['date', 'resolution', 'introduced_by', 'largest_amount_printed', 'says_finance_chief_certified_or_will', 'certificate_page_posted', 'source', 'page'], _aw)
_no = [r for r in _aw if r[4] == 'no']
check('awards tested', (len(_aw), len(_no), sum(float(r[3]) >= 100000 for r in _aw)), (146, 7, 59))
check('awards with no certification', [r[1] for r in _no], ['RES 209-20', 'RES 253-21', 'RES 117-22', 'RES 339-22', 'RES 269-23', 'RES 158-25', 'RES 159-25'])
check('all introduced by Tucci', {r[2] for r in _no}, {'Tucci'})
_ch = 1.0
for i in range(7): _ch *= (74 - i) / (146 - i)
check('odds of all seven in one department by chance', round(100 * _ch, 1), 0.7)
print('awards by introducer', {s: (sum(r[2] == s for r in _aw), sum(r[2] == s and r[4] == 'yes' for r in _aw)) for s in {r[2] for r in _aw}}, 'printed sum', sum(float(r[3]) for r in _no))
_seven = {'209-20': 669350, '253-21': 250000, '117-22': 124355, '339-22': 950000, '269-23': 241125, '158-25': 355000, '159-25': 848981}
check('the seven contracts', sum(_seven.values()), 3438811)
for f, p, w in (('2020-10-06_resolution', 14, '669,350'), ('2021-09-21_resolution', 30, '250,000'), ('2022-04-19_resolution', 12, '124,355'), ('2022-12-06_resolution', 6, '950,000'), ('2023-11-09_resolution', 10, '241,125'), ('2025-06-17_resolution', 15, '355,000'), ('2025-06-17_resolution', 16, '848,981')): packet(f, p, w)
for m, t in (('RES 288-21', '39,900'), ('RES 22-24', '245,945'), ('RES 77-26', '30,183.68')): check(f'change order {m}', any(t in x for x, in q('select description from agenda_items where measure_id=?', m)), True)
check('Keystone, Premier and ATT paid', (paid("po_number='25-02108'"), paid("po_number='21-03397'"), paid("po_number='24-00655'"), paid("po_number='25-02109'")), (879164.62, 280400.0, 245945.0, 355000.0))

# the yearly surplus cycle, from the audits
SUR = [(2013, 4648475.69, 4654000, 5894547.66, 'the 2014 audit p.13'), (2014, 4728412.69, 4654000, 5968960.35, 'the 2014 audit p.13; the scan reads 4,128,412.69, but only 4,728,412.69 fits the balance'), (2015, 4637604.74, 4654000, 5952565.09, 'the 2016 audit p.13'), (2016, 5085358.13, 4654000, 6383923.22, 'the 2016 audit p.13'), (2017, 5037474.59, 5104000, 6317397.81, 'the 2017 audit p.12'), (2018, 4714728.76, 4654000, 6378126.57, 'the 2018 audit p.12'), (2019, 5077466.25, 5027114, 6428478.82, 'the 2020 audit p.14'), (2020, 4836034.44, 5000000, 6264513.26, 'the 2020 audit p.14'), (2021, 5340856.50, 5000000, 6605369.76, 'the 2021 audit p.14'), (2022, 5546877.98, 5000000, 7152247.74, 'the 2022 audit p.14'), (2023, 5709414.90, 5000000, 7861662.64, 'the 2023 audit p.14'), (2024, 5949418.18, 5513000, 8298080.82, 'the 2024 audit p.15'), (2025, 5607408.21, 5000000, 8905489.03, 'the 2025 audit p.14')]
for a, b in zip(SUR, SUR[1:]): check(f'surplus balances {b[0]}', round(a[3] + b[1] - b[2], 2), b[3])
for y, x, u, e, s in SUR[2:]:
    A = max(int(re.search(r'\d{4}', s)[0]), 2016)
    if APDF[A] is None: SKIPPED[0] += 1
    else: check(f'surplus in the audit {y}', all(f'{v:,.2f}' in APDF[A] for v in (x, e)), True)
save('surplus_cycle.csv', ['year', 'left_over_at_year_end', 'surplus_spent_in_that_budget', 'surplus_balance_at_year_end', 'source'], [(y, f'{x:.2f}', f'{u:.2f}', f'{e:.2f}', s) for y, x, u, e, s in SUR])
_s = [r for r in SUR if r[0] >= 2014]; check('surplus cycle 2014 to 2025', (round(sum(r[1] for r in _s), 2), sum(r[2] for r in _s), round(SUR[-1][3] - SUR[0][3], 2)), (62271055.37, 59260114, 3010941.37))

# ZZZZZ: the ambulance service: its income, its own cost lines, and fire pay
_ec = {2022: ('undated_financial_2023_Adopted_Municipal_Budget', 56, 209107.76, 109953.47), 2023: ('undated_financial_2024_Adopted_Municipal_Budget', 47, 119991.04, 130720.95), 2024: ('undated_financial_2025_Adopted_Municipal_Budget', 39, 101093.58, 228718.61), 2025: ('undated_financial_2026_Adopted_Municipal_Budget', 33, 104213.04, 201844.34)}
for y, (f, p, a, b) in _ec.items(): packet(f, p, f'{a:,.2f}'); packet(f, p, f'{b:,.2f}')
_ei = {2021: 246605.28, 2022: 718832.92, 2023: 727916.87, 2024: 746283.07, 2025: 735389.31}
_fp = {2018: 3482298.59, 2019: 3568582.28, 2020: 3779399.58, 2021: 4129506.48, 2022: 4468379.08, 2023: 4545944.85, 2024: 5206803.35, 2025: 5594975.35}
for y, v in _fp.items(): in_audit(y, 'Salaries and Wages', v)
for y, v in _ei.items(): in_audit(y, 'Emergency Management Services Transportation Billing', v)
in_audit(2020, 'Salaries & Wages', 9361248.54); in_audit(2025, 'Salaries and Wages', 10550935.04)
save('ambulance_income_and_fire_pay.csv', ['year', 'ambulance_billing_income', 'ambulance_salaries_charged', 'ambulance_other_costs_charged', 'income_minus_those_costs', 'fire_salaries_charged', 'cost_source', 'cost_page'],
     [(y, f'{_ei[y]:.2f}' if y in _ei else '', *((f'{_ec[y][2]:.2f}', f'{_ec[y][3]:.2f}', f'{_ei[y]-_ec[y][2]-_ec[y][3]:.2f}') if y in _ec else ('', '', '')), f'{v:.2f}', *((sorted(f for f in FILES if f.startswith(_ec[y][0]))[0], _ec[y][1]) if y in _ec else ('', ''))) for y, v in _fp.items()])
check('ambulance income over its cost lines', (round(sum(_ei[y] for y in _ec), 2), round(sum(a + b for _, _, a, b in _ec.values()), 2)), (2928422.17, 1205642.79))
check('fire pay up since 2020', (round(100 * (_fp[2025] / _fp[2020] - 1)), round(sum(_fp[y] - _fp[2020] for y in range(2022, 2026)), 2), round(100 * (10550935.04 / 9361248.54 - 1))), (48, 4698504.31, 13))

# agreements the Board approved in these cases, and whether the agreement itself is posted
AGR = [('Rescue squad and ambulances', '2021-03-16', 'RES 66-21', 'Takeover agreement with the squad', 'Signed April 5, 2021, 20 days after the vote'),
 ('Rescue squad and ambulances', '2021-05-04', 'RES 110-21', 'Lease of the squad\'s vehicles', 'The resolution lists the vehicles, not the lease terms'),
 ('Rescue squad and ambulances', '2021-08-17', 'RES 195-21', 'The squad\'s plan to dissolve', 'On the June 15 agenda as RES 140-21; the signed RES 140-21 is a closed session instead'),
 ('Pool club, Harrison Street', '2022-05-03', 'RES 137-22', 'Lawsuit settlement', 'Only a one-page resolution is posted'),
 ('Pool club, Harrison Street', '2023-07-06', 'RES 154-23', 'Redevelopment agreement', 'The Board\'s lawyer summarized it aloud'),
 ('Pool club, Harrison Street', '2024-09-03', 'ORD 3562', 'Tax agreement', 'The ordinance is posted without it'),
 ('Rest of the Roche site', '2025-06-03', 'RES 141-25', 'Settlement of all lawsuits with Prism', 'Given to the commissioners on or about June 2, voted June 3, changed by July 15'),
 ('Rest of the Roche site', '2025-06-17', 'RES 144-25', 'Settlement paying Prism $177,996.71', 'Approved "in a form acceptable to the Township Attorney"'),
 ('Rest of the Roche site', '2025-07-15', 'RES 189-25', 'Redevelopment agreement for the Innovation Center', 'Approved "in a form acceptable to counsel"'),
 ('777 Bloomfield Avenue', '2025-01-07', 'RES 1-25', 'Installment purchase agreement', 'Sets who renovates, to whose plans and when each payment is due'),
 ('777 Bloomfield Avenue', '2025-08-04', 'School board vote', 'The school district\'s agreement to use 777', 'The school audit gives the rent, $220,000 a year'),
 ('Rescue squad and ambulances', '2026-11-05', 'RES 322-26', 'Settlement of the Murray Contracting bill', 'The resolution gives the totals')]
save('agreements_not_posted.csv', ['case', 'date', 'measure', 'agreement', 'what_the_record_says'], AGR)
packet('2025-06-17_agenda', 3, 'in a form acceptable to the Township Attorney'); packet('2025-07-15_resolution', 7, 'in a form acceptable to counsel for the Township')
_who = re.compile(r'PB Nutclif|Prism|Diamond Spring|777 Nutley|Nutley Volunteer|Rescue Squad|Soho Park|Murr[ae]?y Contracting', re.I); _is = re.compile(r'IN WITNESS WHEREOF|THIS (?:[A-Z\-]+ ){0,6}AGREEMENT')
_ag = [(f, bool(_who.search(flat(t)))) for f, t in q("select source_file,text from pages where source_file>='2016' and source_file not like 'N.J.S.A%' and text like '%greement%' and source_file not like '%minutes%' and source_file not like '%agenda%'") if _is.search(flat(t))]
print('posted agreements of any kind', len({f for f, _ in _ag}), 'with these parties', sum(w for _, w in _ag))
check('agreements with these parties posted', sum(w for _, w in _ag), 0); check('the search does find the one posted agreement, the County ambulance', any(f.startswith('2022-04-05_resolution') for f, _ in _ag), True); packet('2022-04-05_resolution', 18, 'THIS AGREEMENT is made by and between'); packet('2022-04-05_resolution', 19, 'Nutley Fire Department EMTs')

# XXXXX: open disagreement: the commissioners beside the school board (school board rows read by hand from its minutes)
save('split_votes_compared.csv', ['body', 'date', 'question', 'yes_no', 'source'],
 [('School board', '2023-05-22', 'Administration Resolution 4', 'Two members voted no, one abstained; passed', BOE.format('2023-05-22')),
  ('School board', '2023-05-22', 'One check on the bill list', 'One member voted no; passed', BOE.format('2023-05-22')),
  ('School board', '2023-06-26', 'One personnel item', 'One member voted no; passed', BOE.format('2023-06-26')),
  ('School board', '2024-05-07', 'Final budget (voted when the meeting resumed May 16)', '8-1', BOE.format('2024-05-07')),
  ('School board', '2024-05-20', 'Ending public comment', '4-5, failed', BOE.format('2024-05-20')),
  ('School board', '2024-06-17', 'Finance Resolution 21', 'One member voted no; passed', BOE.format('2024-06-17')),
  ('School board', '2025-04-10', 'Tax levy increase of $2,615,000', '2-7, failed', BOE.format('2025-04-10')),
  ('School board', '2025-04-10', 'Tax levy increase of $1,000,000', '3-6, failed', BOE.format('2025-04-10')),
  ('Commissioners', 'January 2022 to August 2026', '2,093 votes on measures over 108 meetings', '9,623 individual votes, none of them no', 'votes table')])
save('school_closed_sessions_property.csv', ['date', 'words', 'source'], [(d, 'property acquisition', BOE.format(d)) for d in '2022-11-22 2023-01-30 2023-02-22 2023-03-20 2023-06-26 2023-07-18 2023-11-28 2023-12-11 2024-01-03 2024-01-29 2024-02-03 2024-02-07 2024-02-26 2024-03-09'.split()])

# firms paid in these cases, all Township work since 2016. Names are squeezed to letters first, because the scans split and misspell them
FIRMS28 = [('Advanced Mechanical', 'heating and cooling', 'ADVANCEDMECH', 'Parks jobs (library), and yearly service contracts', (156, 3244277.38)), ('Inglesino firm', 'law', 'NGLESINO', 'Pool club; rest of the Roche site; ambulances; housing settlement', (386, 2946529.06)),
 ('Pennoni', 'engineering', 'PENNONI', 'Reviews of private projects, including the Roche site; many Township jobs', (677, 2111407.73)), ('Athletic Fields of America', 'turf', 'ATHLETICFIELDS', 'Parks jobs (Owens Park)', (11, 1227710.50)),
 ('Montillo Electric', 'electrical', 'MONTILLO', 'Rescue money (generator)', (17, 1148455.00)), ('Keystone Sports', 'fields', 'KEYSTONESP', 'Parks jobs (Glotzbach Field)', (6, 880414.62)), ('American Athletic', 'courts and tracks', 'AMERICANATHLETIC', 'Parks jobs (DeMuro Park)', (3, 841438.45)),
 ('Thomas Greco Publishing', 'government relations', 'THOMASGRECO', 'Rest of the Roche site', (57, 379250.00)), ('Viridian Environmental', 'environmental', 'V[IE]RIDIAN', 'Rescue money (fuel tank area)', (68, 350949.65)), ('Coronis Health / Revenue Guard', 'ambulance billing', 'CORONIS', 'Rescue squad and ambulances', (55, 320025.60)),
 ('Antonelli firm', 'labor law', 'ANTONELLI', 'Two law firms', (32, 280655.00)), ("O'Toole Scrivo", 'law', 'OTOOLE', 'Rest of the Roche site (settlement)', (44, 276907.50)), ('DMR Architects', 'planning', '^DMR', '777 Bloomfield (2021 study); pool club study and plan; Roche', (58, 242433.28)),
 ('Dassa-Haines', 'architect', 'HAINES', "Rescue money (chambers); squad building; also the 777 sellers' architect", (16, 92430.50))]
_sq28 = [(re.sub('[^A-Z]', '', (v or '').upper()), a) for v, a in q('select vendor,amount from payments')]
_fr = []
for n, w, pat, c, want in FIRMS28:
    x = [a for v, a in _sq28 if re.search(pat, v)]; check(f'paid to {n}', (len(x), round(sum(x), 2)), want); _fr.append((n, w, c, len(x), f'{sum(x):.2f}'))
save('case_firms.csv', ['firm', 'work', 'cases', 'payments_since_2016', 'paid_since_2016_all_work'], sorted(_fr, key=lambda r: -float(r[4])))

# who gained and who paid. "Gained" means money, land or freedom to act went their way
GAIN = [
 ('777 Bloomfield Avenue', 'Sellers: 777 Nutley, LLC and the related owner of the corner lot', 'Gained', 'Paid $1,800,000 in December 2023; the deed two years later was for $9,800,000', 'Their renovation bill isn\'t public. Evans told the public about $7 million; the permits declare $1,256,000. So the margin could be anywhere from about $1.0 million to $6.7 million', 'YYY, ZZZ, data/purchase_777_timeline.csv'),
 ('777 Bloomfield Avenue', 'School district', 'Gained', 'Ten preschool classrooms and offices for $220,000 a year', 'About $5.08 a square foot on 43,276 square feet', 'WATER_AND_BUILDING_PERMITS.md, reports/cross_board_audit/06'),
 ('777 Bloomfield Avenue', 'Township taxpayers', 'Paid', '$8,000,000 borrowed; $340,104.37 in interest budgeted for 2026, against $220,000 in rent', 'They own the building. The Township says the debt moves to the schools in 2032', 'TAX and debt findings; HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('777 Bloomfield Avenue', 'Commissioner Tucci', 'No gain found', 'A brother owned a quarter of the selling company', 'Tucci abstained on every direct vote on 777 that is on file, though not on all the bill lists that paid the sellers, and says "I have no interest whatsoever in that building"', 'YYY'),
 ('Pool club, Harrison Street', 'Owners: Robert Grogan and John Canella', 'Gained', 'Sold the site for $6,150,000 in August 2024, after the plan and agreement were approved', 'What they paid for it isn\'t on file', 'ZZZ, reports/who_sells_to_whom.md'),
 ('Pool club, Harrison Street', 'Buyer: Soho Park Realty', 'Gained', 'An approved 85-apartment project with its tax deal', 'It also took on the obligation to build', 'ORD 3576'),
 ('Pool club, Harrison Street', 'Township', 'Mixed', 'The lawsuits ended, $58,696.83 of its costs were repaid and an unused site gets housing', 'It gives up normal taxes for the length of the tax deal', 'RES 154-23 minutes p.32'),
 ('Rest of the Roche site', 'Prism, the owner', 'Gained', 'Two new building plans, a 30-year promise on one of them, $177,996.71 and an end to the lawsuits', 'It gave up a truck warehouse', 'NNN'),
 ('Rest of the Roche site', 'Township', 'Mixed', 'The lawsuits ended, with affordable housing and a large new tenant promised', 'It can\'t change the Kingsland Street plan for 30 years without the owner\'s consent', 'NNN'),
 ('Rest of the Roche site', 'Neighbors of 275 Kingsland Street', 'Carry the risk', 'A data center is allowed, with no limit on power or water', 'No application is on file, and the commissioners must still sign an agreement', 'NNN'),
 ('Rescue squad and ambulances', 'Township', 'Mixed', 'The building, the vehicles and $255,144.08 the squad handed over', 'It took on the building repairs and a round-the-clock service', 'SSSSS, QQQQ'),
 ('Rescue squad and ambulances', 'Residents', 'Mixed', 'From 2022 to 2025 ambulance bills brought in $1,722,779.38 more than the service\'s own cost lines', 'Fire pay rose 48% from 2020 to 2025. The ambulance crews belong to the Fire Department, but the audits don\'t say how much of the rise is theirs', 'ZZZZZ'),
 ('Rescue squad and ambulances', 'Fire department', 'Gained', 'Budgeted firefighters went from 39 to 48', 'Ambulance work is only one reason; a new union contract is another', 'data/ambulance_income_and_fire_pay.csv'),
 ('Rescue squad and ambulances', 'The volunteer squad', 'Lost', 'It reported $131,527 lost to fraud, then gave up its name, building and money', 'It told the IRS and the State about the fraud', 'ORGANIZATIONS.md'),
 ('Federal rescue money', 'The Board', 'Gained', '$502,479.68 of federal money set aside for its own meeting room', 'The room also serves the public', 'X, Y'),
 ('Federal rescue money', 'Public Safety Building', 'Gained', 'A new generator for $1,015,300', '', 'MMM'),
 ('Federal rescue money', 'Taxpayers', 'Carry the risk', '$108,700 moved to a job hired after the federal cutoff', 'If the Treasury objects, local money would have to replace it', 'MMM, RRR'),
 ('Storm Ida', 'Taxpayers', 'Paid', 'Interest on $1,294,881 borrowed, about $273,000 over ten years by my estimate', '$1,785,700.64 is unspent and still belongs to the Township', 'GGGGG'),
 ('Storm Ida', 'Police and fire departments', 'Gained', '$156,579 of vehicles bought without bids', 'They needed vehicles, and a State contract may have covered them', '8'),
 ('Affordable housing fund', 'Two developers', 'Gained', 'Nine fewer affordable apartments. One $250,000 payment doesn\'t show in the fund', 'It may be due later or held elsewhere', 'ZZ'),
 ('Affordable housing fund', 'Households who need repairs or lower rent', 'Not yet helped', '$0 of $1,482,699.14 spent on housing', '$1,251,662.73 is still there to spend', 'ZZ'),
 ('Parks jobs', 'Park users', 'Gained', 'New courts, turf, lights and fields, much of it paid for by State grants', '', 'EEE, FFF'),
 ('Parks jobs', 'Township cash', 'Carries the risk', 'Work is paid for before the State pays the grant', 'The Owens Park grant was still owed at the end of 2025', 'EEE'),
 ('Two law firms', 'Petracco\'s campaign', 'Gained', '$1,300 from the Township\'s labor law firm', '', 'R'),
 ('Two law firms', 'The labor law firm', 'Gained', '$280,655.00 since 2023', 'It did the legal work it was paid for', 'R'),
 ('Two law firms', 'The Township Attorney\'s firm', 'Gained', '$210,500 in contracts Evans voted for after the pension meeting', 'Genitempo was already the Township Attorney before the pension case', 'NNNNN'),
 ('The yearly budget cushion', 'The Board', 'Gained', 'About $5 million a year it can count on, and $15,347,000 moved into savings since 2018', 'It\'s legal, and it helps the credit rating', 'II, KK'),
 ('The yearly budget cushion', 'Current taxpayers', 'Paid', 'Money that wasn\'t needed that year: $15,347,000 moved into savings since 2018, and $3,010,941.37 more surplus than in 2013', 'Most of the cushion comes back: $59,260,114 of it held down later taxes from 2014 to 2025', 'II, KK')]
save('case_gains_and_costs.csv', ['case', 'who', 'gained_or_paid', 'what', 'other_side_or_what_is_unknown', 'where_it_comes_from'], GAIN)
for y, p, n in ((2021, 8, 39), (2022, 8, 39), (2023, 8, 39), (2024, 8, 44), (2025, 9, 44), (2026, 9, 48)): packet(f'undated_financial_{y}_Adopted_User_Friendly_Budget', p, f'Fire Fighters (Including Superior Officers) {n}.00')
check('ambulance surplus over its cost lines', round(2928422.17 - 1205642.79, 2), 1722779.38)
check('777 margin range', (round(9.8 - 1.8 - 7.0, 1), round(9.8 - 1.8 - 1.256, 1)), (1.0, 6.7)); check('rent a square foot', round(220000 / 43276, 2), 5.08)

# more than one explanation for each case, tested against the same facts
EXPL = [
 ('777 Bloomfield Avenue', 'The schools were the first buyer, ran out of money, and the Township stepped in', 'Fits best', 'School closed sessions on property run from November 2022 to two days after the shortfall came to light in March 2024, then stop. The schools told the commissioners about the shortfall that month, and the Township started in October', 'No record says those sessions were about 777'),
 ('777 Bloomfield Avenue', 'The investors saw a cheap building and guessed right', 'Fits', 'They also bought 38 units next door at 800 Bloomfield the same day, which the Township hasn\'t bought. Tucci says there was a for-sale sign', 'Nobody has shown the listing'),
 ('777 Bloomfield Avenue', 'Someone told the investors a public buyer was coming', 'Can\'t rule out; no evidence it happened', 'Tucci sat on the committee discussing "additional sites" six months before a brother\'s group bought. The Board had ordered a study of both lots in 2021', 'Nothing on file shows anyone told anyone anything'),
 ('Pool club, Harrison Street', 'The Township used the threat of condemnation to end a long fight and get housing built', 'Fits best', 'Declared condemnable in February 2022, settled in May, plan adopted in August', 'The lawsuits were older than the study, and the owner may have wanted the deal anyway'),
 ('Pool club, Harrison Street', 'The Township favored these owners', 'Weak', 'The sale came after the plan and agreement added value', 'The owners sued the Township, and every step was voted in public'),
 ('Rest of the Roche site', 'Both sides used pressure until a deal was better than court', 'Fits best', 'Prism sued by October 2021, the Board authorized condemnation in November, and both ended in the 2025 settlement', 'The settlement isn\'t posted, so what each side gave is only partly known'),
 ('Rest of the Roche site', 'The Township traded away control to end the lawsuits', 'Partly', 'The 30-year lock appears only in plans for this owner', 'The commissioners must still sign an agreement before a data center can be built'),
 ('Rescue squad and ambulances', 'The squad collapsed after a reported theft and the Township had to act', 'Fits best', 'The reported loss, the squad\'s vote to dissolve and the quick takeover', 'The Board dropped its own audit after 12 days, and I found no replacement. Its takeover resolution doesn\'t mention the theft'),
 ('Rescue squad and ambulances', 'The Township wanted the ambulance income', 'Partly', 'It asked for billing bids the night of the takeover, and income has beaten the service\'s own cost lines every full year', 'Fire pay rose by more than that income'),
 ('Federal rescue money', 'Projects ran late and the money was moved to beat the deadlines', 'Fits best', 'The chambers builder was hired a year after the commitment deadline, and the last $108,700 moved four weeks before the spending deadline', 'An earlier contract might cover the work'),
 ('Storm Ida', 'The Township borrowed on its usual schedule, before the last of the aid was known', 'Fits best', 'Evans called it the annual capital commitment and didn\'t mention the storm. The largest federal approval came five weeks after the bids', 'On sale day the storm accounts may still have been short'),
 ('Storm Ida', 'The storm date was used to skip bidding on vehicles', 'Can\'t rule out', 'The emergency notice gives a date 27 months earlier', 'Vehicles were scarce, and a State contract may have applied'),
 ('Affordable housing fund', 'The money and the tracking were never followed up', 'Fits best', 'No program, no spending and no $250,000 five years later', 'A due date or a court change could explain it'),
 ('Parks jobs', 'Awards were hurried to keep projects moving, and paperwork lagged', 'Fits best', 'All seven name a grant or capital ordinance, and other parks jobs were certified', 'Other departments never left the certificate out'),
 ('Parks jobs', 'The certificates exist but weren\'t mentioned or posted', 'Can\'t rule out', 'Most certificates aren\'t posted for any department', 'State rules say the resolution itself must recite it'),
 ('Two law firms', 'The firms got routine renewals, and nobody checked the gift file', 'Fits best', 'Both firms had the work before the gifts or the pension meeting', 'The gift file is public and takes minutes to check'),
 ('The yearly budget cushion', 'Careful budgeting that never gets loosened', 'Fits best', 'The same $5 million comes back every year', 'Residents were told only "a few million dollars" when one asked about savings')]
save('case_explanations.csv', ['case', 'explanation', 'how_well_it_fits_my_judgment', 'facts_for', 'facts_against'], EXPL)
_cs28 = {r[0] for r in TL} | {'The yearly budget cushion'}
check('every case has gains and explanations', ({r[0] for r in GAIN}, {r[0] for r in EXPL}), (_cs28, _cs28))
_ls = list(csv.DictReader(open(os.path.join(HERE, 'data', 'leftover_money_to_savings.csv'))))
check('moved into savings since 2018', sum(float(v or 0) for r in _ls for k, v in r.items() if k not in ('year', 'audit_page')), 15347000.0)

# what has been collected, what each kind of record can and can't show, and how it joins to the others
def _nf(pat): return sum(1 for f in FILES if re.search(pat, f))
_tw = [f for f in FILES if not f.startswith('N.J.S.A')]
SRC = [('Agendas', _nf(r'^20\d\d-\d\d-\d\d_agenda'), 'What was up for a vote, and which commissioner brought it', 'What was said, or whether it passed', 'Date and measure number', 'Good for every year'),
 ('Minutes', _nf(r'^20\d\d-\d\d-\d\d_minutes'), 'What was said, by whom, and spoken votes', 'What was said in closed session', 'Date and measure number', 'Thin: 9 of 24 meetings in 2024 and in 2026'),
 ('Signed resolutions', _nf(r'^20\d\d-\d\d-\d\d_resolution'), 'The exact terms, the vote sheet and sometimes the money certificate', 'The agreement behind them, which is rarely attached', 'Measure number', 'Good; many are scans'),
 ('Ordinances', _nf(r'^20\d\d-\d\d-\d\d_ordinance'), 'Money voted, borrowing, zoning and tax deals', 'Whether the plan was followed', 'Ordinance number', 'Good'),
 ('Bill lists', _nf(r'bill_list'), 'Who was paid, how much, when and from which department', 'What was bought, or whether it was delivered', 'Purchase order number', 'Good since 2016; one list has no payees and one is missing'),
 ('Audits, budgets and debt statements', _nf(r'_financial_'), 'Year totals checked by an outside firm', 'Single purchases', 'Year and account', 'Good since 2014'),
 ('Planning, Zoning and other boards', _nf(r'_(planning_board|other_board)_'), 'Who owns an applicant company, and its lawyer, architect and engineer', 'Private contracts between them', 'Block and lot, company name', 'Zoning minutes are missing for some months'),
 ('Legal notices', _nf(r'_public_notice_'), 'Bids invited, contracts awarded and hearings called', 'What was never noticed', 'Measure number', 'Good; read once in December 2026'),
 ('Township news posts', _nf(r'^20\d\d-\d\d-\d\d_news|_news_'), 'What residents were told', 'Whether it was true', 'Date', 'Good since 2014'),
 ('State campaign gift file', q('select count(*) from campaign_contributions')[0][0], 'Who gave to whom, when and how much', 'Small gifts, or why someone gave', 'Name only, the weakest link', 'Employers are often blank'),
 ('County deeds', 'by hand', 'Who sold, who bought, the price and the date', 'Who stands behind a company', 'Block and lot', 'Read only for the sites in these reports'),
 ('School board minutes', 97, 'The other side of shared deals, and closed-session topics', 'What was said in closed session', 'Date', 'January 2022 to August 2026'),
 ('State and federal files', 'by hand', 'Grants, permits, water orders, pensions and nonprofit tax returns', 'Anything after the file was last updated', 'Project, permit or tax number', 'Each has its own cutoff date')]
save('source_map.csv', ['kind_of_record', 'how_many_files_or_rows', 'what_it_can_show', 'what_it_cannot_show', 'what_joins_it_to_the_others', 'how_complete'], SRC)
print('Township files', len(_tw), 'pages', q("select count(*) from pages where source_file not like 'N.J.S.A%'")[0][0], 'meetings with votes', q('select count(distinct meeting_date) from votes')[0][0], [(r[0], r[1]) for r in SRC])
print('payments with fixes', q('select count(*),round(sum(amount),2),min(meeting_date),max(meeting_date) from payments')[0])

# the other words and figures HOW_IT_UNFOLDED.md relies on
packet('2021-11-04_resolution', 36, 'good faith negotiations for purposes of securing title'); packet('2021-11-04_minutes', 43, 'authorizes the commencement of the condemnation process')
packet('2021-11-04_minutes', 11, 'it may become a bit clearer'); packet('2025-06-03_minutes', 11, 'I assume no one has any questions'); packet('2025-07-15_resolution', 8, 'on or about June 2, 2025')
packet('2022-11-01_minutes', 122, 'never condemned any property, but that created the market forces'); packet('2015-03-03_minutes', 45, 'with the noted exclusion of Block 102, Lot 9; Block 2100, Lot 9; and Block 2304, Lot 18')
packet('2021-11-30_minutes', 108, 'extending outwards'); packet('2020-07-21_minutes', 15, 'they refused to provide the documents'); packet('2021-03-16_minutes', 29, 'ambulance transport billing service')
packet('2025-09-16_minutes', 48, 'I have no interest whatsoever in that building'); packet('2025-09-16_minutes', 49, 'there was a for-sale sign'); packet('2023-06-08_minutes', 37, 'additional sites for pre-K')
check('ethics law: personal involvement', 'personal involvement that might reasonably be expected to impair his objectivity or independence of judgment' in flat(law('N.J.S.A. 40A:9-22.5')), True)
check('ethics law: immediate family', 'the spouse or dependent child of a local government officer or employee residing in the same household' in flat(law('N.J.S.A. 40A:9-22.3')), True)
check('ethics law: anyone may complain', 'signed written complaint by any person' in flat(law('N.J.S.A. 40A:9-22.9')), True)
check('emergency law', 'requires the immediate delivery of goods' in flat(law('N.J.S.A. 40A:11-6')), True)
check('gift limit law', 'in excess of $17,500' in flat(law('N.J.S.A. 19:44A-20.5')), True)
_in28 = {}
for r in csv.DictReader(open(HERE + '/data/case_votes.csv')): _in28[r['introduced_by']] = _in28.get(r['introduced_by'], 0) + 1
check('who introduced the 88 votes', (_in28['Evans'], _in28['Petracco'], _in28['Tucci'], _in28['Kelly'], _in28['Scarpelli'], sum(_in28.values())), (29, 22, 21, 9, 4, 88))
check('leftovers moved to savings', sum(float(v or 0) for r in csv.DictReader(open(HERE + '/data/leftover_money_to_savings.csv')) for k, v in r.items() if k not in ('year', 'audit_page')), 15347000.0)
check('planner paid for the 2021 study', paid("po_number='21-03338'"), 20298.41)
packet('undated_financial_2014_Adopted_Municipal_Budget', 21, '38,379,597.11'); packet('undated_financial_2026_Introduced_Municipal_Budget', 1, '45,728,221.22')
packet('2025-07-15_resolution', 8, 'in a form and content acceptable to legal counsel for the Township')
in_audit(2020, 'Salaries & Wages', 9361248.54); in_audit(2025, 'Salaries and Wages', 10550935.04)
check('police pay up, percent', round(100 * (10550935.04 / 9361248.54 - 1)), 13)

# ---------- twenty-ninth review: WHAT_RESIDENTS_COULD_SEE.md ----------
# posting_times.csv holds the time the Township's file server gives for each posted file (made by hand from those servers)
def _mid29(v): v = sorted(v); return v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2
_PT = list(csv.DictReader(open(os.path.join(HERE, 'data', 'posting_times.csv'))))
_band29 = lambda h: '2 days or more ahead' if h >= 48 else '1 to 2 days ahead' if h >= 24 else '3 to 24 hours ahead' if h >= 3 else 'under 3 hours ahead' if h > 0 else 'after the start'
_ORDER29 = ['2 days or more ahead', '1 to 2 days ahead', '3 to 24 hours ahead', 'under 3 hours ahead', 'after the start']
_pt = {}
for r in _PT: _pt.setdefault((r['body'], r['kind']), []).append(float(r['hours_before_the_meeting']))
_pc = {k: [sum(_band29(h) == b for h in v) for b in _ORDER29] for k, v in _pt.items()}
save('posting_times_summary.csv', ['body', 'kind', 'files', *[b.replace(' ', '_') for b in _ORDER29], 'middle_hours_before_the_meeting'],
     [(*k, len(v), *_pc[k], f'{_mid29(v):.1f}') for k, v in sorted(_pt.items())])
_B = 'Board of Commissioners'
check('commissioners agendas posted', _pc[(_B, 'agenda')], [4, 2, 53, 45, 25]); check('commissioners bill lists posted', _pc[(_B, 'bill list')], [0, 1, 62, 52, 8])
check('commissioners ordinances posted', _pc[(_B, 'ordinance')], [0, 0, 127, 113, 44]); check('commissioners resolutions posted', _pc[(_B, 'resolution')], [1, 0, 17, 20, 87])
check('other agendas posted', (_pc[('Zoning Board', 'agenda')], _pc[('Planning Board', 'agenda')], _pc[('School board', 'bill list')]), ([60, 0, 4, 2, 1], [71, 21, 12, 1, 2], [3, 3, 1, 0, 0]))
check('middle hours', [round(_mid29(_pt[k]), 1) for k in ((_B, 'agenda'), (_B, 'bill list'), (_B, 'resolution'), ('Zoning Board', 'agenda'), ('Planning Board', 'agenda'))], [2.7, 3.0, -17.9, 249.5, 55.2])
_nt = {(r['meeting_date'], r['kind']): r['posted_new_york_time'] for r in _PT if r['body'] == _B}
check('key nights', [_nt[k] for k in (('2025-01-07', 'agenda'), ('2025-06-03', 'agenda'), ('2025-12-31', 'agenda'))], ['2025-01-07 15:31', '2025-06-04 15:09', '2025-12-31 11:14'])

# packets of resolutions whose vote tables are blank, and nights with no record of any vote on a resolution
_pk = [f for f in sorted(FILES) if re.match(r'20[12]\d-\d\d-\d\d_resolution_', f) and 'oard_' not in f]
_vf = dict(q("select source_file,count(*) from votes where source_file like '%_resolution_%' group by 1"))
_un = [f for f in _pk if f >= '2020' and not _vf.get(f)]
save('unsigned_packets.csv', ['meeting_date', 'pages', 'source'], [(f[:10], q('select count(*) from pages where source_file=?', f)[0][0], f) for f in _un])
_yr = lambda L: {y: sum(x[:4] == y for x in L) for y in ('2020', '2021', '2022', '2023', '2024', '2025', '2026')}
check('unsigned packets', (len(_un), len([f for f in _pk if f >= '2020']), _yr(_un)), (50, 167, {'2020': 6, '2021': 4, '2022': 7, '2023': 6, '2024': 9, '2025': 13, '2026': 5}))
_on = {}
for d, m in q("select distinct meeting_date,measure_id from agenda_items where measure_id like 'RES %' and meeting_date>='2020' and meeting_date<'2026-12'"): _on.setdefault(d, set()).add(m)
_mi = {f[:10] for f in FILES if f[10:19] == '_minutes_'}
_sg = {f[:10] for f in _pk if _vf.get(f)}
_no = [d for d in sorted(_on) if d not in _mi and d not in _sg]
_RV = {'2024-04-16': 'Township audio, transcribed: everything passed', '2024-08-20': 'Township audio, transcribed: everything passed', '2024-09-03': 'Township audio, transcribed: seven passed, the garbage contract was tabled', '2026-08-04': 'Newsletter: every vote reported 5-0, with a recording', '2026-09-01': 'Newsletter: every vote reported 5-0, with a recording', '2026-11-05': 'Newsletter: "All passed unanimously unless noted", with a recording'}
_WH = {'2024-04-16': 'An acting finance chief; the affordable housing agreement and spending plan', '2024-08-20': 'Dental insurance, $375,000; the redevelopment finance adviser, $35,000 plus $4,100', '2024-09-03': 'The garbage contract was listed, then voted two weeks later',
       '2024-11-07': 'Boiler contract, $831,110; Dassa-Haines hired as architect', '2025-03-18': 'Paving, $465,184.16; a $28.29 million temporary budget', '2025-08-19': 'A change to the Franklin Avenue redevelopment agreement', '2025-09-02': "O'Toole Scrivo, $35,000 more",
       '2026-03-03': 'The roof declared an emergency, $395,000; a firefighters\' contract; an $8.34 million temporary budget', '2026-08-04': 'A redeveloper named for 507 Franklin Avenue', '2026-09-01': 'Fourteen items', '2026-11-05': 'Fifty items, including the 2027 law and audit contracts and the $82,746.61 builder\'s refund'}
save('nights_without_vote_record.csv', ['meeting_date', 'resolutions_on_the_agenda', 'posted_resolutions', 'minutes', 'what_was_on_it', 'other_sources'],
     [(d, len(_on[d]), 'Unsigned draft', 'Not posted', _WH[d], _RV.get(d, 'None found')) for d in _no])
check('nights without a vote record', (len(_no), sum(len(_on[d]) for d in _no), set(_no) == set(_WH), all(any(f.startswith(d) for f in _un) for d in _no)), (11, 212, True, True))
check('meetings compared', (sum(d >= '2024' for d in _on), sum(d < '2024' for d in _on), sum(d < '2024' for d in _no)), (69, 95, 0))
check('no votes on those resolutions anywhere', q("select count(*) from votes where measure_id like 'RES %' and meeting_date in (" + ','.join('?' * len(_no)) + ')', *_no)[0][0], 0)
packet('2024-11-07_agenda', 2, '831,110') if any('831,110' in page(f, 2) for f in FILES if f.startswith('2024-11-07_agenda')) else packet('2024-11-07_resolution', next((p for p in range(1, 28) if '831,110' in page(next(f for f in FILES if f.startswith('2024-11-07_resolution')), p)), 1), '831,110')

# the file posted as the February 4, 2025 resolutions is the signed January 7 packet
_f4, _j7 = '2025-02-04_resolution_BOC_Resolutions_-_2-4-25_aca804.pdf', '2025-01-07_resolution_BOC_Resolutions_-_1-7-25_33e1f6.pdf'
_resno = lambda f: sorted({int(m) for p in range(1, 17) for m in re.findall(r'No\.?\s*0*(\d{1,2})\s?-\s?25\b', page(f, p))})
check('the February 4, 2025 file holds January resolutions', (_resno(_f4), _resno(_j7)), ([1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])); quote(_f4, 1, 'January 7, 2025')
_feb = sorted({int(m[4:6]) for m, in q("select distinct measure_id from agenda_items where meeting_date='2025-02-04' and measure_id like 'RES %-25'")})
check('February 4 agenda numbers', (_feb[0], _feb[-1]), (34, 45)); check('none of them is in the posted file', set(_feb) & set(_resno(_f4)), set())

# votes on resolutions the final agenda never listed, June 2018 on
_AG = {}
for d, m in q("select distinct meeting_date,measure_id from agenda_items where measure_id like 'RES %' and meeting_date>='2018-06-01'"):
    k = re.match(r'RES (\d+)-(\d\d)$', m)
    if k and k[2] == d[2:4]: _AG.setdefault(d, set()).add(int(k[1]))
_VT = {}
for d, m, b, f, p in q("select meeting_date,measure_id,vote_basis,source_file,min(page_number) from votes where measure_id like 'RES %' and meeting_date>='2018-06-01' group by 1,2,3,4"):
    k = re.match(r'RES 0*(\d+)-(\d\d)$', m)
    if k and k[2] == d[2:4]: _VT.setdefault(d, {}).setdefault(int(k[1]), []).append((f, p))
_CL29 = re.compile(r'closed session|executive session|exclu(de|sion)[^.]{0,30}public', re.I)
# six of them were on the agenda after all, under a misread or different number; the rest I read one by one
_ONAG = {'91-19', '95-19', '99-19', '260-21', '253-23', '116-25'}
_WHAT = {'155-20': ('A water bill dispute', ''), '156-20': ('A staff appointment', ''), '35-21': ('A property tax exemption', ''), '36-21': ('A budget transfer after year-end, from water supply to group insurance', '40000.00'),
 '163-21': ('A refund of building permit fees', ''), '167-21': ('Viridian Environmental: change order 4 on the 228 Chestnut Street groundwater job', '3000.00'), '228-21': ("The Board's plan to fix the problems auditors found in 2020", ''),
 '261-21': ('Staff leave', ''), '262-21': ('Staff leave', ''), '263-21': ('Recreation refunds', ''), '264-21': ('A body-camera grant added to the budget', '50667.00'), '265-21': ("Settlement of the Roche homeowners' class action", ''), '266-21': ('A sale of used equipment', ''),
 '252-23': ('The auditor hired for another year, without bidding', '154852.00'), '254-23': ('Two people named to a county grant committee', ''), '255-23': ('Services for the Cambridge Heights association', ''), '256-23': ('A recycling grant application', ''),
 '257-23': ('Seeking bids for Sunset Drive', ''), '258-23': ('Gabriele Roofing renewed for a second year', '80000.00'), '259-23': ('Bruno and Ferraro hired for a lawsuit, without bidding', '15000.00'), '260-23': ('A property tax exemption', ''),
 '157-24': ('A settlement over a car that hit a building', ''), '160-24': ('A property tax exemption', ''), '182-25': ('Liquor licence renewals', ''), '255-26': ('GovPilot (Spatial Data Logic): Township software for a year', '44965.00'), '257-26': ('SkyDart: a drone light show', '2600.00')}
_OF = []
for d in sorted(_AG):
    N = sorted(_AG[d])
    if len(N) < 3: continue
    for n in sorted(set(_VT.get(d, {})) - set(N)):
        if n > N[-1] + 25 or n < N[0] - 25: continue
        f, p = sorted(_VT[d][n], key=lambda x: '_resolution_' not in x[0])[0]
        _OF.append((d, f'{n}-{d[2:4]}', N[-1], 'closed session' if _CL29.search(page(f, p)[:2600]) else '', f, p))
_op = [o for o in _OF if not o[3] and o[1] not in _ONAG]
check('votes on resolutions not on the final agenda', (len(_OF), sum(o[3] == 'closed session' for o in _OF), len(_op), {o[1] for o in _op} == set(_WHAT)), (179, 147, 26, True))
save('votes_not_on_the_agenda.csv', ['meeting_date', 'resolution', 'what_it_was', 'amount', 'last_number_on_the_agenda', 'source', 'page'], [(d, m, *_WHAT[m], n, f, p) for d, m, n, _, f, p in _op])
check('October 5, 2021 and October 17, 2023', ([o[1] for o in _op if o[0] == '2021-10-05'], [o[1] for o in _op if o[0] == '2023-10-17']), ([f'{n}-21' for n in range(261, 267)], ['252-23'] + [f'{n}-23' for n in range(254, 261)]))
for d, m, n, _, f, p in _op:
    if _WHAT[m][1] and not any(f'{float(_WHAT[m][1]):,.0f}' in page(f, x) for x in (p, p + 1)): bad.append(f'{m}: {_WHAT[m][1]} is not on {f} p.{p}')
quote('2023-10-17_agenda_BOC_Agenda_-_10-17-23_4adecc.pdf', 2, 'RESOLUTIONS: (18)'); check('agenda omits both ordinances', any(x in page('2023-10-17_agenda_BOC_Agenda_-_10-17-23_4adecc.pdf', p) for x in ('3532', '3533') for p in (1, 2, 3, 4)), False)
packet('2023-10-17_ordinance_BOC_Ord_3532', 1, 'INTRODUCED ON: OCTOBER 17, 2023'); packet('2023-10-17_ordinance_BOC_Ord_3533', 1, 'RENT CONTROL'); packet('2023-10-17_resolution', 22, 'Gabriele Roofing'); packet('2023-10-17_resolution', 28, '15,000')
packet('2023-10-17_minutes', 38, '154,852') if '154,852' in page('2023-10-17_minutes_BOC_Minutes_-_10-17-23_deef14.pdf', 38) else quote('2023-10-17_minutes_BOC_Minutes_-_10-17-23_deef14.pdf', 39, '154,852')
_a26 = next(f for f in FILES if f.startswith('2026-11-05_agenda')); check('salary ordinance 3629 not on the November 5 agenda', any('3629' in page(_a26, p) for p in range(1, 12)), False); quote(_a26, 2, 'ORDINANCE INTRODUCTION(S): (2)')
packet('2026-11-05_ordinance_BOC_Ord_3629', 1, 'INTRODUCED ON: NOVEMBER 5, 2026')
_dr = q("select count(distinct source_file) from pages where source_file glob '20[12][0-9]-*_agenda_*' and source_file not like '%oard_%' and text like '%The agenda and resolutions are tentative%'")[0][0]; check('agendas that say they are tentative', _dr, 240)
check('law on file: 48 hours', 'at least 48 hours' in flat(law('N.J.S.A. 10:4-8')), True)

check('agendas loaded on the day', [sum((r['posted_new_york_time'][:10] > r['meeting_date']) - (r['posted_new_york_time'][:10] < r['meeting_date']) == k for r in _PT if (r['body'], r['kind']) == ('Board of Commissioners', 'agenda')) for k in (-1, 0, 1)], [6, 101, 22])
check('vote of each member', 'the vote of each member' in flat(law('N.J.S.A. 10:4-14')), True)
_f25 = '2025-02-04_minutes'; packet(_f25, 23, "for the remainder of '24"); packet(_f25, 25, '$53,000'); packet(_f25, 34, 'for the remainder of 2024'); packet(_f25, 26, '119,161.97')

# contracts voted on after the date they started. Only hired firms: no grants, labor contracts, licences, shared services or corrections
_MO = {m: i + 1 for i, m in enumerate('january february march april may june july august september october november december'.split())}
_mp = '|'.join(_MO)
_TERM = re.compile(rf"({_mp})\s*(\d{{1,2}})(?:st|nd|rd|th)?\s*,?\s*(20\d\d)?\s*(?:through|thru|to|until|-|–|and ending|and expiring)\s*(?:and including\s*)?({_mp})\s*(\d{{1,2}})(?:st|nd|rd|th)?\s*,?\s*(20\d\d)", re.I)
_HIRE = re.compile(r'contract|award|agreement|counsel|extension|renew', re.I)
_NOT = re.compile(r"grant|sub-?award|\bPBA\b|FMBA|policemen|firefighters|licen[sc]e|shared service|board of education|membership|\bfund\b|amend|correct|settlement|cooperative|appoint|submi|pistol|health officer|retarded|\bARC\b|lease|borough of|county of|township of (?!nutley)|change order|reject|advertis|rescind|five-year contract encompassing", re.I)
_TYPO = {'RES 305-21', 'RES 358-25', 'RES 386-26'}   # printed dates that look like typing errors, or a second contract on the same line
_LT = {}
for d, m, s, t in q("select distinct meeting_date,measure_id,sponsor,description from agenda_items where measure_id like 'RES %' and meeting_date>='2016' and meeting_date<'2026-12-16' order by meeting_date,description"):
    t = flat(t); x = _TERM.search(t)
    if (d, m) in _LT or not x or not _HIRE.search(t) or _NOT.search(t) or m in _TYPO: continue
    try:
        b = dt.date(int(x[6]), _MO[x[4].lower()], int(x[5])); a = dt.date(int(x[3]) if x[3] else int(x[6]), _MO[x[1].lower()], int(x[2]))
        if a > b: a = a.replace(year=a.year - 1)
    except ValueError: continue
    _LT[(d, m)] = ((dt.date.fromisoformat(d) - a).days, a, b, s or '', t)
# keep a late start only if the signed resolution or the minutes repeat the start date; agendas sometimes print the wrong one
_MN = 'January February March April May June July August September October November December'.split()
_WHO29 = re.compile(r"GTBM|Mott|Gaccione|NW Fin|Banker|Dassa|DMR|Ricci|Pennoni|Hawkins|Motorola|Nicolette|Twin|[Il]nglesino|Scarinci|Advanced Mech|Piro|Viridian|Linson|Genova|Princeton|Gabriele|Extra Duty|Delta Dental|All Clear|Integrity|Hendricks|Topology|Preferred|Martino|Antonelli|Bruno")
def _confirmed29(d, m, a, t):
    if m == 'RES 131-26': return 'for a period of one year' in found_text('2026-05-19_resolution', 14)   # began November 7, 2024, ran a year, extended six months after it ended
    f = _WHO29.search(t); n0 = re.compile(r'(?<!\d)0*' + re.escape(m[4:].lstrip('0')) + r'(?!\d)')
    P = {(s, p): flat(x) for s, p, x in q("select source_file,page_number,text from pages where source_file like ? and source_file not like '%agenda%' and source_file not like '%bill%'", d + '%')}
    T = ' '.join(P[k] + ' ' + P.get((k[0], k[1] + 1), '') for k in P if (f and f[0].lower() in P[k].lower()) or n0.search(P[k]))
    return bool(re.search(rf"{_MN[a.month - 1]}\s*{a.day}\s*(?:st|nd|rd|th)?\s*,?\s*(?:{a.year}|through|thru|to|until|-)", T, re.I))
found_text = lambda pre, p: ' '.join(flat(t) for t, in q('select text from pages where source_file like ? and page_number=?', pre + '%', p))
_AGONLY = {k for k, v in _LT.items() if v[0] > 0 and not _confirmed29(*k, v[1], v[4])}
_LATE = {k: v for k, v in _LT.items() if v[0] > 0 and k not in _AGONLY}
_l30 = {k: v for k, v in _LATE.items() if v[0] > 30}
_FM = [(r'GTBM', 'GTBM (e-tickets)'), (r'Mott MacDonald', 'Mott MacDonald (engineering)'), (r'Gaccione', 'Gaccione Pomaco (law)'), (r'NW Financial', 'NW Financial Group (finance)'), (r'Banker Group', 'The Banker Group (finance)'), (r'Dassa', 'Dassa-Haines (architect)'),
 (r'DMR Arch', 'DMR Architects (planning)'), (r'Ricci', 'Ricci Planning (planning)'), (r'Pennoni', 'Pennoni (engineering)'), (r'Hawkins', 'Hawkins Delafield & Wood (bond law)'), (r'Motorola', 'Motorola (police video)'), (r'[Il]nglesino', 'Inglesino firm (law)'),
 (r'Nicolette Auto Body Works 177', 'Nicolette and Twin Towing (towing)'), (r'Nicolette', 'Nicolette (towing)'), (r'Twin', 'Twin Towing (towing)'), (r'Scarinci', 'Scarinci Hollenbeck (labor law)'), (r'Advanced Mechanical', 'Advanced Mechanical (heating and plumbing)'), (r'Piro', "Township Attorney's firm (law)"),
 (r'Viridian', 'Viridian (environmental)'), (r'Linson', 'John Linson (forester)'), (r'Genova', 'Genova Burns (law)'), (r'Princeton', 'Princeton Hosted Solutions (phones)'), (r'Gabriele', 'Gabriele Roofing (roofing)'), (r'Extra Duty', 'Extra Duty Solutions (police details)'),
 (r'Delta Dental', 'Delta Dental (insurance)'), (r'All Clear', 'Essex County All Clear (plumbing)'), (r'Integrity Rec', 'Integrity Recycling (leaves and brush)'), (r'Hendricks', 'Hendricks Appraisal (appraisals)'), (r'Topology', 'Topology (planning)'), (r'Preferred Outdoor', 'Geese Chasers (geese)'), (r'Martino', 'Iacullo Martino (law)')]
_firm29 = lambda t: next((n for r, n in _FM if re.search(r, t)), '?')
_cap29 = lambda t: max([float(z.replace(',', '')) for z in re.findall(r'\$\s?(\d[\d,]*(?:\.\d\d)?)', t)] or [0])
_rows = sorted(((m, d, v[1], v[2], v[0], _firm29(v[4]), f'{_cap29(v[4]):.2f}' if _cap29(v[4]) > 500 else '', v[3].title()) for (d, m), v in _l30.items()), key=lambda r: (-r[4], r[0]))
save('late_start_contracts.csv', ['resolution', 'voted', 'contract_began', 'contract_ends', 'days_late', 'firm', 'largest_amount_on_the_agenda_line', 'introduced_by'], _rows)
check('late contracts', (len(_LT), len(_LATE), len(_l30), sum(r[5] == '?' for r in _rows)), (360, 96, 53, 0))
check('late only on the agenda', sorted(k[1] for k in _AGONLY), ['RES 11-26', 'RES 123-19', 'RES 14-23', 'RES 141-19', 'RES 19-22', 'RES 351-26', 'RES 5-21', 'RES 55-25', 'RES 56-25', 'RES 57-25', 'RES 58-23', 'RES 80-17'])
packet('2017-04-04_minutes', 46, '12 months from the date of contract award'); packet('2021-11-30_resolution', 4, 'one calendar year beginning January 1, 2022')
_sp = {}
for k, v in _LT.items(): r = _sp.setdefault(v[3], [0, 0]); r[0] += 1; r[1] += k in _l30
check('late contracts by commissioner', _sp, {'EVANS': [102, 10], 'TUCCI': [99, 16], 'SCARPELLI': [63, 13], 'PETRACCO': [55, 12], 'ROGERS': [4, 0], 'KELLY': [37, 2]})
_lf = {}
for r in _rows: _lf[r[5]] = _lf.get(r[5], 0) + 1
check('late by firm', [n for _, n in sorted(_lf.items(), key=lambda x: -x[1])[:8]], [7, 6, 3, 3, 3, 3, 3, 2])
check('Hawkins paid the night it was hired', paid("meeting_date='2026-05-05' and upper(vendor) like 'HAWKINS%'"), 15969.08)
check('Dassa-Haines paid before the extension', q("select meeting_date,round(sum(amount),2) from payments where po_number='24-04314' and meeting_date between '2025-11-08' and '2026-05-18' group by 1"), [('2025-12-02', 14600.0), ('2025-12-16', 6260.0)])

# where on the night's list each kind of resolution falls, by number. 0.5 is the middle; numbers show the order items came in
_PO = []
for d, m, t in q("select meeting_date,measure_id,max(description) from agenda_items where measure_id like 'RES %' and meeting_date>='2018-06-01' and meeting_date<'2026-12-16' group by 1,2"):
    k = re.match(r'RES (\d+)-(\d\d)$', m)
    if k and k[2] == d[2:4]: _PO.append((d, int(k[1]), flat(t)))
_by = {}
for d, n, t in _PO: _by.setdefault(d, []).append((n, t))
_ps = []
for d, v in _by.items():
    if len(v) >= 6: _ps += [((i + .5) / len(v), t) for i, (n, t) in enumerate(sorted(v))]
_TP = [('Settlements', r'settle|stipulat'), ('Redevelopment', r'redevelop'), ('Emergencies', r'emergen'), ('Budget transfers', r'transfer'), ('Professional services', r'professional service'),
       ('Change orders', r'chang(e|er) order'), ('Contracts by bid', r'(?<!non-)(?<!non )fair and open|sealed bid|lowest'), ('Contracts without bids', r'non-?\s?fair'), ('Grants', r'\bgrant\b'), ('Raffles', r'raffle'), ('Tax refunds', r'refund')]
_ar = []
for n, r in _TP:
    X = [p for p, t in _ps if re.search(r, t, re.I)]; mu = sum(X) / len(X); _ar.append((n, len(X), f'{mu:.2f}', f'{(mu - .5) * (12 * len(X)) ** .5:.1f}'))
save('resolution_number_order.csv', ['kind_of_item', 'items', 'average_place_on_the_list', 'how_far_from_chance'], sorted(_ar, key=lambda r: -float(r[2])))
check('items placed on their lists', (len(_ps), sum(len(v) >= 6 for v in _by.values())), (2862, 191))
check('order by kind', {n: a for n, _, a, _ in _ar}, {'Settlements': '0.65', 'Emergencies': '0.63', 'Redevelopment': '0.62', 'Budget transfers': '0.59', 'Professional services': '0.56', 'Change orders': '0.52', 'Contracts by bid': '0.49', 'Contracts without bids': '0.49', 'Grants': '0.44', 'Raffles': '0.42', 'Tax refunds': '0.38'})

# ---------- twenty-ninth review: TAXES_AND_VALUES_COMPARED.md ----------
# essex_tax_comparison.csv is copied from the State's Abstract of Ratables; assessment_evenness.csv and property_values_vs_sales.csv from the State's sale files and parcel list
_ES = {r['town']: {k: float(v) for k, v in r.items() if k != 'town'} for r in csv.DictReader(open(os.path.join(HERE, 'data', 'essex_tax_comparison.csv')))}
_gr = lambda k: {t: 100 * (r[k + '_2025'] / r[k + '_2018'] - 1) for t, r in _ES.items()}
_pl = lambda d: 1 + sum(v > d['Nutley'] for v in d.values())
_mu, _sc29, _to = _gr('municipal_levy'), _gr('school_levy'), _gr('total_levy'); _sh = {t: 100 * r['municipal_levy_2025'] / r['total_levy_2025'] for t, r in _ES.items()}
_up = lambda v: sorted(v)[len(v) // 2]   # with 22 towns this is the 12th lowest
check('Essex growth', [(round(d['Nutley'], 1), _pl(d), round(_up(d.values()), 1)) for d in (_mu, _sc29, _to)], [(10.2, 20, 23.0), (24.0, 4, 19.5), (17.0, 11, 17.0)])
check('Essex rate and share', (len(_ES), _pl({t: r['effective_rate_2025'] for t, r in _ES.items()}), round(_sh['Nutley'], 1), _pl(_sh)), (22, 9, 32.7, 7))
check('two towns with slower municipal growth', sorted(t for t in _mu if _mu[t] < _mu['Nutley']), ['East Orange', 'Roseland'])
in_audit(2025, 'Local School District Taxes', 68754968.0)
_EV = list(csv.DictReader(open(os.path.join(HERE, 'data', 'assessment_evenness.csv'))))
check('assessment tests', (sum(int(r['home_sales_used']) for r in _EV), all(5 <= float(r['average_error_percent']) <= 15 and .98 <= float(r['price_related_differential']) <= 1.03 for r in _EV)), (1771, True))
_PV29 = {(r['property'].split(',')[0], r['sale_date']): (float(r['sale_price']), float(r['value_the_Township_used'])) for r in csv.DictReader(open(os.path.join(HERE, 'data', 'property_values_vs_sales.csv')))}
_ufb = 'undated_financial_2026_Adopted_User_Friendly_Budget_263841.pdf'
for w in ('$66,953,600.00', '$1,807,077.66', '$1,277,414.28', '$56,476,400.00', '$1,524,298.04', '$27,127,800.00', '12/4/2018', '12/4/2053'): quote(_ufb, 7, w)
packet('undated_financial_2024_Adopted_User_Friendly_Budget', 7, '$1,724,724.74')
packet('undated_financial_2025_Audit', 84, '1,351,252.85')
for w in ('1,776,848.86', '20% of the amount of taxes otherwise due', '80% of the amount of taxes otherwise due', 'For years sixteen through twenty-one'): packet('undated_financial_2025_Audit', 84, w)
check('yearly cost by the audit figure', round(1776848.86 - 1351252.85, 2), 425596.01)
_rt = 1807077.66 / 66953600
_p2, _v2 = _PV29[('200 Metro Boulevard', '2022-04-15')]; _p1, _v1 = _PV29[('100 Metro Boulevard', '2020-02-05')]
check('Metro towers', (round(100 * _rt, 3), round(100 * _v2 / _p2), round(100 * _v1 / _p1), round(_p2 * _rt, -4), round(_p1 * _rt, -4), round(_p2 * _rt - 1351252.85, -5), round(1807077.66 - 1351252.85), round(.84 * _p2 * _rt, -4)), (2.699, 51, 64, 3550000.0, 2390000.0, 2200000.0, 455825, 2990000.0))
_a7, _b7 = _PV29[('777 Bloomfield Avenue', '2023-12-18')]; _c7 = _PV29[('413 Kingsland Street', '2023-12-18')]; _d7 = _PV29[('777 Bloomfield Avenue', '2025-12-01')]
check('777 values', (round(100 * _a7 / _b7), _a7 + _c7[0], _b7 + _c7[1], round(100 * (_a7 + _c7[0]) / (_b7 + _c7[1])), 325100 + 325100 + 315200 + 593600, round(100 * (1 - _d7[1] / _b7)), round(50987.11 + 12273.02, 2)), (55, 1800000.0, 3538600.0, 51, 1559000, 49, 63260.13))
# the State's parcel list holds the 2025 tax list and the 2024 tax bills: at 2024's rate, 2.632, the bills give back round values
check('777 by year', (round(50987.11 / .02632, -2), 742000 + 406400 + 406400 + 382400, round(12273.02 / .02632, -2), round(100 * (1 - 1937200 / _b7)), round((1559000 + 466300) * .02699, 2)), (1937200.0, 1937200, 466300.0, 37, 54662.85))
for f, p, w in ((_ufb, 6, '15 $117,212,200.00'), (_ufb, 6, '454 $532,049,100.00')): quote(f, p, w)
packet('undated_financial_2025_Adopted_User_Friendly_Budget', 6, '13 $110,235,600.00'); packet('undated_financial_2025_Adopted_User_Friendly_Budget', 6, '458 $535,361,100.00')
check('new school parcels', (117212200 - 110235600, 15 - 13, 458 - 454), (6976600, 2, 4))
packet('undated_financial_2026_Adopted_Municipal_Budget_7efcce', 8, '47,024,396.68'); check('2026 levy', (round(100 * (47024396.68 / 43876408.12 - 1), 1), round(100 * (47024396.68 / _ES['Nutley']['municipal_levy_2018'] - 1), 1)), (7.2, 18.1))

# ---------- twenty-ninth review: NEWS_AND_BUSINESS_STATEMENTS.md ----------
# garbage: the hauler and the county dump, by the year paid
_k29 = [(re.sub('[^A-Z]', '', (v or '').upper()), d or '', a or 0) for v, d, a in q('select vendor,meeting_date,amount from payments')]
_dump = [(d, a) for v, d, a in _k29 if re.match(r'ESSEX(CTY|CNTY|COUNTY)?UTIL', v)]; _haul = [(d, a) for v, d, a in _k29 if 'BASSO' in v]
_y29 = lambda L, y: (round(sum(a for d, a in L if d[:4] == y), 2), sum(d[:4] == y for d, a in L))
rows = [(y, f'{_y29(_dump, y)[0]:.2f}', _y29(_dump, y)[1], f'{_y29(_haul, y)[0]:.2f}') for y in map(str, range(2016, 2027))]
save('garbage_and_dump_by_year.csv', ['year_paid', 'paid_to_the_county_dump', 'dump_bills_on_file', 'paid_to_F_Basso_Jr_all_work'], rows)
check('dump payments', [r[1] for r in rows[5:10]], ['1124090.64', '996325.48', '840867.79', '907149.11', '775274.32'])
_s24 = round(sum(a for d, a in _dump if '2024-02' <= d <= '2025-01-31'), 2); _s25 = round(sum(a for d, a in _dump if '2025-02' <= d <= '2026-01-31'), 2); _dec = [a for d, a in _dump if d == '2026-03-03']
check('dump by month of service', (_s24, _s25, sorted(_dec), round(_s24 - _s25 - min(_dec), 2)), (916624.68, 690450.34, [66827.92, 81379.28], 159346.42))
_apr = _s25 / 11; check('dump saving with an average April bill', (round(_s24 - _s25 - max(_dec) - _apr), round(_s24 - _s25 - min(_dec) - _apr)), (82027, 96578))
check('collection price a month', [sum(a == p for d, a in q('select meeting_date,amount from payments where upper(vendor) like \'%BASSO%\' and meeting_date>=\'2024-07\'')) > 2 for p in (81000.0, 114500.66, 28750.0)], [True, True, True])
check('more a year since the new contract', (round(12 * (114500.66 - 81000), 2), round(12 * (114500.66 - 81000) + 269892, 2), paid("po_number='25-00901'")), (402007.92, 671899.92, 269892.0))
_TW = list(csv.DictReader(open(os.path.join(HERE, 'data', 'garbage_price_by_town.csv'))))
for r in _TW:
    if abs(float(r['yearly_price']) / float(r['homes']) - float(r['price_per_home'])) > .006: bad.append(f"garbage price per home: {r['town']} {r['what_is_included']}")

# the Roche homeowners' lawsuit, step by step
RL = [
 ('2013-08-20', 'Roche presents its cleanup to the Board. The soil is "relatively complete"; the groundwater work is "not as far along"', '', '2013-08-20_agenda', 7, "we're not as far along"),
 ('2014-06-10', 'Residents ask about contamination near their homes. Tucci says Roche\'s mailings blamed "the Clifton sewer line and the Nutley sewer line"', '', '2014-06-10_minutes', 41, 'the Nutley sewer line'),
 ('2014-08-05', 'The Board hires engineers, up to $50,000, to defend a claim Roche made against the Township (RES 178-14)', 'Introduced by Scarpelli; Evans abstains "with a potential conflict"; the other four vote yes', '2014-08-05_minutes', 110, 'I abstain with a potential conflict'),
 ('2014-12', 'Homeowners sue Roche. Roche brings the Township, Clifton and Deluxe Corporation into the case (ESX-L-8724-14)', '', 'https://davisenvironmentallaw.com/news/17-5-million-class-action-settlement/', '', ''),
 ('2015-04-23', "Roche sues over the Board's vote declaring its land an area it could condemn (ESX-L-2771-15)", '', '2016-08-16_resolution', 12, 'ESX-L-2771-15'),
 ('2016-08-16', "The Board settles that suit by promising never to condemn Roche's environmental rights in the land (RES 207-16)", 'Rogers, Evans and Scarpelli vote yes', '2016-08-16_resolution', 12, 'NON-CONDEMNATION AGREEMENT'),
 ('2018-09-18', "The Board hires an appraiser for the homeowners' case, up to $5,000 (RES 204-18)", 'Introduced by Evans', '2018-09-18_agenda', 0, 'litigation support'),
 ('2019-04-12', 'The court lets the homeowners sue as a class', '', 'https://davisenvironmentallaw.com/news/17-5-million-class-action-settlement/', '', ''),
 ('2020-12-23', 'Lawyers for Roche and the homeowners agree on first settlement terms', '', '2021-10-05_resolution', 10, 'December 23, 2020'),
 ('2021-10-05', "The Board approves the Township's settlement: it pays nothing and drops its own claims against Roche (RES 265-21). The item isn't on the agenda", 'Introduced by Evans; four vote yes, Tucci abstains', '2021-10-05_resolution', 11, 'in a form and content acceptable to counsel for the Township'),
 ('2021-11-04', 'Four weeks later the Board votes to prepare to condemn the former Roche campus, now owned by Prism (RES 299-21)', 'Introduced by Tucci, 5-0', '2021-11-04_minutes', 45, 'piecemeal development'),
 ('2022-06-20', 'The court gives final approval: $17.5 million for 427 homes in Nutley and Clifton', '', 'https://davisenvironmentallaw.com/news/final-approval-of-17-5-million-class-action-settlement/', '', '')]
rows = []
for d, what, votes, src, p, words in RL:
    if src.startswith('http'): rows.append((d, what, votes, src, '')); continue
    if not p:
        f = sorted(x for x in FILES if x.startswith(src))[0]; p = next((i for i in range(1, 30) if words.lower() in page(f, i).lower()), 1)
    rows.append((d, what, votes, found(src, p, words), p))
save('roche_lawsuit_timeline.csv', ['date', 'what_happened', 'votes', 'source', 'page'], rows)
_rv = lambda d, m: {c: v for c, v in q('select commissioner,max(vote) from votes where meeting_date=? and measure_id=? group by 1', d, m)}
check('Roche settlement votes', _rv('2021-10-05', 'RES 265-21'), {'KELLY': 'AYE', 'EVANS': 'AYE', 'PETRACCO': 'AYE', 'SCARPELLI': 'AYE', 'TUCCI': 'ABSTAIN'})
packet('2021-10-05_resolution', 10, 'ESX-L-8724-14'); packet('2021-10-05_resolution', 10, 'contribute'); packet('2014-08-05_minutes', 205, 'Commissioner Joseph P. Scarpelli'); packet('2014-08-05_minutes', 205, '$50,000.00')
check('no Roche item on the October 5, 2021 agenda', any('roche' in page(f, p).lower() for f in FILES if f.startswith('2021-10-05_agenda') for p in range(1, 9)), False)
check('paid to Mott MacDonald since 2016', paid("upper(vendor) like '%MOTT%MACDONALD%'"), 3005.25); check('appraiser for the case', paid("po_number='18-03362'"), 5375.0)
for y in (2018, 2020, 2021): check(f'{y} audit names the case', 'roche' in re.sub(r'\s+', ' ', APDF.get(y) or '').lower() and 'class action' in (APDF.get(y) or '').lower(), False) if APDF.get(y) else SKIPPED.__setitem__(0, SKIPPED[0] + 1)

# the vehicles bought as a storm emergency: which money was there, and which was used
VM = [
 ('2021-11-30', "The storm borrowing (ORD 3483) sets this aside for new vehicles", 910000.00, '2021-11-30_ordinance_BOC_Ord_3483', 2, '910,000'),
 ('2023-12-19', 'Police salaries moved to police expenses (RES 333-23)', 80000.00, '2023-12-19_resolution', 22, '80,000'),
 ('2023-12-19', 'Fire salaries moved to fire expenses (RES 328-23)', 200000.00, '2023-12-19_resolution', 16, '200,000'),
 ('2023-12-19', 'The emergency purchase (RES 346-23)', 156579.00, '2023-12-19_resolution', 36, '156,579'),
 ('2023-12-19', "  of it, charged to the yearly budget's police car line", 105000.00, '2023-12-19_resolution', 37, '105,000'),
 ('2023-12-31', 'Still unspent in the storm borrowing', 641848.20, 'audit', 112, 2023),
 ('2025-12-31', 'Still unspent two years later', 641164.20, 'audit', 112, 2025)]
rows = []
for d, what, a, src, p, words in VM:
    if src == 'audit': in_audit(words, 'Due to Tropical Storm Ida', a); rows.append((d, what, f'{a:.2f}', AUD[words], p)); continue
    rows.append((d, what, f'{a:.2f}', found(src, p, words), p))
_kk = q("select po_number,round(sum(amount),2),min(meeting_date) from payments where upper(vendor) like 'KOCH%' group by 1 order by 1")
_k4 = [r for r in _kk if r[0].startswith('22-')]
check('Koch orders before the emergency', (round(sum(r[1] for r in _k4), 2), len(_k4), paid("upper(vendor) like 'KOCH%' and meeting_date='2023-06-08'")), (188718.00, 4, 114690.0))
rows.append(('2022 to 2024', 'Four earlier orders from the same dealer, none named in a vote', '188718.00', 'payments: ' + ', '.join(r[0] for r in _k4), ''))
save('vehicle_money_trail.csv', ['date', 'what', 'amount', 'source', 'page'], sorted(rows, key=lambda r: r[0]))
packet('2023-12-19_minutes', 44, 'still part of the state bid'); packet('2023-12-19_minutes', 45, "they'll be gone")

# the lumber yard, the brook and the flood study
LY = [
 ('2021-09-15', "After Storm Ida, the lumber yard's owner and residents of Elm Place and Hillside Avenue tell the Planning Board about water damage. They are told a study of the drainage system is under way", '2021-09-15_planning_board', 3, 'A hydraulic study of the Town'),
 ('2021-11-30', "Scarpelli tells a flooded resident: \"We've commissioned our engineers to do a study\" of the pipes and the rivers. The Board votes on it seven weeks later", '2021-11-30_minutes', 114, 'commissioned our engineers to do a study'),
 ('2022-01-18', 'The Board hires Pennoni, up to $85,000, to study flooding across the Township (RES 28-22)', '2022-01-18_resolution', 25, 'hydraulic and hydrologic study'),
 ('2022-02-16', 'At a Planning Board hearing on Prism\'s campus, the lumber yard says flooding has been worse since the work there began. Prism\'s lawyer says drainage was already reviewed', '2022-02-16_planning_board', 3, 'more significant since the work'),
 ('2022-09-20', 'Scarpelli, by then Mayor, says a first draft of the study is due "within the next week or so" and a final report "hopefully" within a month', '2022-09-20_minutes', 18, "we'll have the final report"),
 ('2022-12-19', 'The lumber yard pays $690 for six records requests to be scanned', '2023-01-17_resolution', 12, '503-22 through 508-22'),
 ('2025-01-22', "The Planning Board receives a subpoena in the lumber yard's lawsuit against the State's environmental agency and others", '2025-01-22_planning_board', 1, 'letter and subpoena'),
 ('2025-05-02', "A judge dismisses the part of the suit against the State, Prism's lawyer later says. The State had argued the discharges are allowed", '2025-07-01_minutes', 67, 'May 2, 2025'),
 ('2025-07-01', "The lumber yard's lawyers ask the Board not to weaken flood rules for the Prism site. One says of Pennoni's study: \"I don't know what they came to.\" No official who answers mentions a result", '2025-07-01_minutes', 90, 'you had hired Pennoni'),
 ('2025-07-01', 'The Board adopts both Prism plans, 5-0', '2025-07-01_minutes', 105, 'measured step taken by the board'),
 ('2025-09-03', "The Planning Board won't take the lumber yard's 128-page engineering report as an exhibit because it came in that evening; the chair says it will be added to the record", '2025-09-03_planning_board', 4, '128-page report'),
 ('2026-03-18', "The Planning Board notes a letter dated February 3, 2026 denying insurance coverage for the lumber yard's litigation", '2026-03-18_planning_board', 1, 'Nutley Lumber Company litigation'),
 ('2026-06-03', "The Planning Board's lawyer reports a second suit, over the Innovation Center approval. A lawyer from O'Toole Scrivo is also defending the approval", '2026-06-03_planning_board', 3, 'complaint in lieu of prerogative writs'),
 ('2026-05-20', "The Planning Board hears that Township staff are trying to put together a study of drainage at single-family homes. The minutes don't mention the one already paid for", '2026-05-20_planning_board', 2, 'trying to put a study together'),
 ('2026-10-21', "Pennoni talks to the Planning Board about stormwater rules for smaller projects. The minutes don't mention the study's findings", '2026-10-21_planning_board', 2, 'verbal presentation regarding stormwater')]
rows = [(d, what, found(src, p, w), p) for d, what, src, p, w in LY]
save('lumber_yard_timeline.csv', ['date', 'what_happened', 'source', 'page'], rows)
_fs = q("select meeting_date,amount from payments where po_number='22-00266' order by 1")
check('flood study', (len(_fs), round(sum(a for _, a in _fs), 2), _fs[0][0], _fs[-1][0]), (11, 85000.0, '2022-09-06', '2025-07-15'))
check('flood study paid by date', tuple(round(sum(a for d, a in _fs if d <= x), 2) for x in ('2022-09-20', '2022-12-20', '2024-09-03')), (5185.0, 34000.0, 84085.0))
packet('2022-09-20_minutes', 18, 'first draft of within the next week or so'); packet('2021-11-30_minutes', 114, 'not only all the collection system, but the rivers')
_pl = q("select source_file,page_number,text from pages where source_file like '2025-07-01_attachment_%Redevelopment_Plan%'")
check('the two approved plans and the flood study', (len({f for f, _, _ in _pl}), sum(bool(re.search(r'pennoni|hydrolog|hydraulic|third river|flood study', flat(t), re.I)) for _, _, t in _pl), sum('Flood Hazard' in flat(t) for _, _, t in _pl)), (2, 0, 2))
packet('2022-01-18_resolution', 25, '$85,000.00'); packet('2025-07-01_minutes', 66, 'ESX-L006952-24'); packet('2025-07-01_minutes', 72, '89 million gallons of water fall from the sky')
_after = [(f, p) for f, p, t in q("select source_file,page_number,text from pages where source_file>='2022-09-07' and source_file<'2027' and source_file not like '%bill%' and source_file not like '%ordinance%' and lower(text) like '%pennoni%' and (lower(text) like '%hydrologic%' or lower(text) like '%flood study%' or lower(text) like '%flooding%')")]
check('pages naming Pennoni and flooding after the study was first paid', [(f[:10], p) for f, p in _after], [('2025-07-01', 90), ('2026-10-21', 2)])

# what officials, companies and reporters said, against the record
PR, JD, JB, SU = 'https://prismpartners.net/news/press-release/', 'https://jerseydigs.com/', 'https://jerseybee.org/', 'https://suedatacenters.org/data-centers/prism-on3-nutley-data-center-nj'
P1 = PR + 'prism-capital-partners-secures-three-key-redevelopment-plan-approvals-for-on3-solidifying-campus-live-work-play-future/'
P3 = PR + 'prisms-on3-from-vision-to-reality-10-years-of-progress-at-new-jerseys-largest-mixed-use-redevelopment/'
P4 = PR + 'prism-capital-partners-announces-sale-of-flagship-office-tower-in-nutley-n-j/'
SR = [  # date, who, kind, quote, what the record shows, result, source, page
 ('2014-06-10', 'Commissioner Tucci', 'Township', 'It came from the Clifton sewer line and the Nutley sewer line', "Tucci was repeating Roche's mailings. Roche later brought both towns into the homeowners' lawsuit", 'Fits', '2014-06-10_minutes', 41),
 ('2022-07-11', 'Prism', 'Company', '$131.7 million transaction', 'The State sale file prints $131,667,000. The Township then valued the tower at $66,953,600', 'Fits, but the value on the books is half', P4, ''),
 ('2022-09-20', 'Mayor Scarpelli', 'Township', "hopefully within the - a month, we'll have the final report", 'No flood study is posted. The Township was still paying for it in July 2025, $85,000 in all', "Doesn't fit what's posted", '2022-09-20_minutes', 18),
 ('2023-12-19', 'Commissioner Petracco', 'Township', "If you wait 'til tomorrow, they'll be gone", 'The same dealer had been paid $114,690 six months earlier, and $641,848.20 of storm borrowing sat unspent', "Doesn't explain a 27-month-old emergency", '2023-12-19_minutes', 45),
 ('2024-12-02', 'Mayor Kelly', 'Township', 'only brings a 32-percent increase', 'The monthly garbage price rose 41%, from $81,000 to $114,500.66, before $269,892 a year for carts', "Doesn't fit, unless the unchanged recycling price is averaged in", '2024-12-02_news_20393', 1),
 ('2024-12-02', 'Mayor Kelly', 'Township', 'expected to see savings at the dump by up to 20 percent', 'Dump costs fell about 9% to 11% in 2025', 'About half so far', '2024-12-02_news_20393', 1),
 ('2025-01-03', 'Mayor Kelly', 'Township', 'It’s been claimed that we turned down a data center or assisted living facility for that site, but that is simply untrue', 'Six months later the Board approved a plan that allows a data center there', "Can't tell: no withdrawal letter is posted", '2025-01-03_news_20574', 1),
 ('2025-03-06', 'Mayor Kelly', 'Township', 'We are confident of prevailing on appeal', 'The Board settled on June 3, 2025. I found no ruling on the appeal', 'Settled instead', '2025-03-06_news_20893', 1),
 ('2025-03-10', 'Jersey Bee', 'News', 'found that Nutley had arbitrarily declared', "The Township's own post of March 6 says the court overturned its zoning decision", 'Fits', JB + '2025/03/10/nutley-filed-appeal-against-n-j-superior-court-ruling-to-consider-warehouse-development-application/', ''),
 ('2025-05-06', 'Commissioner Evans', 'Township', 'it eliminated the need for an $80 million referendum to renovate the middle school', "The schools' 2023 list covered seven buildings. No posted school document I found prints a cost", "Can't confirm the $80 million, and it isn't the same work", '2025-05-06_minutes', 75),
 ('2025-06-03', "The Board's special counsel", 'Township', 'a new anchor tenant that is a large publicly traded company', 'The company wasn\'t named that night. Reckitt was announced later', 'Fits, but residents weren\'t told who', '2025-06-03_minutes', 11),
 ('2025-07-01', "The lumber yard's lawyer", 'Company', '89 million gallons have been discharged since Prism took ownership', "Prism's lawyer said the State found the discharges allowed and a judge dismissed that part of the suit", 'Disputed', '2025-07-01_minutes', 49),
 ('2025-07-09', 'Prism', 'Company', 'an 11-acre parcel slated for a major data center or other permitted use', 'The plan adopted July 1 allows it. An agreement and a site plan are still needed', 'Partly', P1, ''),
 ('2025-07-28', 'Jersey Digs', 'News', 'will benefit from tax abatement', "The Mayor's June 2026 address says the project brings increased tax revenue and doesn't mention the tax deal", 'Both can be true', JD + 'soho-park-residences-nutley/', ''),
 ('2026-06-11', "The Mayor's address", 'Township', 'The town saved over $250,000 in fees at the dump', 'About 1,019 to 1,216 fewer tons over the 11 months I can compare, worth $75,399 to $89,951. Collection and carts cost $671,899.92 a year more', "Doesn't fit", '2026-06-11_news_22824', 1),
 ('2026-06-11', "The Mayor's address", 'Township', 'no such application has been filed', "A national tracker also listed no site plan as of November 4, 2026. But eight days earlier the Planning Board had talked about the data center's noise and water needs", 'Fits', '2026-06-11_news_22824', 1),
 ('2026-07-07', 'Mayor Kelly', 'Township', 'zoning approved through the settlement agreement', "This matches Prism's words: the use is allowed, the building isn't approved", 'Fits', '2026-07-07_minutes', 54),
 ('2026-09-28', 'Commissioner Evans', 'Township', 'Taking a three-story building down to its shell and rebuilding it', 'State permit data show $1,256,000 of declared work. The public was told about $7 million', "Doesn't fit the permits", '2026-09-28_news_23287', 1),
 ('2026-10-06', 'Commissioner Petracco', 'Township', "data centers wasn't really a hot topic in America", 'Petracco was describing when the settlement was signed. The Zoning Board had asked for a definition in April 2024 and February 2025, and the Mayor had answered a claim about one in January 2025', 'Partly', '2026-10-06_minutes', 67),
 ('2026-10-06', 'Commissioner Scarpelli', 'Township', "I won't answer that because I think that's a legal question", 'A resident had asked if the updated stormwater rules would apply at 275 Kingsland Street, the data center site. The draft exempts applications completed before January 1, 2026; I found no application there', 'Not answered', '2026-10-06_minutes', 13),
 ('2026-10-08', 'Prism', 'Company', "all resolved in Prism’s favor", "One trial ruling went Prism's way. The rest was settled, and the lumber yard's suit over the campus was still open in June 2026", 'Partly', P3, ''),
 ('2026-12-02', 'Commissioner Scarpelli', 'Township', 'might put the settlement agreement in jeopardy', 'Scarpelli asked the Planning Board to wait on defining a data center. The settlement isn\'t posted', "Can't check", '2026-12-02_planning_board', 3)]
rows = []
for d, who, kind, words, rec, res, src, p in SR:
    rows.append((d, who, kind, words, rec, res, src if src.startswith('http') else found(src, p, words), p))
save('statements_vs_records.csv', ['date', 'who', 'kind', 'exact_words', 'what_the_record_shows', 'result', 'source', 'page'], rows)
check('garbage price rise', (round(100 * (114500.66 / 81000 - 1)), round(100 * ((114500.66 + 28750) / (81000 + 28750) - 1)), round(100 * ((12 * 114500.66 + 269892) / (12 * 81000) - 1))), (41, 31, 69))
check('dump fall against 2024', (round(100 * 82027 / _s24), round(100 * 96578 / _s24)), (9, 11))
packet('2024-04-24_planning_board', 2, 'data center definitions'); packet('2025-02-19_planning_board', 2, 'data center/computer facility definitions'); packet('2026-06-03_planning_board', 3, 'water demand for the data center'); packet('2026-06-03_planning_board', 2, 'potential of a data center')
packet('2025-06-03_minutes', 12, 'Global Settlement Agreement'); packet('2025-07-01_minutes', 101, 'were not mailed'); packet('2025-07-01_minutes', 99, 'big budget for litigation who sued you')
packet('2026-10-06_ordinance_BOC_Ord_3626', 1, 'submitted prior to January 1, 2026'); packet('2025-10-29_planning_board', 4, 'preliminary/final site plan application')
check('no vote on a noise ordinance since June 2026', q("select count(*) from agenda_items where meeting_date>='2026-06-04' and lower(description) like '%noise%'")[0][0], 0)
for d, p, w in (('2026-10-06', 65, "constricted as to what we can say"), ('2026-10-06', 66, 'having a muzzle on my mouth'), ('2026-10-06', 65, 'There is a lot of potential for litigation'), ('2026-10-06', 66, 'the Mayor and myself are on the redevelopment committee'), ('2026-10-06', 63, 'has been meeting with the developer'),
                ('2026-10-20', 65, 'prejudicial to the settlement agreement'), ('2026-10-20', 65, 'MAYOR KELLY: Possibly'), ('2026-07-07', 70, 'requires the town to adopt the Kingsland Redevelopment Plan'), ('2026-07-07', 72, 'puts us back into litigation'), ('2026-07-07', 74, 'to remove the trucking depot and allow for the data center use along with other uses')): packet(d + '_minutes', p, w)
packet('2026-09-25_news_23273', 1, 'The settlement agreement contemplates the construction of a data center')

# ---------- thirtieth review: MEETINGS_WITHOUT_MINUTES.md ----------
# nights held since 2014 with no file of minutes, whether the Board voted to approve those minutes, and what else records the night
_held = {}
for d, t, c in q("select meeting_date,title,cancelled from meetings where meeting_date between '2014-01-01' and '2026-12-15'"):
    _held[d] = _held.get(d, False) or (not c and 'cancel' not in (t or '').lower())
_held = {d for d, k in _held.items() if k}
_MF = {}
for f, in q("select distinct source_file from pages where source_file glob '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]_minutes_*'"): _MF.setdefault(f[:10], []).append(f)
_gone = {d: 'No file posted' for d in _held if d not in _MF}
check('nights held and nights without a minutes file', (len(_held), len(_gone)), (343, 50))
# the file posted as the May 21, 2024 minutes is that night's unsigned resolutions
_m21 = _MF['2024-05-21']
check('May 21, 2024 "minutes"', (len(_m21), _m21[0]), (1, '2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf'))
_t21 = ' '.join(flat(t) for t, in q('select text from pages where source_file=?', _m21[0]))
check('no roll call in it', (len(re.findall(r'(?:COMMISSIONER|MAYOR) [A-Z]+: ', _t21)), 'RESOLUTION' in _t21.upper()), (0, True))
_gone['2024-05-21'] = "The posted file holds that night's resolutions, not minutes"
_gone['2024-05-10'] = _gone['2024-06-26'] = "No file posted. The session isn't on the Township's meeting list"
check('sessions not on the list', [d for d in ('2024-05-10', '2024-06-26', '2024-11-08') if d in _held], [])
# two nights held two meetings, each with its own agenda and its own minutes
_two = {'2020-05-19': [('7:00 p.m.', '2020-05-19_agenda_Agenda_444dc6.pdf')], '2024-05-21': [('noon', '2024-05-21_agenda_BOC_Reorg_Agenda_-_5-21-24_bfd88b.pdf'), ('7:00 p.m.', '2024-05-21_agenda_BOC_Agenda_-_5-21-24_429bf7.pdf')]}
_gone['2020-05-19'] = 'The posted minutes cover only the noon meeting that seated the new Board'
_m20 = ' '.join(flat(t) for t, in q('select text from pages where source_file=? order by page_number', next(f for f in _MF['2020-05-19'])))
check('the May 19, 2020 minutes hold none of the evening items', [n for n in range(110, 117) if re.search(rf'\b{n}-(20)?20\b', _m20)], [])
found('2024-06-18_agenda', 3, 'June 26, 2024'); found('2024-06-18_resolution', 14, 'June 26, 2024'); found('2024-12-17_agenda', 1, 'continued on November 8, 2024')
# which later agenda listed each night's minutes for approval
_MO = 'january february march april may june july august september october november december'.split()
_DT = re.compile(r'\b(' + '|'.join(_MO) + r')\s+(\d{1,2})(?:st|nd|rd|th)?\s*(?:\([^)]*\))?\s*,?\s*(20\d\d)', re.I)
_iso = lambda m: f'{m[3]}-{_MO.index(m[1].lower()) + 1:02d}-{int(m[2]):02d}'
_ag = {}
for f, p, t in q("select source_file,page_number,text from pages where source_file glob '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]_agenda_*' and page_number<=2 order by source_file,page_number"): _ag[f] = _ag.get(f, '') + ' ' + flat(t)
_listed = {}
for f, T in _ag.items():
    m = re.search(r'(?<!EXECUTIVE )(?<!SESSION )MINUTES ?:?(.{0,700})', T)
    if not m: continue
    x = re.search(r'EXECUTIVE (SESSION )?MINUTES|COMMUNICATIONS|PROCLAMATION|REPORTS|CORRESPOND|BILLS', m[1])
    for k in _DT.finditer(m[1][:x.start()] if x else m[1][:200]):
        if _iso(k) < f[:10]: _listed.setdefault(_iso(k), set()).add(f[:10])
# votes to approve them that I can point to: posted minutes (file, page, words), or a tape (second)
_OK = {}
def _approve(nights, when, vote, where, pg='', words=''):
    if words: where = found(where, pg, words)
    for d in nights.split(): _OK[d] = (when, vote, where, pg)
_approve('2020-05-19', '2020-06-16', '5-0', '2020-06-16_minutes', 6, 'regular meeting minutes for the May 19, 2020')   # the clerk names the noon meeting separately
_approve('2022-07-19', '2022-08-16', '4-0', '2022-08-16_minutes', 4, 'We have minutes for July 19th, 2021. Motion please.')   # the clerk says 2021; the agenda says 2022
_approve('2022-12-06', '2023-01-03', '5-0', '2023-01-03_minutes', 4, 'We have minutes for December 6, 2022.')
_approve('2023-02-21', '2023-03-21', '4-0', '2023-03-21_minutes', 4, 'We have regular meeting minutes for February 21st, 2023.')
_approve('2024-05-07 2024-05-10', '2024-06-06', '3-0', 'Tape of June 6, 2024', '79 s')
_approve('2024-06-26', '2024-08-20', '5-0', 'Tape of August 20, 2024', '70 s')
_approve('2024-07-16 2024-08-06 2024-08-20 2024-09-03', '2024-10-01', '5-0', '2024-10-01_minutes', 4, 'July 16th, 2024, August 6th, 2024, August 20th, 2024')
_approve('2024-09-17 2024-09-20', '2024-10-15', '5-0', '2024-10-15_minutes', 4, 'September 17, 2024, and September 20, 2024')
_approve('2024-12-03', '2025-01-07', '5-0', '2025-01-07_minutes', 4, 'meeting minutes for December 3rd, 2024')
_approve('2024-12-17', '2025-01-21', '5-0', '2025-01-21_minutes', 4, 'Meeting Minutes for December 17th, 2024')
_approve('2025-03-18', '2025-04-15', '5-0', '2025-04-15_minutes', 4, 'meeting minutes for March 18, 2025')
_approve('2025-08-19 2025-09-02 2025-09-03', '2025-10-07', '5-0', '2025-10-07_minutes', 4, 'August 19, 2025, September 2, 2025, and September 3, 2025')
_approve('2025-12-31', '2026-02-03', '4-0, Kelly abstaining because Kelly was absent that day', '2026-02-03_minutes', 4, 'December 31st, 2025, and January 6th, 2026')
_approve('2026-04-20 2026-04-21 2026-05-05 2026-05-19 2026-06-04', '2026-07-07', '5-0', '2026-07-07_minutes', 4, 'April 20th, 2026; April 21st, 2026; May 5th, 2026; May 19th, 2026; and June 4th, 2026')
_approve('2026-09-01 2026-09-15', '2026-10-20', '5-0', '2026-10-20_minutes', 4, 'September 1st, 2026, and September 15th, 2026')
# recordings: the Township's own audio files, and its own YouTube channel (titles checked by hand on December 25, 2026)
_au = {}
for d, u in q("select meeting_date,url from media_links where url not like '%youtu%' order by url"): _au.setdefault(d, []).append(u)
_au['2024-06-26'] = [u for u in _au['2024-06-18'] if u.endswith('3045.wma')]; _au['2024-06-18'] = [u for u in _au['2024-06-18'] if not u.endswith('3045.wma')]
_au['2020-05-19'] = [u for u in _au['2020-05-19'] if 'Reorganization' not in u]
_yt = {'2026-04-07': 'NgVbneFJ_Q4', '2026-04-20': 'NgVbneFJ_Q4', '2026-04-21': 'YcQexL2_NSo', '2026-05-05': 'xZjlYeaIqyc', '2026-05-19': 'z3TUrWALwC4', '2026-06-04': 'M8ey7M1sdGE',
       '2026-07-21': 'Y9Rot1Lvw5g', '2026-08-04': 'rX89lTOamU0', '2026-08-18': 'oWRlS5grmoE', '2026-09-01': '6Jyy6hDVt-o', '2026-09-15': 'LqadYd9EQug', '2026-11-05': 'Pei0PdLjVBs',
       '2026-11-23': 'mBzk5Uzn2a4', '2026-12-01': 'rqoE-gUL7VM', '2026-12-03': 'bTHXIWxmLnw', '2026-12-15': 'UIxLgGyWo20'}
_news = {}
for r in csv.DictReader(open(os.path.join(HERE, 'data', 'newsletter_votes_2026.csv'))): _news.setdefault(r['meeting_date'], [set(), r['post']])[0].add(r['measure'])
_hear = {'2026-04-07': 'The zoning change for warehouses (ORD 3608), why both rate ordinances were tabled, and the vote on the garage roof (ORD 3609)',
         '2026-04-20': 'The continued session. It has no agenda on file', '2026-04-21': 'Why the special counsel\'s rate was raised from $250 to $295 (RES 103-26), and the garbage carts (ORD 3610, $1,030,000)',
         '2026-05-05': 'The hearing and vote on the garbage carts (ORD 3610), and the developer\'s agreement for the Franklin Avenue project (RES 118-26)',
         '2026-05-19': "Why the firehouse architect's contract was rescinded and voted again (RES 122-26 and 123-26), and the railroad settlement (RES 132-26)",
         '2026-06-04': 'The budget slides, including the claim that debt fell, and two bond ordinances, ORD 3615 ($1,050,000) and ORD 3616 ($2,125,000)',
         '2026-07-21': 'Whether quotes were taken for the $49,500 fire truck garage job (RES 177-26), and the video screens for the chambers (RES 181-26)',
         '2026-08-04': 'How the developer for 507 Franklin Avenue was chosen (RES 203-26), and why one salary ordinance was tabled (ORD 3621)',
         '2026-08-18': 'The $147,974.38 sound system for the chambers (RES 213-26), and who pays for the soil cleanup (ORD 3625)',
         '2026-09-01': 'The payroll company (RES 219-26) and the firehouse dormitory award (RES 231-26): who bid, and at what price',
         '2026-09-15': "Kelly's reason for the one \"no\" on file since 2019 (RES 254-26, on artificial intelligence)",
         '2026-11-05': 'Why a lawyer was hired to write agenda policies (RES 341-26), and which contract was tabled',
         '2026-11-23': 'What the special meeting was for', '2026-12-01': "Evans's reported \"no\" on Evans's own consultant (RES 343-26), and the first reading of the water and sewer rates",
         '2026-12-03': 'Which earlier contract lets rescue money pay for the soil cleanup (ORD 3630 and 3631)',
         '2026-12-15': 'Why the water and sewer rates were tabled, and why the Roche-site lawyer was on a third agenda (RES 397-26)'}
_agn, _voted = {}, {}
for d, m in q('select distinct meeting_date,measure_id from agenda_items'): _agn.setdefault(d, set()).add(m)
for d, m in q('select distinct meeting_date,measure_id from votes'): _voted.setdefault(d, set()).add(m)
rows = []
for d, _se in [(d, k) for d in sorted(_gone) for k in _two.get(d, [('', '')])]:
    a, v = _agn.get(d, set()) if not _se[1] else {m for m, in q('select distinct measure_id from agenda_items where source_file=?', _se[1])}, _voted.get(d, set()); ok = _OK.get(d, ('', '', '', '')); later = sorted(x for x in _listed.get(d, ()) if x > d)
    rec = ('Township audio file. I transcribed it', ' '.join(_au[d])) if d in _au else ("The Township's YouTube video. Not transcribed", 'https://www.youtube.com/watch?v=' + _yt[d]) if d in _yt else ('None found', '')
    n = _news.get(d); hole = len(a - v)
    rows.append((d, _se[0], _gone[d], len(a), hole, later[0] if later else '', ok[0], ok[1], ok[2] + (f' p.{ok[3]}' if ok[2].endswith('.pdf') else f', {ok[3]}' if ok[2] else ''), *rec,
                 f'{len(n[0])} votes: {n[1]}' if n else '', _hear.get(d, '')))
save('meetings_without_minutes.csv', ['meeting_date', 'which_meeting', 'what_is_missing', 'agenda_items', 'agenda_items_with_no_vote_on_file', 'first_listed_for_approval', 'approved_on', 'vote_to_approve', 'where_the_approval_is', 'recording', 'recording_link', 'votes_reported_by_a_newsletter', 'what_to_listen_for'], rows)
_ap = [r for r in rows if r[5]]; _cf = [r for r in rows if r[6]]
check('sets of minutes missing, listed for approval, approved', (len(rows), len(_ap), len(_cf), [r[0] for r in _cf if not r[5]]), (55, 45, 27, []))
check('missing sets by year', dict(sorted(_c28.Counter(r[0][:4] for r in rows).items())), {'2015': 1, '2016': 2, '2018': 1, '2020': 2, '2021': 1, '2022': 3, '2023': 1, '2024': 20, '2025': 5, '2026': 19})
check('recordings for them', dict(_c28.Counter(r[9] for r in rows)), {'None found': 22, 'Township audio file. I transcribed it': 17, "The Township's YouTube video. Not transcribed": 16})
check('not listed', [r[0] for r in rows if not r[5]], ['2015-03-13', '2016-01-22', '2016-03-23', '2018-12-31', '2020-01-14', '2021-03-10', '2022-03-23', '2026-12-01', '2026-12-03', '2026-12-15'])
print('agenda items with no vote on file', sum(r[4] for r in rows), 'of', sum(r[3] for r in rows), '| 2024 on', sum(r[4] for r in rows if r[0] >= '2024'))
check('agenda items on those nights', (sum(r[4] for r in rows), sum(r[3] for r in rows), sum(r[4] for r in rows if r[0] >= '2024')), (400, 759, 393))
rows = []
for y in range(2014, 2027):
    y = str(y); h = [d for d in _held if d[:4] == y]; g = [d for d in _gone if d[:4] == y]
    own = [d for d in h if d not in _gone or d == '2020-05-19']; _k = lambda d: len(_two.get(d, [0]))
    rows.append((y, len(h), len(own), sum(map(_k, g)), sum(_k(d) for d in g if _listed.get(d)), sum(_k(d) for d in g if d in _OK)))
save('minutes_posted_by_year.csv', ['year', 'meeting_nights_on_the_Township_list', 'nights_with_minutes_posted', 'sets_of_minutes_missing', 'of_those_listed_for_approval', 'of_those_with_an_approval_vote_I_can_point_to'], rows)
check('minutes posted by year', {r[0]: (r[1], r[2]) for r in rows if r[0] >= '2020'}, {'2020': (25, 24), '2021': (25, 24), '2022': (25, 22), '2023': (24, 23), '2024': (25, 8), '2025': (26, 21), '2026': (28, 9)})

# votes heard on the three taped nights that finding AAAAAA had called unrecorded, and statements from the tapes
_A = {k: _au[k] for k in ('2024-04-16', '2024-08-20', '2024-09-03')}
_u = lambda d, i=0: _au[d][i]
_say = [   # date, file, second the vote starts, measure, result, note
 ('2024-04-16', 1, 108, 'RES 88-24', 'Passed', 'Five ayes'), ('2024-04-16', 1, 294, 'ORD 3549', 'Introduced', 'Five ayes'), ('2024-04-16', 1, 434, 'RES 93-24', 'Passed', 'No "no" or abstention heard'),
 ('2024-04-16', 1, 524, 'RES 94-24', 'Passed', 'No "no" or abstention heard'), ('2024-04-16', 1, 659, 'RES 95-24', 'Passed', 'Five ayes. The number is read as 94-24'), ('2024-04-16', 1, 841, 'RES 96-24', 'Passed', 'No "no" or abstention heard'),
 ('2024-04-16', 1, 988, 'RES 97-24', 'Passed', 'No "no" or abstention heard'), ('2024-04-16', 1, 1160, 'RES 98-24', 'Passed', 'All ayes, after a discussion of the housing fund'), ('2024-04-16', 1, 1439, 'RES 92-24', 'Passed', 'No "no" or abstention heard'),
 ('2024-04-16', 1, 1634, 'RES 100-24', 'Passed', 'Five ayes'), ('2024-04-16', 1, 1693, 'RES 101-24', 'Passed', 'Five ayes'), ('2024-04-16', 1, 1774, 'RES 89-24', 'Passed', 'Five ayes'), ('2024-04-16', 1, 1876, 'RES 90-24', 'Passed', 'No "no" or abstention heard'),
 ('2024-04-16', 1, 1928, 'RES 99-24', 'Passed', 'Five ayes'), ('2024-04-16', 0, 915, 'RES 91-24', 'Passed', 'No "no" or abstention heard'),
 ('2024-08-20', 0, 1050, 'ORD 3561', 'Introduced again', 'No "no" or abstention heard'), ('2024-08-20', 0, 1107, 'ORD 3560', 'Adopted', 'No "no" or abstention heard'),
 ('2024-08-20', 0, 1168, 'RES 213-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 1277, 'RES 214-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 1334, 'RES 215-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 1412, 'RES 222-24', 'Passed', 'Five ayes'),
 ('2024-08-20', 0, 1431, 'RES 223-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 1453, 'RES 224-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 1565, 'RES 225-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 1665, 'RES 216-24', 'Passed', 'Five ayes'),
 ('2024-08-20', 0, 1721, 'RES 227-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 1810, 'RES 228-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 1917, 'RES 226-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 1968, 'RES 217-24', 'Passed', 'No "no" or abstention heard'),
 ('2024-08-20', 0, 2068, 'RES 218-24', 'Passed', 'No "no" or abstention heard'), ('2024-08-20', 0, 2243, 'RES 219-24', 'Passed', 'No "no" or abstention heard'), ('2024-08-20', 0, 2361, 'RES 220-24', 'Passed', 'Five ayes'), ('2024-08-20', 0, 2513, 'RES 221-24', 'Passed', 'Five ayes'),
 ('2024-09-03', 0, 420, 'ORD 3562', 'Adopted', 'Four ayes. Tucci abstained'), ('2024-09-03', 0, 534, 'RES 236-24', 'Passed', 'Five ayes'), ('2024-09-03', 0, 554, 'RES 231-24', 'Passed', 'Five ayes'), ('2024-09-03', 0, 615, 'RES 232-24', 'Passed', 'Five ayes'),
 ('2024-09-03', 0, 698, 'RES 233-24', 'Passed', 'Five ayes'), ('2024-09-03', 0, 727, 'RES 237-24', 'Passed', 'Five ayes'), ('2024-09-03', 0, 786, 'RES 234-24', 'Passed', 'No "no" or abstention heard'), ('2024-09-03', 0, 889, 'RES 235-24', 'Passed', 'No "no" or abstention heard'),
 ('2024-09-03', 0, 993, 'RES 238-24', 'Tabled to September 17', 'After a closed session that ran from 7:21 to 7:56 p.m. It is the garbage contract')]
_sp = {(d, m): flat(s or '').title() for d, m, s in q('select meeting_date,measure_id,sponsor from agenda_items')}
save('votes_heard_on_recordings.csv', ['meeting_date', 'measure', 'sponsor', 'result', 'what_was_heard', 'recording', 'second'], [(d, m, _sp.get((d, m), ''), r, n, _u(d, i), t) for d, i, t, m, r, n in _say])
for d in _A: check(f'every item on the {d} agenda was heard', sorted(m for x, i, t, m, r, n in _say if x == d), sorted(_agn[d]))
check('resolutions heard', dict(_c28.Counter(r for d, i, t, m, r, n in _say if m.startswith('RES'))), {'Passed': 37, 'Tabled to September 17': 1})
_st = [   # date, file, second, who, how the speaker is known, words, why it matters, report
 ('2020-05-19', 0, 353, 'Kelly', 'Named by the clerk', 'Abstain', "The bill list on Kelly's first night in office. The signed sheets don't cover this vote and the evening minutes aren't posted", 'ABSENCES_AND_ABSTENTIONS.md'),
 ('2022-03-23', 0, 1799, 'Tucci, then mayor', 'By topic: Tucci runs employee insurance', 'we always leave a little extra in there because there are changes during the course of the year', 'The health insurance budget has run well over its cost', 'HEALTH_COSTS_AND_AMBULANCE_BILLING.md'),
 ('2022-03-23', 0, 1885, 'A commissioner', 'Voice not identified', "I think we're at least looking at maybe a sewer utility, which will be a little bit more equitable towards our residents", 'The sewer move was planned two years ahead, as a fairness step', 'HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('2022-03-23', 0, 1082, 'Evans', 'By department: Evans runs finance', 'we would have to do a referendum to allow the increase to go forward', 'The Board knew two years ahead that the legal spending limit was close', 'HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('2022-03-23', 0, 1122, 'Evans', 'By department: Evans runs finance', 'we will not create a bank for 22', 'The 2024 budget later used $1,535,872.27 from a 2022 bank', 'HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('2022-07-19', 0, 755, 'Kelly', 'Named by the clerk', "any and all losses, claims, damages, and or liabilities which arise in whole or in part due to the negligence, actions, and or inactions of 285 Nutley Avenue, its offices, agents, employees, professionals", 'The Township covers the owners even for their own negligence', 'LIMITS_LIFTED.md'),
 ('2022-07-19', 0, 1270, 'A Board member answering a resident', 'Voice not identified', 'there is a plan that will be available i believe after this meeting', 'The plan was not public when the Diamond Spring ordinance was introduced', 'EARLIER_RESEARCH_REVIEW.md'),
 ('2022-12-06', 0, 3115, 'Read into the record', 'A resolution', "the Township of Nutley's 2023 gross increase will be $1.5 million more than 2022, or the equivalent of 4.5 tax points, a $145 increase on the average home", 'What residents were told health insurance would cost in 2023', 'HEALTH_COSTS_AND_AMBULANCE_BILLING.md'),
 ('2023-02-21', 0, 1959, 'A Board member answering a resident', 'Voice not identified', "We have a draft of the report from our engineers. We're going through it at present and I would hope within the next two or three weeks we'll be able to make that public", 'The flood study still is not posted', 'NEWS_AND_BUSINESS_STATEMENTS.md'),
 ('2024-04-02', 0, 780, 'Evans', 'By department: the resolution is Evans\'s', 'necessitating the urgent need to hire temporary accounting services', 'Declared an emergency when the finance chief left. No firm is named', 'MEETINGS_WITHOUT_MINUTES.md'),
 ('2024-04-02', 0, 1453, 'Evans', 'Named by the clerk', "this is fully funded. It's not, we're not talking about new debt or raising taxes in order to get this done", 'The plaza award, $596,000. No mention that the money was federal rescue aid', 'PURCHASING_AND_GRANTS.md'),
 ('2024-04-16', 1, 1206, 'Kelly', 'Named by the clerk', "It's a use them or lose them kind of thing", 'The housing fund, on the night the Board committed $500,000 of it', 'HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('2024-04-16', 1, 1245, 'Evans', 'Kelly asks Evans by name', 'something that we have to do under a affordable housing rehabilitation program, which we have yet to deal with', 'Nearly four years after residents were told the repair money was coming "very, very shortly"', 'HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('2024-06-06', 0, 1259, 'Evans', 'Named by the clerk', 'one of these 3554 is utilization of arp money which is federal money that was given to townships under the american rescue plan act in 2021 that has to be utilized by the end of the year', 'At the introduction, the source of the money was stated', 'PURCHASING_AND_GRANTS.md'),
 ('2024-06-18', 0, 1593, 'A Board member', 'Voice not identified', "So we will be upgrading chambers and we'll be getting a new microphone system. So be patient, please", 'The only mention of the chambers work I heard on these tapes. The cost and the source of the money were not given', 'PURCHASING_AND_GRANTS.md'),
 ('2024-06-18', 0, 2524, "The Township's auditor", 'By what is said', "back to 1977, there has not been an overexpenditure of a budget and there's not been an operating deficit of a budget", 'I found nothing in the ten audits I have that contradicts it', 'CLAIMS_VS_RECORDS.md'),
 ('2024-06-18', 0, 3382, 'Kelly', 'Named by the clerk', 'Abstain', "Matches the signed sheet for the backhoe (RES 172-24)", 'ABSENCES_AND_ABSTENTIONS.md'),
 ('2024-06-18', 0, 4233, 'Evans', 'By what is said', 'the FAQs that were released, I helped craft those to help people understand', "The school district's public explanation of its shortfall was partly written by a commissioner", 'HOW_IT_UNFOLDED.md'),
 ('2024-06-26', 0, 141, "The Township's auditor", 'By what is said', 'It ended up using all of your cap bank this year', 'The 2024 budget had no spending room left', 'HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('2024-06-26', 0, 378, 'Evans', 'By what is said', 'As a reminder, we moved $2.8 million out of this budget … If we did not do that, we would not be able to adopt this budget', 'The sewer move and the legal spending limit, in one breath', 'HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('2024-06-26', 0, 400, 'Evans', 'By what is said', 'that would cause us to go out to the public question this year', 'What would have followed without the sewer move', 'HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('2024-06-26', 0, 462, 'Evans', 'By what is said', "we didn't reduce the budget by $2.8 million. We transferred $2.8 million to another vehicle to bill the taxpayers based upon individual consumption", 'Same', 'HOUSING_SEWER_AND_TRUST_FUNDS.md'),
 ('2024-07-02', 0, 514, 'Evans', 'Named by the mayor', "The first ordinance is 3554. This is a capital bonding ordinance that we do every year … appropriating $2.6 million in bonding", 'At the public hearing, the rescue money was described as bonding. Nobody from the public spoke', 'PURCHASING_AND_GRANTS.md'),
 ('2024-07-02', 0, 852, 'Kelly', 'Named by the clerk', 'everything is in great shape … there are very little limited in terms of the recommendations', "Kelly's view of the 2023 audit. Two years later Kelly abstained on the next audit votes", 'ABSENCES_AND_ABSTENTIONS.md'),
 ('2024-11-21', 0, 848, 'Kelly', 'By what is said', 'it came back at 32 percent higher', 'The garbage contract', 'PURCHASING_AND_GRANTS.md'),
 ('2024-11-21', 0, 994, 'Kelly', 'By what is said', "when the cans are sealed there's going to be less water weight which will result in a 20 reduction in our tipping fees", 'The county bills show the tons fell 8.9% in 2025', 'NEWS_AND_BUSINESS_STATEMENTS.md'),
 ('2024-11-21', 0, 1874, 'Petracco', 'Says "as your public safety director"', 'I insisted that it got investigated … if it doesn\'t, I will go to the attorney general\'s office to make sure it does', "On the school shortfall", 'HOW_IT_UNFOLDED.md'),
 ('2024-11-21', 0, 1967, 'Evans', 'Petracco answers "Tom"', "Can we for a moment stop talking about funny business, please? We're not there", 'Same exchange', 'HOW_IT_UNFOLDED.md'),
 ('2024-11-21', 0, 6022, 'Tucci', "By department: the resolution is Tucci's", 'which will be reimbursed by fema at 90 percent', 'The Memorial Park pond job, up to $580,000', 'PURCHASING_AND_GRANTS.md'),
 ('2024-11-21', 0, 6715, 'Evans', 'By the order of the votes', "I'm going to second this, but Mayor, I'd like to see the scope of this. This sounds like an IT function, and it's not something that I'm aware of", "Kelly's wireless consultant, up to $7,000. Evans then voted yes", 'MEETINGS_WITHOUT_MINUTES.md'),
 ('2024-12-03', 0, 1230, 'A school board official', 'By what is said', 'Two years ago, our boards through subcommittees began an open dialogue to address these critical issues', 'It puts the start of the talks near December 2022', 'HOW_IT_UNFOLDED.md'),
 ('2024-12-03', 0, 1840, 'Evans', 'Named by the mayor', 'for $9.8 million dollars we will be able to acquire uh 777 … fully improved and ready for use by the school district in time for september of 2025', 'What was promised when ORD 3574 was introduced', 'HOW_IT_UNFOLDED.md'),
 ('2024-12-03', 0, 1929, 'Tucci', 'Named by the clerk', 'I abstain', 'The first vote on buying 777 Bloomfield Avenue', 'HOW_IT_UNFOLDED.md'),
 ('2024-12-03', 0, 2212, 'Evans', "By department: the resolution is Evans's", 'they have not made any reportable disqualifying contributions to a political or candidate committee in a township in the previous one year', "O'Toole Scrivo's contract. Its two name partners each gave Tucci $1,000 on June 4, 2024", 'DONORS_AND_CERTIFICATIONS.md')]
save('recording_statements.csv', ['meeting_date', 'speaker', 'how_I_know_who_it_is', 'words', 'why_it_matters', 'report', 'recording', 'second'], [(d, w, h, x, y, r, _u(d, i), t) for d, i, t, w, h, x, y, r in _st])
for r in _st:
    if not os.path.exists(os.path.join(HERE, r[7])): bad.append(f'statement points to a missing report: {r[7]}')

# ---------- thirtieth review: dump tons (IIIIII) and the 2024 spending limit (OOOOOO) ----------
# the county's price was $74.00 a ton in 2024 and stayed there, so each bill gives the exact tons
_cy = sorted((d, po, a, f, p) for f, p, d, po, v, a in q("select source_file,page_number,meeting_date,po_number,vendor,amount from payments where meeting_date>='2023-02'") if re.match(r'ESSEX(CTY|CNTY|COUNTY)?UTIL', re.sub('[^A-Z]', '', (v or '').upper())))
_ton = lambda a: round(a / 74, 2)
_even = [b for b in _cy if b[0] >= '2024-02' and abs(_ton(b[2]) * 74 - b[2]) < .005]
check('dump bills since February 2024 that are whole hundredths of a ton at $74.00', (len(_even), sum(b[0] >= '2024-02' for b in _cy), sum(abs(_ton(b[2]) * 74 - b[2]) < .005 for b in _cy if b[0] < '2024-02')), (32, 32, 0))
_mon = [f'{y}-{m:02d}' for y in (2024, 2025, 2026) for m in range(1, 13)]
_left = [b for b in _cy if b[0] >= '2024-02']; rows = []; _tn = {}
for s in _mon:
    if s > '2026-10': break
    if s in ('2025-03', '2026-08'):
        rows.append((s, {'2025-03': '2025-04-15', '2026-08': '2026-09-15'}[s], '', '', '', "That night's bill list isn't posted")); continue
    b = _left.pop(0) if s != '2025-12' else _left.pop(1)   # two bills on March 3, 2026: the larger is taken as December's, as in the two years before
    _tn[s] = _ton(b[2]); note = 'Exactly 1,000 tons. It looks like an estimate' if s == '2025-09' else 'Two bills were paid that night. I took the larger as December and the smaller as January' if s in ('2025-12', '2026-01') else ''
    rows.append((s, b[0], b[1], f'{b[2]:.2f}', f'{_ton(b[2]):.2f}', note))
check('no dump bill left over', len(_left), 0)
save('dump_tons_by_month.csv', ['month_of_service', 'bill_list_date', 'order', 'bill', 'tons_at_74_dollars', 'note'], rows)
_y4 = lambda y, skip: round(sum(t for s, t in _tn.items() if s[:4] == y and s[5:] not in skip and s[5:] <= ('10' if '2026' in (y, skip[-1] if skip else '') else '12')), 2)
_t24 = round(sum(t for s, t in _tn.items() if s[:4] == '2024'), 2); _t24x = round(_t24 - _tn['2024-03'], 2); _t25 = round(sum(t for s, t in _tn.items() if s[:4] == '2025'), 2); _t25lo = round(_t25 - _tn['2025-12'] + _tn['2026-01'], 2)
check('tons 2024, the same eleven months of 2024, 2025', (_t24, _t24x, _t25, _t25lo), (12386.82, 11449.04, 10430.13, 10233.49))
check('fall in tons, 2025', (round(100 * (1 - _t25 / _t24x), 1), round(100 * (1 - _t25lo / _t24x), 1), round((_t24x - _t25) * 74), round((_t24x - _t25lo) * 74)), (8.9, 10.6, 75399, 89951))
_s26 = [m for m in ('01', '02', '03', '04', '05', '06', '07', '09', '10')]; _t26 = round(sum(_tn['2026-' + m] for m in _s26), 2); _c26 = round(sum(_tn['2024-' + m] for m in _s26), 2)
check('tons January to October 2026 without August', (_t26, _c26, round(100 * (1 - _t26 / _c26), 1)), (8632.45, 9271.91, 6.9))
check('a fifth of the 2024 tons', (round(_t24 * .2, 2), round(_t24 * .2 * 74)), (2477.36, 183325))
# the 1977 spending limit, as printed in each budget
_b = lambda y: next(f for f in FILES30 if f.startswith(f'undated_financial_{y}'))
FILES30 = [f for f, in q("select distinct source_file from pages where source_file like 'undated_financial_%'")]
_caps = [  # year, version, file, page, base, base adjustment, limit at 3.5%, within-limit total, bank used (older), bank used (newer)
 ('2022', 'adopted', '2022_Adopted_Municipal_Budget_4', 6, '44,459,345.00', '(3,300.00)', '46,116,035.68', '45,359,824.00', '', ''),
 ('2023', 'introduced', '2023_Introduced_Municipal', 6, '45,359,823.84', '', '48,107,978.00', '48,107,978.00', '1,029,096.71', ''),
 ('2023', 'adopted', '2023_Adopted_Municipal', 19, '45,359,823.84', '', '47,607,978.00', '47,336,101.00', '529,096.71', ''),
 ('2024', 'introduced', '2024_Introduced_Municipal', 21, '47,670,171.00', '334,070.00', '51,911,693.60', '51,911,693.60', '1,535,872.27', '951,805.87'),
 ('2024', 'adopted', '2024_Adopted_Municipal', 23, '47,402,561.00', '66,460.00', '51,136,509.62', '51,135,745.60', '1,535,872.27', '453,598.24'),
 ('2025', 'adopted', '2025_Adopted_Municipal_Budget_b', 16, '50,542,843.10', '(592,902.50)', '54,539,277.06', '53,989,149.86', '', ''),
 ('2026', 'adopted', '2026_Adopted_Municipal_Budget_7', 10, '53,989,149.66', '', '56,529,912.82', '55,235,037.26', '764.12', '550,127.15')]
_nm = lambda s: float(re.sub(r'[(),]', '', s)) * (-1 if s.startswith('(') else 1) if s else 0.0
rows = []; _left_over = {}
for y, k, pre, p, *v in _caps:
    f = _b(pre)
    for w in v:
        if w: quote(f, p, w)
    if k == 'adopted': _left_over[y] = round(_nm(v[2]) - _nm(v[3]), 2)
    rows.append((y, k, *[f'{_nm(w):.2f}' if w else '' for w in v], f'{_nm(v[2]) - _nm(v[3]):.2f}', f, p))
save('spending_limit_sheets.csv', ['year', 'version', 'last_years_spending_the_limit_starts_from', 'adjustment_to_it', 'limit_at_3.5_percent', 'spending_under_the_limit', 'banked_room_used_older_year', 'banked_room_used_newer_year', 'room_left', 'budget_file', 'page'], rows)
check('room left on each sheet', _left_over, {'2022': 756211.68, '2023': 271877.0, '2024': 764.02, '2025': 550127.2, '2026': 1294875.56})
# the 2026 sheet shows the Township's own method: a year's bank is the room left on that year's sheet
check('the method', (abs(764.12 - _left_over['2024']) < .2, abs(550127.15 - _left_over['2025']) < .2), (True, True))
_used = round(1535872.27 + 453598.24, 2)
check('banked room used in 2024 and what the sheets support', (_used, round(_left_over['2022'] + _left_over['2023'], 2), round(_used - _left_over['2022'] - _left_over['2023'], 2)), (1989470.51, 1028088.68, 961381.83))
# the same method, tested on every year: last year's spending under the limit x 1.035 + new construction - this year's spending
_in = {2017: 41128756.00, 2018: 41400629.00, 2019: 42214274.00, 2020: 43087811.00, 2021: 44212645.00, 2022: 45359824.00, 2023: 47336101.00, 2024: 50542843.10, 2025: 53989149.86}
_nc = {2018: 202478.50, 2019: 117996.19, 2020: 124186.03, 2021: 164336.36, 2022: 100613.60, 2023: 131463.61, 2025: 117434.45}
_bk = {y: round((44459345.00 if y == 2022 else _in[y - 1]) * 1.035 + n + (2110000.00 if y == 2025 else 0) - _in[y], 2) for y, n in _nc.items()}
_pr = {2018: 1369411.96, 2019: 753373.21, 2020: 728148.62, 2022: 1535872.27, 2023: 453598.24, 2025: 550127.15}   # printed in a later budget as that year's bank
check('years the method matches what a later budget printed', {y: abs(_bk[y] - _pr[y]) < 700.5 for y in _pr}, {2018: True, 2019: True, 2020: True, 2022: False, 2023: False, 2025: True})
check('bank by the method, 2022 and 2023', (_bk[2022], _bk[2023]), (756211.67, -257219.55))
for pre, p, w in (('2020_Adopted_Municipal', 6, '753,373.21'), ('2021_Adopted_Municipal', 21, '728,148.62'), ('2020_Adopted_Municipal', 6, '1,369,411.96'), ('2023_Adopted_Municipal', 19, '453,598.24'), ('2023_Adopted_Municipal', 11, '(181,721.24)'), ('2023_Adopted_Municipal', 11, '271,877.00'), ('2023_Introduced_Municipal', 6, '1,029,096.71'), ('2022_Certified_Municipal', 13, '756,211')): quote(_b(pre), p, w)
check('growth in spending under the limit', {y: round(100 * (b / a - 1), 2) for y, a, b in ((2022, _in[2021], _in[2022]), (2023, _in[2022], _in[2023]), (2024, _in[2023], 51135745.60), (2025, 51135745.60, _in[2025]), (2026, _in[2025], 55235037.26))}, {2022: 2.59, 2023: 4.36, 2024: 8.03, 2025: 5.58, 2026: 2.31})
check('without the unexplained room', (round(961381.83 - 764.02, 2), round(1535872.27 - 756211.68, 2), round(961381.83 + 271877.00, 2), round(100 * 181721.24 / 453598.24)), (960617.81, 779660.59, 1233258.83, 40))
check('the $750,000 left in would explain 2022 to within five dollars', round((44212645 + 750000 + 246700 + 3300) * 1.035 + 100613.60 - 45359824 - 1535872.27, 1), 4.9)
packet('2021-11-30_resolution', 48, 'so that the unexpended balance will not be funded in the 2022 Budget')
# the sewer move against both limits, and what residents were told
for w in ('185,913.00', '479,326.00', '2,202,559.00'): quote(_b('2024_Adopted_Municipal'), 86, w)
check('most the move could free under the spending limit', 185913 + 479326, 665239)
quote(_b('2023_Adopted_Municipal'), 77, '3,994,883.00'); quote(_b('2024_Adopted_Municipal'), 1, '07/18/2024'); quote(_b('2024_Adopted_Municipal'), 1, 'full compliance')
quote(_b('2025_Adopted_Municipal_Budget_b'), 16, 'PILOT Revenue 2,110,000.00'); check('2025 tax-deal lines', (900000 + 410000 + 800000, round(2110000 - 550127.20, 2)), (2110000, 1559872.80))
for d, p, w in (('2022-05-03_minutes', 20, 'this is a paper entry'), ('2023-05-02_minutes', 12, "It's a paper entry that we do every year in the event that we face extraordinary cost increases"), ('2023-04-04_minutes', 7, 'one we do every year'), ('2024-10-01_minutes', 34, 'certainly more equitable based on your usage'), ('2025-01-21_minutes', 40, 'We just found ourselves a need to change'), ('2025-05-06_attachment_2025_Municipal_Budget_Presentation', 6, 'billed based upon usage')): packet(d, p, w)
quote(_b('2024_Adopted_Municipal'), 25, '(2,679,858.40)'); quote(_b('2024_Adopted_Municipal'), 25, '1,779,356.64'); quote(_b('2024_Municipal_Budget_Presentation'), 4, '2,673,760'); quote(_b('2024_Municipal_Budget_Presentation'), 4, '185,914')
_l2 = law('N.J.S.A. 40A:4-45.2')
check('law on moved services', all(w in _l2 for w in ('prior to the final adoption of the budget', 'the municipality shall deduct from its final appropriations upon which its permissible expenditures are calculated')), True)
check('law on banked room', 'in either of the next two succeeding years' in law('N.J.S.A. 40A:4-45.15a'), True)
found('2024-01-16_ordinance_BOC_Ord_3536', 1, 'Water and Sewer Utility')

# ---------- thirtieth review: SUGGESTED_QUERIES_TESTED.md ----------
# Nutley's own bid limit by order number: $17,500 until November 8, 2017, $30,000 until the October 2025 vote, then $53,000
_lim30 = lambda po: 17500 if po < '17-03700' else 30000 if po < '25-02922' else 53000
_not30 = re.compile(r'CC1 NJ|STONEFIELD INVEST|FEDIGAN|AGENCY|PENSION|EMPLOYEES RET|SOCIAL SEC|MEDICARE|PRUDENTIAL|TREASURER|STATE OF|NJ DEPT|COMMISSION|SURETY|DIRECT ENERGY|VERIZON|CABLEVISION|SPRINT|POSTMASTER|MTAG|USBANK|PUBLIC SERVICE|PETTY|EMPIRE V|TITLE|ESCROW|REFUND|ESTATE|INSURANCE CO|FLOOD', re.I)
_ord30 = {}
for v, po, a, d, *dep in q("""select vendor,po_number,amount,meeting_date,coalesce(public_affairs,0),coalesce(revenue_finance,0),coalesce(public_safety,0),coalesce(public_works,0),
        coalesce(parks_property,0),coalesce(water_sewer_utility,0) from payments where po_number glob '[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9]' and po_number>='15-' order by meeting_date"""):
    if not v or NOT_PURCHASE.search(v) or _not30.search(v) or po in SKIP_PO: continue
    o = _ord30.setdefault((name_pattern(v), po), [v, 0.0, d, d, [0.0] * 6]); o[1] += a; o[3] = max(o[3], d); o[4] = [x + y for x, y in zip(o[4], dep)]
_DEP30 = ['Public Affairs', 'Revenue and Finance', 'Public Safety', 'Public Works', 'Parks and Public Property', 'Water']
_dn30 = lambda s: _DEP30[s.index(max(s))] if max(s) > 0 else ''
_o30 = [(po, v, round(t, 2), _dn30(s), a, b) for (k, po), (v, t, a, b, s) in _ord30.items()]
_near = sorted(x for x in _o30 if .965 * _lim30(x[0]) <= x[2] <= _lim30(x[0]))
check('orders within 3.5% under the limit', len(_near), 23)
save('near_limit_orders.csv', ['order', 'vendor', 'total', 'department', 'first_paid', 'last_paid', 'nutley_limit', 'under_by'], [(*x, _lim30(x[0]), f'{_lim30(x[0]) - x[2]:.2f}') for x in _near])
_band = lambda lo, hi: [sum(1 for x in _o30 if '17-03700' <= x[0] < '25-02922' and p / 100 * 30000 < x[2] <= (p + 5) / 100 * 30000) for p in range(lo, hi, 5)]
check('no pile-up under $30,000 (5% steps from 75% to 125%)', _band(75, 125), [39, 28, 21, 21, 28, 19, 17, 11, 15, 12])
_nd = _c28.Counter(x[3] for x in _near); _md = _c28.Counter(x[3] for x in _o30 if .5 * _lim30(x[0]) <= x[2] <= 1.5 * _lim30(x[0]))
check('near the limit by department', (_nd['Parks and Public Property'], _nd['Public Works'], _nd['Public Safety'], _nd['Revenue and Finance'], _nd['Public Affairs']), (6, 7, 5, 3, 2))
check('mid-size orders by department', (_md['Parks and Public Property'], _md['Public Safety'], _md['Public Works'], _md['Revenue and Finance'], _md['Public Affairs']), (194, 172, 155, 113, 63))
# orders to one vendor within ten order numbers of each other, each at or under the limit, together over it, vendor in no agenda, resolution, ordinance or notice
_by = _c28.defaultdict(list)
for (k, po), (v, t, a, b, s) in _ord30.items():
    if t >= 500: _by[k].append((po[:2], int(po[3:]), po, round(t, 2), v, a, b, _dn30(s)))
_why = {'national': 'Fuel deliveries priced by the State contract', 'montclair': 'Another town, under a shared-service agreement', 'pennoni': 'Engineering contract voted each year', 'dmr': 'Planning contract voted each year',
        'motorola': 'Radio contracts voted by the Board', 'turn': 'Uniform contract voted by the Board', 'nutley': 'Yearly grant voted by the Board', 'family': 'Yearly grant voted by the Board'}
_st15 = {'EAST COAST': 'On the State-contract list the Board approved December 1, 2015', 'BEYER': 'On the State-contract list the Board approved December 1, 2015', 'VAN DINES': 'On the State-contract list the Board approved December 1, 2015'}
rows = []
for k, l in _by.items():
    l.sort(); i = 0
    while i < len(l):
        j = i
        while j + 1 < len(l) and l[j + 1][0] == l[i][0] and l[j + 1][1] - l[j][1] <= 10: j += 1
        g = l[i:j + 1]; L = _lim30(g[0][2]); tot = round(sum(x[3] for x in g), 2)
        if len(g) > 1 and tot > L and max(x[3] for x in g) <= L:
            since = f'{2000 + int(g[0][0]) - 1}-01'; last = max(x[6] for x in g)
            if not [d for d in _said30(k, 'formal', formal) if since <= d <= last]:
                w = next((_why[z] for z in _why if z in g[0][4].lower()), ''); n = next((_st15[z] for z in _st15 if z in g[0][4]), '')
                rows.append((g[0][4], g[0][2], len(g), '; '.join(f'{x[2]} ${x[3]:,.2f}' for x in g), f'{tot:.2f}', L, g[0][7], min(x[5] for x in g), last, 'no' if w else 'yes', w or n))
        i = j + 1
rows.sort(key=lambda r: (r[9] == 'no', r[0], r[1]))
save('back_to_back_orders.csv', ['vendor', 'first_order', 'orders_in_group', 'orders', 'together', 'nutley_limit', 'department', 'first_paid', 'last_paid', 'kept_after_reading', 'note'], rows)
_keep = [r for r in rows if r[9] == 'yes']
check('back-to-back groups: all, kept, vendors kept', (len(rows), len(_keep), len({name_pattern(r[0]) for r in _keep})), (21, 15, 9))
for v, tot in (('EAST COAST', '31383.70'), ('EAST COAST', '45848.20'), ('JEN ELECTRIC', '37731.65'), ('JEN ELECTRIC', '35637.75'), ('FRANKLIN FLOORS', '31855.00'), ('G&C', '32600.00'), ('PERFORMANCE TRAILERS', '36352.69'), ('BEYER FORD', '56072.78'), ('BEYER FORD', '58119.60')):
    check(f'group {v} {tot}', any(r[0].startswith(v) and r[4] == tot for r in _keep), True)
# a wider net: two or more orders in one order year, each at least 40% of the limit and none over it, together at least a quarter over it
_state15 = lambda v: any(w in v.upper() for w in ('EAST COAST', 'BEYER', 'VAN DINES', 'CAMPBELL FOUNDRY', 'NATIONAL FUEL', 'JOHNSTON COMM', 'CDW'))
_yr30 = _c28.defaultdict(list)
for (k, po), (v, t, a, b, s) in _ord30.items(): _yr30[k, po[:2]].append((po, round(t, 2), _dn30(s), a, b, v))
rows = []
for (k, y), l in _yr30.items():
    g = sorted(x for x in l if x[1] >= .4 * _lim30(x[0])); L = max(_lim30(x[0]) for x in l)
    if len(g) < 2 or max(x[1] for x in l) > L or sum(x[1] for x in g) <= 1.25 * L: continue
    last = max(x[4] for x in g)
    if [d for d in _said30(k, 'formal', formal) if f'{1999 + int(y)}-01' <= d <= last]: continue
    m = sorted({d for d in _said30(k, 'spoken', spoken) if f'{1999 + int(y)}-01' <= d <= last})
    rows.append((g[0][5], 2000 + int(y), g[0][2], len(g), '; '.join(f'{x[0]} ${x[1]:,.2f}' for x in g), f'{sum(x[1] for x in g):.2f}', f'{sum(x[1] for x in l):.2f}', L, min(x[3] for x in g), last,
                 '; '.join(m), 'On the State-contract list the Board approved December 1, 2015' if _state15(g[0][5]) else ''))
rows.sort(key=lambda r: (r[11] != '', -float(r[5]) / r[7]))
save('repeat_orders_by_year.csv', ['vendor', 'order_year', 'department', 'larger_orders', 'orders', 'larger_orders_total', 'all_orders_that_year', 'nutley_limit', 'first_paid', 'last_paid', 'said_aloud_in_minutes', 'note'], rows)
check('repeat orders by year: all, not on the State list', (len(rows), sum(not r[11] for r in rows)), (28, 17))
_g = lambda v, y: next((r for r in rows if r[0].startswith(v) and r[1] == y), None)
check('Manor 2024', (_g('MANOR', 2024)[4], _g('MANOR', 2024)[5]), ('24-01428 $24,400.00; 24-02374 $17,850.00; 24-04141 $24,675.00', '66925.00'))
check('J & B 2016', (_g('J & B', 2016)[4], _g('J & B', 2016)[5]), ('16-02223 $16,775.00; 16-02800 $16,775.00', '33550.00'))
check('Kennedy 2023', _g('THE KENNEDY', 2023)[5], '77698.00'); check('Viola 2024', _g('VIOLA', 2024)[5], '57842.83'); check('Franklin Floors 2020', _g('FRANKLIN FLOORS', 2020)[5], '43650.00')
# two different vendors, order numbers one or two apart, same department, each a quarter of the limit or more and within it, together over it
_all30 = {po: (v, round(t, 2), _dn30(s), a, b, k) for (k, po), (v, t, a, b, s) in _ord30.items()}; rows = []
for po, (v, t, dn, a, b, k) in _all30.items():
    for step in (1, 2):
        o2 = f'{po[:3]}{int(po[3:]) + step:05d}'
        if o2 in _all30:
            v2, t2, dn2, a2, b2, k2 = _all30[o2]
            if k2 != k and dn2 == dn and min(t, t2) >= .27 * _lim30(po) and max(t, t2) <= _lim30(po) < t + t2:
                nm = lambda kk, last: 'yes' if [d for d in _said30(kk, 'formal', formal) if f'{1999 + int(po[:2])}-01' <= d <= last] else 'no'
                rows.append((po, v, f'{t:.2f}', o2, v2, f'{t2:.2f}', f'{t + t2:.2f}', _lim30(po), dn, b, b2, nm(k, b), nm(k2, b2)))
rows.sort(); save('neighboring_orders.csv', ['order_1', 'vendor_1', 'amount_1', 'order_2', 'vendor_2', 'amount_2', 'together', 'nutley_limit', 'department', 'paid_1', 'paid_2', 'vendor_1_in_a_public_vote_or_notice', 'vendor_2_in_a_public_vote_or_notice'], rows)
check('neighboring orders: all, neither vendor named', (len(rows), sum(r[11] == r[12] == 'no' for r in rows)), (37, 20))
_mv = [r for r in rows if {'MANOR', 'VIOLA'} == {r[1].split()[0], r[4].split()[0]}]
check('Manor beside Viola', [(r[0], r[3], r[6]) for r in _mv], [('24-02374', '24-02375', '38388.66'), ('24-04140', '24-04141', '48423.08')])
_pc = _c28.Counter(frozenset((_all30[r[0]][5], _all30[r[3]][5])) for r in rows); check('vendor pairs that repeat', sorted(n for n in _pc.values() if n > 1), [2, 2])
check('Manor and the two neighboring Viola orders', round(66925 + 20538.66 + 23748.08, 2), 111211.74)
for pre, p, w in (('2016-08-16_bill_list', 8, 'J & B CERAMIC TILE CO'), ('2016-09-06_bill_list', 8, 'J & B CERAMIC TILE'), ('2024-08-06_bill_list', 5, 'MANOR CONSTRUCTION'), ('2024-10-15_bill_list', 4, 'MANOR CONSTRUCTION'), ('2025-04-01_bill_list', 4, 'MANOR CONSTRUCTION')): found(pre, p, w)
check('Manor, J & B and four others in no page outside the bill lists', [n for n in ('manor construction serv', 'b ceramic tile', 'franklin floors', 'performance trailers', 'g&c electronics', 'jen electric') if [1 for f, t in q("select source_file,text from pages where source_file glob '20*' and source_file not like '%bill_list%' and lower(text) like ?", '%' + n + '%') if len(re.findall(r'\d\d-\d{5}', flat(t))) < 8]], [])
# the unmatched $13,395.75 on the rescue-money list is one check for two furniture orders
check('National Business Furniture, August 6, 2024', q("select po_number,amount from payments where upper(vendor) like 'NATIONAL BUSINESS FURN%' and meeting_date='2024-08-06' order by 1"), [('24-02130', 12210.24), ('24-02235', 1185.51)])
check('its total', round(12210.24 + 1185.51, 2), 13395.75)
_l7 = law('N.J.S.A. 40A:11-7'); check('law on dividing contracts', all(w in _l7 for w in ('shall be divided, so as to bring it or any of the parts thereof under the bid threshold', 'all of the goods or services requisite for the completion of such contract shall be included in one contract')), True)
check('law on quotes', 'shall include a copy of the record with the voucher used to pay the vendor' in law('N.J.S.A. 40A:11-6.1'), True)
_ec = q("select po_number,amount,source_file,page_number from payments where upper(vendor) like 'EAST COAST%' and po_number in ('24-04296','24-04297','25-04355') order by 1")
check('East Coast pair, then one order', [(r[0], r[1]) for r in _ec], [('24-04296', 15691.85), ('24-04297', 15691.85), ('25-04355', 31383.7)])
check('East Coast since 2016', q("select count(*),round(sum(amount),2) from payments where upper(vendor) like 'EAST COAST EM%'")[0], (67, 452429.24))
_ls = found('2015-12-01_minutes', 64, 'East Coast Emergency Ltg'); quote(_ls, 65, 'Beyer Ford'); quote(_ls, 65, 'Van Dines')
quote(found('2020-05-05_bill_list', 2, '29,987.00'), 2, 'CARAVELLA'); quote(found('2020-12-01_bill_list', 5, '4,950.00'), 5, 'CARAVELLA')
quote(found('2021-08-17_agenda', 3, 'Caravella'), 3, '175,000')
check('Caravella 2020-2021', q("select po_number,amount,meeting_date from payments where upper(vendor) like 'CARAVELLA%' order by meeting_date"), [('20-01020', 29987.0, '2020-05-05'), ('20-03408', 4950.0, '2020-12-01'), ('21-02323', 175000.0, '2021-11-30')])
quote(found('2012-06-05_minutes', 72, 'VERZI'), 72, '15,300'); quote(found('2012-06-05_minutes', 72, 'VERZI'), 72, '14,000')
# the vote to raise the limit was "temporary"
quote('2017-11-08_minutes_Minutes_971b6e.pdf', 3, "we're increasing the bidding threshold from 17,500 to 30,000 temporarily"); quote('2017-11-08_minutes_Minutes_971b6e.pdf', 23, "We'll evaluate this at the first of the year")
quote('2025-10-07_resolution_BOC_Resolutions_-_10-7-25_93619a.pdf', 5, 'September 16, 2025')
# the five queries as they were sent, with only the names corrected, on the unrepaired table
_M = 'main.payments'
_plain30 = {1: q(f"select count(*) from (select 1 from {_M} where amount>0 group by upper(trim(vendor)),substr(meeting_date,1,7) having count(distinct po_number)>=2 and max(amount)<17500 and round(sum(amount),2)>=17500)")[0][0],
      2: q(f"select count(*) from (select 1 from {_M} where amount>0 group by upper(trim(vendor)),substr(meeting_date,1,4) having round(max(amount),2)<44000 and round(sum(amount),2)>=44000)")[0][0],
      3: q("select sum(lower(description) like '%change order%'),sum(lower(description) like '%emergency%'),sum(lower(description) like '%sole source%' or lower(description) like '%proprietary%') from agenda_items")[0],
      4: q("select count(*) from bill_lists where stated_total is null or abs(stated_total-parsed_total)>1")[0][0]}
check('queries with only the names corrected', _plain30, {1: 381, 2: 300, 3: (223, 138, 12), 4: 34})
import os as _os
_sql = open(_os.path.join(globals().get('SQLDIR', HERE), 'suggested_queries.sql')).read()
_parts = re.split(r'(?m)^-- QUERY (\d)[^\n]*\n', _sql)[1:]; _res30 = {}
for n, s in zip(_parts[::2], _parts[1::2]): _res30[int(n)] = len(q(s.strip().rstrip(';')))
check('rows returned by the corrected queries', _res30, {1: 78, 2: 95, 3: 436, 4: 34, 5: 41, 6: 57})

# ---- older bill lists (2010 to 2015), firms tied to board members, and other facts the lifted limits turned up ----
_f30 = lambda n: next(p for p in (os.path.join(globals().get('SQLDIR', os.path.join(HERE, 'data')), n), os.path.join(HERE, 'data', n)) if os.path.exists(p))
_rd30 = lambda n: list(csv.DictReader(open(_f30(n), newline='')))
_alltext = lambda s, a, b: ' '.join(page(s, p) for p in range(a, b + 1))
_old = _rd30('old_bill_list_totals.csv')
check('old bill lists: number, payments, dollars', (len(_old), sum(int(r['payments_read']) for r in _old), round(sum(float(r['total_read']) for r in _old), 2)), (113, 28486, 480662836.85))
_dif = [abs(float(r['difference_percent'])) for r in _old if r['difference_percent']]
check('old bill lists within .01%, 1% and 3% of the printed total', tuple(sum(d <= k for d in _dif) for k in (.01, 1, 3)), (64, 98, 102))
check('printed totals found in the page text', sum(f"{float(r['total_printed']):,.2f}" in _alltext(r['source_file'], int(r['first_page']), int(r['last_page']) + 3) for r in _old if r['total_printed']), 105)
_op = _rd30('old_payments_named_firms.csv')
check('old payments: every amount marked yes is on its page', [r for r in _op if r['amount_in_the_page_text'] == 'yes' and f"{float(r['amount']):,.2f}" not in page(r['source_file'], int(r['page'])) and r['amount'] not in page(r['source_file'], int(r['page']))], [])
def _firm(name, where):
    """payments by year, 2010 on: the older lists read from the minutes, 2016 on from the repaired payments"""
    y = _c28.defaultdict(lambda: [0, 0.0])
    for r in _op:
        if r['firm'] == name: y[r['bill_list_date'][:4]][0] += 1; y[r['bill_list_date'][:4]][1] += float(r['amount'])
    for d, a in q(f'select meeting_date,amount from payments where {where}'): y[d[:4]][0] += 1; y[d[:4]][1] += a
    return {k: (v[0], round(v[1], 2)) for k, v in sorted(y.items())}
_dl = _firm('Delgen Press', "replace(upper(vendor),' ','') like '%DELGEN%'"); _af = _firm('Artistic Fence', "upper(vendor) like '%ARTISTIC FEN%'"); _rb = _firm('Raiders booster club', f'({RAID})')
_tot = lambda d: (sum(v[0] for v in d.values()), round(sum(v[1] for v in d.values()), 2))
check('Delgen Press since September 2010', _tot(_dl), (607, 259026.10)); check('Artistic Fence since 2010', _tot(_af), (72, 60337.03)); check('Raiders since 2012', _tot(_rb), (144, 304789.33))
check('Delgen: years over the $17,500 limit then in force', [y for y, v in _dl.items() if y <= '2017' and v[1] > 17500], ['2014', '2016', '2017'])
check('Delgen: largest single payment', max(float(r['amount']) for r in _op if r['firm'] == 'Delgen Press'), 5079.0)
_who = {'Delgen Press': ('Gregory Tolve, Zoning Board', 'lists The Delgen Press, Inc. as income'), 'Artistic Fence': ('John Cafone, Zoning Board', 'lists the firm as the business Cafone owns')}
save('board_member_firms_paid.csv', ['firm', 'board_member', 'what_the_disclosure_says', 'year', 'payments', 'amount'], [(n,) + _who[n] + (y, v[0], f'{v[1]:.2f}') for n, d in (('Delgen Press', _dl), ('Artistic Fence', _af)) for y, v in d.items()])
check('Delgen and Artistic Fence in no vote or agenda', [n for n in ('delgen press', 'artistic fence') if [1 for f, t in q("select source_file,text from pages where (source_file like '%_agenda_%' or source_file like '%_resolution_%') and source_file glob '20*' and lower(text) like ?", '%' + n + '%') if len(re.findall(r'\d\d-\d{5}', flat(t))) < 8 and not re.search('planning|zoning|other_board', f)]], [])
_gift = {'2023': 1275.0, '2024': 1500.0}
save('raiders_by_year.csv', ['year', 'payments', 'paid_by_the_Township', 'club_gifts_to_Tucci'], [(y, v[0], f'{v[1]:.2f}', f'{_gift[y]:.2f}' if y in _gift else '') for y, v in _rb.items()])
check('Raiders gifts to Tucci', q("select substr(contribution_date,1,4),sum(amount) from campaign_contributions where upper(contributor||' '||coalesce(employer,'')) like '%RAIDER%' group by 1 order by 1"), [('2023', 1275.0), ('2024', 1500.0)])
check('Raiders, three years before and after the first gift', (round(sum(_rb[y][1] for y in ('2020', '2021', '2022')), 2), round(sum(_rb[y][1] for y in ('2023', '2024', '2025')), 2)), (39920.24, 114521.07))
# bulky waste: the county sends it to one place at one price, and the bills match that price to the cent
_cp = {'21': 91.65, '22': 83.73, '23': 79.28, '24': 80.63, '25': 82.08, '26': 93.08}; rows = []
for d, po, a in q("select meeting_date,po_number,amount from payments where upper(vendor) like 'ADVANCED ENTERPRISES%' order by po_number"):
    t = round(a / _cp[po[:2]], 2); rows.append((d, po, f'{a:.2f}', _cp[po[:2]], f'{t:.2f}', 'exact' if abs(round(t * _cp[po[:2]], 2) - a) < .0101 else 'not exact: two months, a fee or an adjustment'))
save('bulky_waste_bills.csv', ['bill_list_date', 'order', 'bill', 'county_price_per_ton', 'tons', 'match'], rows)
check('bulky waste: bills, exact, dollars', (len(rows), sum(r[5] == 'exact' for r in rows), round(sum(float(r[2]) for r in rows), 2)), (68, 52, 725905.39))
# Nutley's own bid limits by date
_bl = _rd30('bid_limits.csv'); check('bid limits: Nutley votes', [(r['date'], r['limit']) for r in _bl if r['kind'].startswith('Nutley')], [('2009-12-01', '17500'), ('2017-11-08', '30000'), ('2025-10-07', '53000')])
quote('2017-11-08_minutes_Minutes_971b6e.pdf', 3, 'increasing the bidding threshold from'); quote('2017-11-08_minutes_Minutes_971b6e.pdf', 23, 'evaluate this at the first of the year')
found('2009-12-01_minutes', 5, 'No. 307-09'); found('2025-09-16_resolution', 4, 'due to a recent retirement of the Township of Nutley Qualified Purchasing Agent, a vacancy exists'); found('2025-09-16_minutes', 34, 'substantial savings to the Township, over $100,000')
for w in ('Campbell Foundry', 'National Fuel', 'East Coast Emergency Ltg'): found('2015-12-01_minutes', 64, w)
found('2015-12-01_minutes', 65, 'Van Dines')
# 285 Nutley Avenue
found('2022-04-21_other_board', 2, 'against subdivision and demolition of that historic house'); found('2022-05-04_planning', 7, 'Mr. Smith -No'); found('2022-05-04_planning', 7, 'Commissioner Scarpelli - Yes')
found('2022-07-19_resolution', 4, 'due to the negligence, actions and/or inactions of 285 Nutley Avenue'); found('2022-07-19_resolution', 4, 'Nutley agrees to assume the entire cost of defense'); found('2023-10-19_other_board', 2, 'demolished in 2022')
check('nothing in the May 4, 2022 hearing about the historic committee', [p for p in range(4, 8) for f in FILES if f.startswith('2022-05-04_planning_board_Planning_Board_minutes') and re.search(r'historic (preservation )?(commit|commis)|NHPC', page(f, p), re.I)], [])
check('RES 202-22', [(c, v) for c, v in q("select distinct commissioner,vote from votes where meeting_date='2022-07-19' and measure_id='RES 202-22' order by 1") if v != 'AYE'], [])
found('2022-07-19_resolution', 4, 'sole discretion as to the selection of legal counsel'); found('2022-07-19_resolution', 4, 'Nutley agrees to fully satisfy any such judgment')
# the Zoning Board's lawyer: the copy read aloud and the signed copy name different cases
found('2025-01-07_resolution', 12, 'Docket No. ESX-L-002816-23'); found('2025-02-04_resolution', 12, 'Docket No. ESX-L-6537-21'); found('2025-02-04_resolution', 14, '$2,500 for 4-01-012-205 and $11,250 for 5-01-012-205')
found('2025-01-07_resolution', 12, '15,000')
check('Gaccione Pomaco paid', (q("select count(*) from payments where upper(vendor) like '%GACCIONE%'")[0][0], paid("upper(vendor) like '%GACCIONE%'")), (18, 24709.50))
_bg = "upper(vendor) like 'THE BANKER%GROUP%'"; check('Banker Group paid', (q(f'select count(*) from payments where {_bg}')[0][0], paid(_bg)), (16, 178885.0))
# DeFeo: the Township's garbage adviser also works for the county authority that sets the dump price
found('2020-06-04_resolution', 22, 'Wayne DeFeo'); found('2023-11-21_agenda', 4, 'not to exceed $30,000.00'); found('2015-09-01_minutes', 56, 'He may attend those meetings in a different capacity, not on our behalf')
check('DeFeo: no recorded gifts', q("select count(*) from campaign_contributions where upper(contributor||' '||coalesce(employer,'')) like '%DEFEO%'")[0][0], 0)
found('2026-11-05_resolution', 56, 'POLICIES REGARDING BOARD OF COMMISSIONERS AGENDAS')

# ---------- thirty-first review: HOUSING_SEWER_AND_TRUST_FUNDS.md (YYYYYY) ----------
# the State's spending limit rebuilt for each year from the printed budgets: was the saved room ever used?
# year: starting amount, State's normal rate, new construction, spending under the limit, {year saved: amount listed}, limit sheet, page, page with the spending total
_CB = {
 2008: (30107177.00, 2.5, 187295.00, 31074616.95, {2007: 144570.07}, '_371d38', 9, 51),
 2009: (33482408.95, 2.5, 200169.87, 33971193.15, {2007: 117104.80, 2008: 301071.77}, '_7f0a15', 8, 49),
 2010: (33971193.15, 0.0, 138980.64, 34608580.70, {2008: 301071.77, 2009: 872685.98}, '_186d0b', 7, None),   # spending from the 2011 sheet
 2011: (35100822.16, 2.0, 150245.00, 37231492.00, {2009: 675351.28, 2010: 1188991.76}, '_dbd386', 7, 48),
 2012: (37231492.00, 2.5, 207326.83, 36983316.00, {2010: 585525.90, 2011: 526506.33}, '_e96bf7', 10, 52),
 2013: (36983316.00, 2.0, 120320.86, 37593956.00, {2011: 526506.33, 2012: 1742837.55}, '_f0ac57', 8, 52),
 2014: (37593956.00, 0.5, 112988.15, 38694063.00, {2012: 1742837.55, 2013: 804096.92}, '_36dd0a', 7, 37),
 2015: (38694063.00, 1.5, 166192.49, 38975532.00, {2013: 804096.92, 2014: 1127818.68}, '_7cea48', 7, 36),
 2016: (38975532.00, 0.0, 165189.17, 39910734.00, {2014: 1127818.68, 2015: 1239015.70}, '_b5229d', 7, 48),
 2017: (39910734.00, 0.5, 114776.68, 41128756.00, {2015: 1239015.70, 2016: 1364143.62}, '_90aa5f', 7, 35),
 2018: (41128756.00, 2.5, 202478.50, 41400629.00, {2016: 1364143.62, 2017: 1196136.66}, '_51638f', 7, None),  # spending from the 2019 sheet
 2019: (41400629.00, 2.5, 117996.19, 42214274.00, {2017: 1196136.66, 2018: 1369411.96}, '_9dffd7', 7, 35),
 2020: (42214274.00, 2.5, 124186.03, 43087811.00, {2018: 1369411.96, 2019: 753373.21}, '_128666', 6, 95),
 2021: (43087811.00, 1.0, 164336.36, 44212645.00, {2019: 753373.21, 2020: 728148.62}, '_ae07bc', 21, 110)}
_cbf = {y: next(f for f in FILES if f.startswith(f'undated_financial_{y}_') and f.endswith(v[5] + '.pdf')) for y, v in _CB.items()}
_dig = lambda s: re.sub(r'\D', '', s)
_byeye = {(2018, 1196136.66), (2019, 117996.19)}          # the scan misreads these two; read from the page image
for _y, (_b, _r, _newc, _h, _k, _s, _p, _t) in _CB.items():
    for _amt in [_b, _newc, *_k.values()]:
        if (_y, _amt) not in _byeye: check(f'{_y} limit sheet prints {_amt:,.2f}', _dig(f'{_amt:.2f}') in _dig(page(_cbf[_y], _p)), True)
    if _t: check(f'{_y} spending total', str(int(_h)) in _dig(page(_cbf[_y], _t)), True)
    if _y + 1 in _CB and _y not in (2008, 2010): check(f'{_y + 1} starts from {_y}', _CB[_y + 1][0], _h)
check('2019 new construction, from its own parts', round(9687700 * 1.218 / 100, 2), 117996.19)
check('2010 spending on the 2011 sheet', (round(47045050.70 - 12436470.00, 2), all(_dig(x) in _dig(page(_cbf[2011], 7)) for x in ('47045050.70', '12436470.00'))), (34608580.70, True))
rows = []; _fit = []
for _y, (_b, _r, _newc, _h, _k, _s, _p, _t) in _CB.items():
    _norm, _top = _b * (1 + _r / 100) + _newc, _b * 1.035 + _newc
    _over = max(0, _h - _norm); _o2, _o1 = _k.get(_y - 2, 0), _k.get(_y - 1, 0)
    _u2 = min(_over, _o2); _u1 = min(_over - _u2, _o1); _rest = _over - _u2 - _u1
    _own = _top - _h if _h < _norm else _b * (3.5 - _r) / 100 - _rest
    _nx = _CB.get(_y + 1, (0, 0, 0, 0, {}))[4]
    if _nx: _fit += [(_y, 'older', round(_o1 - _u1 - _nx[_y - 1], 2)), (_y, 'own', round(_own - _nx[_y], 2))]
    rows.append((_y, _r, f'{_b:.2f}', f'{_newc:.2f}', f'{_norm:.2f}', f'{_h:.2f}', f'{_h - _norm:.2f}', f'{_h - _top:.2f}', f'{_o2:.2f}' if _y - 2 in _k else '', f'{_o1:.2f}', f'{_u2 + _u1:.2f}',
                 f'{_o1 - _u1:.2f}', f'{_nx[_y - 1]:.2f}' if _nx else '', f'{_own:.2f}', f'{_nx[_y]:.2f}' if _nx else '', _cbf[_y], _p))
save('cap_bank_by_year.csv', ['year', 'states_normal_rate_percent', 'starting_amount', 'new_construction', 'normal_limit', 'spending_under_the_limit', 'over_or_under_normal_limit', 'over_or_under_3_5_percent_line',
     'room_saved_two_years_before', 'room_saved_last_year', 'saved_room_used_if_oldest_goes_first', 'last_years_room_left', 'last_years_room_left_as_next_sheet_prints_it', 'new_room_saved', 'new_room_saved_as_next_sheet_prints_it', 'sheet', 'sheet_page'], rows)
check('one rule against 26 printed balances', (len(_fit), sum(abs(x[2]) <= 1 for x in _fit), sorted(abs(x[2]) for x in _fit if abs(x[2]) > 1)), (26, 20, [6.0, 408.74, 700.0, 1185.36, 10584.0, 15767.5]))
_ov = {int(r[0]): float(r[6]) for r in rows}
check('years over the normal limit', {y: v for y, v in _ov.items() if v > 0}, {2008: 27465.53, 2010: 498406.91, 2011: 1278408.40, 2014: 799149.07, 2016: 770012.83, 2017: 903691.65, 2021: 529619.53})
check('five budgets, then six', (round(sum(_ov[y] for y in (2010, 2011, 2014, 2016, 2017)), 2), round(sum(_ov[y] for y in (2010, 2011, 2014, 2016, 2017, 2021)), 2)), (4249668.86, 4779288.39))
# the State's normal rate, in the words of each year's own ordinance (2015: State notice only; 2016: the ordinance says 1.0%, the State's notice 0%)
for f, p, w in (('2010-05-04_minutes', 64, 'said budget to 0.0% unless'), ('2011-06-07_minutes', 105, 'said budget up to 2.0% unless'), ('2012-04-03_minutes', 85, 'said budget up to 2.5% unless'),
                ('2013-04-25_minutes', 73, 'said budget up to 2.0% unless'), ('2014-05-06_minutes', 154, 'said budget up to .5% unless'), ('2016-05-17_ordinance_Ord_3337', 1, 'said budget up to 1.0% unless'),
                ('2017-04-18_ordinance_Ord_3355', 1, 'said budget up to .5% unless'), ('2018-04-17_ordinance_Ord_3382', 1, 'said budget up to 2.5% unless'), ('2019-05-07_ordinance_Ord_3418', 1, 'said budget up to 2.5% unless'),
                ('2020-06-04_ordinance_Ord_3443', 1, 'said budget up to 2.5% unless'), ('2021-05-04_ordinance_BOC_Ord_3469', 1, 'said budget up to 1.0% unless')): found(f, p, w)
check("2016 at the ordinance's own 1.0%", round(39910734.00 - (38975532.00 * 1.01 + 165189.17), 2), 380257.51)
check('the whole 2014 allowance was carried forward', (round(37593956.00 * .03, 2), round(1127818.68 - 328669.61, 2)), (1127818.68, 799149.07))
# room that shrank before it could expire: printed on two sheets
check('printed falls', (round(144570.07 - 117104.80, 2), round(872685.98 - 675351.28, 2), round(1188991.76 - 585525.90, 2)), (27465.27, 197334.70, 603465.86))
check('2010 and 2011: the older room plus the printed fall against the overage', (round(301071.77 + 197334.70 - _ov[2010], 2), round(675351.28 + 603465.86 - _ov[2011], 2)), (-0.44, 408.74))
# kinder readings: a flat 2.5% limit, and the full 3.5%
check('over a flat 2.5% line', {y: round(v[3] - (v[0] * 1.025 + v[2]), 2) for y, v in _CB.items() if y >= 2010 and v[3] > v[0] * 1.025 + v[2]}, {2011: 1102904.29, 2014: 47269.95, 2017: 105476.97})
check('over the 3.5% line', {int(r[0]): float(r[7]) for r in rows if float(r[7]) > 0}, {2011: 751896.06})
# what the budget on the table already showed when three of the statements were made
for _y, _s, _p, _amt in ((2014, '_c529f7', 37, '38,558,980.00'), (2016, '_f04d45', 35, '39,910,734.00'), (2017, '_4cebc6', 35, '41,128,756.00')):
    quote(next(f for f in FILES if f.startswith(f'undated_financial_{_y}_Introduced') and f.endswith(_s + '.pdf')), _p, _amt)
check('introduced 2014 budget over the normal limit', round(38558980.00 - (37593956.00 * 1.005 + 112988.15), 2), 664066.07)
# what residents were told
_say = [
 ('2010-04-06', '_minutes', 14, "we're below the cap limit as per the calculation this year", 'Over the normal limit by $498,406.91, though under 3.5%'),
 ('2011-06-07', '_minutes', 12, 'We did not do that this year', 'Over the normal limit by $1,278,408.40 and past even 3.5% by $751,896.06'),
 ('2014-05-06', '_minutes', 51, "we didn't use it this year", 'Over the normal limit by $799,149.07'),
 ('2014-05-06', '_minutes', 54, "Historically, we've never used a cap", 'Room saved in 2009 and 2010 had already shrunk before it expired'),
 ('2015-04-21', '_minutes', 8, 'Historically, though, we have not had a need to do that', 'Used in 2010, 2011 and 2014'),
 ('2016-05-17', '_minutes', 9, 'We did not have to do that this year', 'Over the normal limit by $770,012.83, though under 3.5%'),
 ('2017-03-21', '_minutes', 7, "We've stayed within the cap", 'Over the normal limit by $903,691.65'),
 ('2017-04-18', '_minutes', 18, 'Fortunately, we have never had the need to use it', 'Used in 2010, 2011, 2014 and 2016, and in the budget then on the table'),
 ('2018-04-17', '_minutes', 29, 'We have not had a need to use it', 'Used in five earlier budgets'),
 ('2019-04-02', '_minutes', 7, "But we've never used it", 'Used in five earlier budgets'),
 ('2019-05-07', '_minutes', 23, 'We have never had to use it', 'Used in five earlier budgets'),
 ('2020-05-05', '_minutes', 10, "We've never had a need to do that", 'Used in five earlier budgets'),
 ('2020-06-04', '_minutes', 25, 'We have never had that event, including Sandy', 'Used in five earlier budgets'),
 ('2021-05-04', '_minutes', 16, "we've never had to use the cap banks", 'Used in five earlier budgets, and probably in the 2021 one'),
 ('2025-05-06', '_minutes', 32, "that's the first time", 'Used in five earlier budgets since 2010; the sentence ends on p.33, "in 20-something years"')]
rows = [(d, found(d + k, p, w), p, 'Evans', w, s) for d, k, p, w, s in _say]
save('cap_bank_statements.csv', ['meeting_date', 'file', 'page', 'speaker', 'words', 'what_the_budget_sheets_show'], rows)
found('2025-05-06_minutes', 33, 'in 20-something years that we'); found('2014-05-06_minutes', 51, 'Two and a half percent, and this would allow us to increase to three and a half percent')
found('2017-03-21_minutes', 6, '15 dropped off'); found('2017-03-21_minutes', 6, 'a half a percent'); found('2016-05-17_minutes', 12, 'About 900 grand'); found('2016-05-17_minutes', 9, '1.93 percent')
check('nights it was called never needed or never used', len({r[0] for r in rows if '2014' <= r[0][:4] <= '2021' and r[0] != '2016-05-17'}), 10)

# ---------- thirty-first review: PAY_ORDINANCES.md (ZZZZZZ, AAAAAAA, BBBBBBB) ----------
# the non-union pay ordinances: dates, votes, the commissioners' own ceiling, longevity and the petition right
_PO = [  # ordinance, file, effective, introduced, adopted, vote, department directors' ceiling, page with the longevity section
 ('3342', '2016-10-18_ordinance_Ord_3342_Adopt_44e1c2.pdf', '2016-10-18', '2016-10-04', '2016-10-18', '3-0, Petracco and Tucci absent', 2250, 8),
 ('3385', '2018-06-19_ordinance_Ord_3385_Adopt_bc7fc8.pdf', '2017-01-01', '2018-05-15', '2018-06-19', '4-0, Tucci absent', 2250, 8),
 ('3393', '2018-10-02_ordinance_Ord_3393_Adopt_b7e5ea.pdf', '2017-01-01', '2018-09-04', '2018-10-02', '4-0, Rogers absent', '', 2),
 ('3431', '2020-01-02_ordinance_Ord_3431_Adopt_9f13ae.pdf', '2018-01-01', '2019-11-18', '2020-01-02', '4-0, Rogers absent', 2250, 8),
 ('3468', '2021-04-06_ordinance_BOC_Ord_3468_Adopt_b33377.pdf', '2020-01-01', '2021-03-16', '2021-04-06', '5-0', 2250, 8),
 ('3485', '2022-02-01_ordinance_BOC_Ord_3485_Adopt_edf55e.pdf', '2022-01-01', '2022-01-04', '2022-02-01', '5-0', 2250, 8),
 ('3505', '2023-01-03_ordinance_BOC_Ord_3505_Adopt_d7f613.pdf', '2023-01-01', '2022-12-06', '2023-01-03', '5-0', 6250, 7),
 ('3526', '2023-09-05_ordinance_BOC_Ord_3526_Adopt_2268f0.pdf', '2023-01-01', '2023-08-15', '2023-09-05', '5-0', 2250, None),
 ('3561', '2024-09-17_ordinance_BOC_Ord_3561_Adopt_f853fa.pdf', '2024-01-01', '2024-08-20', '2024-09-17', '4-0, Petracco absent', 2250, 7),
 ('3597', '2025-08-19_ordinance_BOC_Ord_3597_-_Adopt_8c543a.pdf', '2025-01-01', '2025-07-15', '2025-08-19', '3-0, Kelly abstaining, Petracco absent', 2250, 7),
 ('3620', '2026-08-18_ordinance_BOC_Ord_3620_-_Adopt_5697ec.pdf', '2026-01-01', '2026-08-04', '2026-08-18', '3-0, Petracco and Tucci absent', 2250, 7),
 ('3629', 'undated_public_notice_Public_Notices_Ordinance_3629_Adoption_54d3e4.pdf', '2026-01-01', '2026-12-01', '2026-12-15', '5-0', 2250, 6)]
_long = lambda d: dt.date.fromisoformat(d).strftime('%B %-d, %Y').upper()
rows = []
for _num, _f, _e, _i, _adp, _v, _c, _p in _PO:
    _al = ' '.join(flat(t) for t, in q('select text from pages where source_file=? order by page_number', _f))
    check(f'ORD {_num} dates', (f'INTRODUCED ON: {_long(_i)}' in _al, f'PUBLIC HEARING: {_long(_adp)}' in _al, f'EFFECTIVE {_long(_e)}' in _al.upper()), (True, True, True))
    check(f'ORD {_num} says 20 days and nothing about a petition', ('twenty (20) days after final passage' in _al, re.search('petition|referendum', _al, re.I)), (True, None))
    _d = {int(x.replace(',', '')) for x in re.findall(r'\$ ?(2,?250|6,?250)', _al)}
    if _c: check(f"ORD {_num} directors' ceiling", max(_d), _c)
    _w = '' if not _p else next((w for w in ('will include longevity as set forth in', 'will remain as stated in Ordinance No. 2830', 'is eliminated as of May 1, 2012') if w in page(_f, _p)), 'NOT FOUND')
    if not _p: check(f'ORD {_num} drops the section', 'ongevity' in _al, False)
    _vt = q("select commissioner,vote from votes where measure_id=? and meeting_date=? and action='adoption'", 'ORD ' + _num, _adp)
    check(f'ORD {_num} vote', sum(v == 'AYE' for _, v in set(_vt)), int(_v[0]))
    rows.append((_num, _e, _i, _adp, (dt.date.fromisoformat(_adp) - dt.date.fromisoformat(_e)).days, _v, 2250 if _c else '', _c, _w or 'no section on longevity', 'no', _f, _p or ''))
save('pay_ordinances.csv', ['ordinance', 'in_force_from', 'introduced', 'adopted', 'days_late', 'vote', 'directors_minimum', 'directors_ceiling', 'what_it_says_about_longevity', 'mentions_the_petition_right', 'file', 'longevity_page'], rows)
check('days between the start date and the vote', {r[0]: r[4] for r in rows if r[4] > 200}, {'3385': 534, '3393': 639, '3431': 731, '3468': 461, '3526': 247, '3561': 260, '3597': 230, '3620': 229, '3629': 348})
# the ceilings, by department and job title (read by hand; every number is checked against its page)
_PC = list(csv.DictReader(open(os.path.join(HERE, 'data', 'pay_ceilings_by_job.csv')))); _pf = {n: f for n, f, *_ in _PO}
# the four jobs also listed in pay_ceilings.csv (sixteenth review) must show the same ceilings
_o4 = {(r['adopted'], r['title']): float(r['maximum']) for r in csv.DictReader(open(os.path.join(HERE, 'data', 'pay_ceilings.csv')))}
_pcj = {r['job_title']: r for r in _PC}
check('two pay tables agree', [(d, t) for (d, t), m in _o4.items() for c in [{'2025-08-19': 'ceiling_aug_2025_ord_3597', '2026-08-18': 'ceiling_aug_2026_ord_3620'}.get(d)] if c and float(_pcj[t][c] or 0) != m], [])
_pf['3629'] = next(f for f in FILES if f.startswith('2026-12-01_ordinance') and '3629' in f)
for r in _PC:
    for _num, _k, _p in (('3342', 'ceiling_2016_ord_3342', 'page_2016'), ('3597', 'ceiling_aug_2025_ord_3597', 'page_aug_2025'), ('3620', 'ceiling_aug_2026_ord_3620', 'page_aug_2026'), ('3629', 'ceiling_dec_2026_ord_3629', 'page_dec_2026'), ('3629', 'minimum_dec_2026_ord_3629', 'page_dec_2026')):
        if r[_k] and r[_k] not in _dig(page(_pf[_num], int(r[_p]))): bad.append(f"pay ceiling {r['department']} {r['job_title']} {_k} {r[_k]}")
_g = lambda k: [float(r[k]) for r in _PC if r[k] != '']
_med = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else round((sorted(v)[len(v) // 2 - 1] + sorted(v)[len(v) // 2]) / 2, 1)
_up, _yr = _g('rise_2016_to_dec_2026_percent'), _g('rise_aug_2025_to_dec_2026_percent')
_infl = round((365.629 / 264.738 - 1) * 100, 1)          # New York area prices, October 2016 to November 2026 (Bureau of Labor Statistics)
check('yearly pay ceilings', (len(_PC), len(_up), _med(_up), sum(x == 0 for x in _up), sum(x > _infl for x in _up), _infl), (117, 59, 35.3, 4, 28, 38.1))
check('changes since August 2025', (len(_yr), sum(x > 0 for x in _yr), sum(x < 0 for x in _yr), sum(x == 0 for x in _yr)), (110, 43, 3, 64))
_pj = {r['job_title']: float(r['rise_2016_to_dec_2026_percent']) for r in _PC if r['department'] == 'Police Department' and r['rise_2016_to_dec_2026_percent']}
check('police civilian jobs', (len(_pj), sorted(_pj.values())), (6, [27.3, 59.1, 64.1, 64.7, 77.1, 86.6]))
# January 2023: the commissioners' own ceiling as department directors
_o5 = _pf['3505']
check('five lines at $6,250', len(re.findall(r'6,?250', ' '.join(page(_o5, p) for p in range(1, 8)))), 5)
packet('2022-12-06_ordinance', 2, '$6,250'); found('2022-12-06_agenda', 2, '3505')
found('2023-01-03_minutes', 10, 'Anybody like to be heard on Ordinance Number 3505? Seeing none'); found('2023-08-15_minutes', 8, '3526'); found('2023-09-05_minutes', 12, '3526')
check('nobody mentions the pay of directors that night', [p for p in range(1, 40) if re.search(r'6,?250|director.{0,40}(salary|pay\b)', page(found('2023-01-03_minutes', 10, '3505'), p), re.I)], [])
_b24 = next(f for f in FILES if f.startswith('undated_financial_2024_Adopted_Municipal_Budget_c1bd9d'))
for _p, _w in ((43, '20-101 1 2,250.00 2,500.00 2,500.00 2,250.00'), (45, '20-110 1 2,250.00 2,250.00 2,250.00 2,250.00'), (47, '20-110 1 2,250.00 2,250.00 2,250.00 2,250.00'), (49, '20-102 1 2,250.00 2,250.00 2,250.00 2,163.50'), (51, '20-103 1 2,250.00 2,250.00 2,250.00 2,250.00')): quote(_b24, _p, _w)
packet('undated_financial_2024_Adopted_User_Friendly', 8, '$11,700.00'); packet('undated_financial_2025_Adopted_User_Friendly', 9, '$11,700.00'); packet('undated_financial_2026_Adopted_User_Friendly', 9, '$11,750.00')
# longevity for non-union staff, told three ways
_L = [
 ('2011-06-07', '2011-06-07_minutes', 124, 'Longevity will be eliminated for all new employees', 'RES 134-11, passed 5-0', 'New hires only'),
 ('2012-03-06', '2012-03-06_minutes', 59, 'Ordinance No. 3195', 'ORD 3195, the 2012 non-union pay ordinance', 'Says nothing'),
 ('2012-07-03', '2012-07-03_minutes', 65, 'Ordinance No. 3211', 'ORD 3211, which changed it two months after May 1, 2012', 'Says nothing'),
 ('2012-09-18', '2012-09-18_minutes', 50, 'longevity awards, bonuses or payments for non-union employees', "State checklist: has the town adopted a policy eliminating longevity for non-union staff? Answer: Yes", 'Eliminated'),
 ('2013-11-07', '2013-11-07_minutes', 99, 'longevity awards, bonuses or payments', 'The same State question a year later. Answer: Yes', 'Eliminated'),
 ('2013-11-19', '2013-11-19_minutes', 70, 'hired after June 7, 2011, as set forth in the Township of Nutley Collective Bargaining Agreement, Teamsters Local 97', 'ORD 3254, 3255 and 3256, the union pay ordinances passed that night', 'Included, except for new hires'),
 ('2013-11-19', '2013-11-19_minutes', 62, 'all total salaries per annum will include longevity', 'ORD 3252, the 2013 non-union pay ordinance, passed 4-0', 'Included'),
 ('2013-11-19', '2013-11-19_minutes', 68, 'all total salaries per annum will include longevity', 'ORD 3253, the 2014 non-union pay ordinance, passed 4-0', 'Included'),
 ('2014-12-16', '2014-11-06_minutes', 151, 'all total salaries per annum will include longevity', 'ORD 3301, the 2015 non-union pay ordinance, passed 5-0 (page from its introduction)', 'Included'),
 ('2016-10-18', '2016-10-18_ordinance', 8, 'all total salaries per annum will include longevity', 'ORD 3342, passed 3-0', 'Included'),
 ('2018-06-19', '2018-06-19_ordinance', 8, 'is eliminated as of May 1, 2012', 'ORD 3385, passed 4-0', 'Eliminated for all, back to 2012'),
 ('2018-06-19', '2018-06-19_minutes', 18, "am I to understand that we don't pay longevity any more", 'A resident asks at the hearing. Evans: "That\'s correct."', 'No longer paid'),
 ('2018-06-19', '2018-06-19_minutes', 33, 'due to a longevity raise', 'Scarpelli, that same night, on why two employees went up', 'Still paid'),
 ('2018-06-19', '2018-06-19_minutes', 35, 'this Board of Commissioners eliminated longevity for all new hires', 'Scarpelli, that same night', 'New hires only'),
 ('2018-09-04', '2018-09-04_minutes', 59, 'reinstated longevity for certain employees', 'Tucci, on what ORD 3385 had done', 'The reverse of its text'),
 ('2018-10-02', '2018-10-02_ordinance', 2, 'eliminating longevity for any employee hired after 3-22-04', 'ORD 3393, passed 4-0, repeals the June section', 'Allowed again for staff hired by March 22, 2004'),
 ('2018-10-02', '2018-10-02_minutes', 41, 'It\'s Section 4 which relates to some previously adopted ordinances', "Tucci's whole description of that change at its public hearing", 'Not explained'),
 ('2019-05-07', '2019-05-07_minutes', 59, 'there are people here that actually still get longevity', 'Evans', 'Still paid'),
 ('2020-01-02', '2020-01-02_ordinance', 8, 'is eliminated as of May 1, 2012', 'ORD 3431, passed 4-0, in force from January 1, 2018', 'Eliminated for all, back to 2012')]
save('longevity_timeline.csv', ['date', 'file', 'page', 'words', 'what_it_is', 'what_it_says_about_longevity'], [(d, found(f, p, w), p, w, x, y) for d, f, p, w, x, y in _L])
found('2018-06-19_minutes', 18, "That's correct"); found('2018-10-02_minutes', 41, 'lowers the salaries'); found('2018-10-02_minutes', 41, 'Seeing none')
_may = {m: flat(t) for m, t in q("select measure_id,description from agenda_items where meeting_date='2012-05-01' and measure_id like 'ORD%'")}
check('ordinances on the May 1, 2012 agenda; the one on pay covers union communications operators', (sorted(_may), [m for m, t in _may.items() if re.search('salar|longevity', t, re.I)], 'Communications Ope' in _may['ORD 3199']), (['ORD 3199', 'ORD 3200', 'ORD 3201', 'ORD 3209', 'ORD 3210'], ['ORD 3199'], True))
_m12, _j12 = (next(f for f in FILES if f.startswith(x)) for x in ('2012-03-06_minutes', '2012-07-03_minutes'))
check('the two 2012 non-union pay ordinances never mention longevity', [(f[:10], p) for f, ps in ((_m12, range(59, 67)), (_j12, range(65, 68))) for p in ps if 'longev' in page(f, p).lower()], [])
packet('2012-03-06_agenda', 2, '(Non-Union)')
found('2018-06-19_minutes', 18, "COMMISSIONER EVANS: That's correct."); found('2018-06-19_minutes', 35, "they've kept that benefit")
found('2012-09-18_minutes', 51, '45 Score (Yes+ N/A + Prospective)'); found('2013-11-07_minutes', 101, 'N/A + Prospective) 48')
# the same night in 2013: three Teamsters ordinances exclude new hires, the two non-union ones don't
_n13 = next(f for f in FILES if f.startswith('2013-11-19_minutes'))
check('who is excluded', [(p, 'Teamsters Local 97' in page(_n13, p), 'Non-Union Employees' in page(_n13, p), 'except for' in page(_n13, p) and 'hired after June 7, 2011' in page(_n13, p)) for p in (62, 68, 70, 72, 74)],
      [(62, False, True, False), (68, False, True, False), (70, True, False, True), (72, True, False, True), (74, True, False, True)])
# signatures a petition would need, from the State's count of 23,584 registered voters in November 2026
check('five and ten percent of voters', (-(-23584 * 5 // 100), -(-23584 * 10 // 100)), (1180, 2359))
check('the pay law', ('petition signed by voters of such municipality, equal in number to at least 5%' in law('N.J.S.A. 40A:9-165'), 'managerial, executive or confidential employee' in law('N.J.S.A. 40A:9-165')), (True, True))
# the commissioners' office lines since the public relations contract was split five ways
_OF = {'Public Affairs': ('20-101', 43, 35, 29), 'Revenue and Finance': ('20-110', 45, 37, 31), 'Public Safety': ('20-110', 47, 39, 33), 'Public Works': ('20-102', 49, 41, 35), 'Parks and Public Property': ('20-103', 51, 43, 37)}
_b25 = next(f for f in FILES if f.startswith('undated_financial_2025_Adopted_Municipal_Budget_b4cf49')); _b26 = next(f for f in FILES if f.startswith('undated_financial_2026_Adopted_Municipal_Budget_7efcce'))
rows = []
for _o, (_code, *_ps) in _OF.items():
    _r = [_o]
    for _y, _f, _p in zip((2023, 2024, 2025), (_b24, _b25, _b26), _ps):
        _T = page(_f, _p); _T = _T[_T.index('Director of'):]
        m = re.search(r'Other Expenses ' + _code + r' 2 ([\d,.]+) ([\d,.]+) ([\d,.]+) ([\d,.]+)', _T); _r += [m[2].replace(',', ''), m[4].replace(',', '')]
    rows.append((*_r, _ps[0], _ps[1], _ps[2]))
save('commissioner_office_lines.csv', ['office', 'budgeted_2023', 'spent_2023', 'budgeted_2024', 'spent_2024', 'budgeted_2025', 'spent_2025', 'page_in_2024_budget', 'page_in_2025_budget', 'page_in_2026_budget'], rows)
check('spent by the five offices', [round(sum(float(r[k]) for r in rows), 2) for k in (2, 4, 6)], [16073.08, 80047.48, 89451.91])

# where the public relations cost is charged: five ways in 2022, Finance alone for a year, five ways again
_g = q("select meeting_date,amount,public_affairs,revenue_finance,public_safety,public_works,parks_property from payments where replace(upper(vendor),' ','') like '%GRECO%PUBLISH%' order by 1")
check('public relations payments', (len(_g), round(sum(r[1] for r in _g), 2)), (57, 379250.0))
_go = [r[0] for r in _g if len({float(x or 0) for x in r[2:]}) > 1]
check('charged to Finance alone', (_go[0], _go[-1], len(_go), all(float(r[3] or 0) == r[1] for r in _g if r[0] in _go)), ('2023-03-07', '2024-02-20', 12, True))

# ---------- thirty-second review: WHAT_WAS_WITHHELD.md (CCCCCCC to MMMMMMM) ----------
# 1. closed sessions since 2009: the subject each notice gives, read from the minutes and the signed forms by one method
_SUB32 = re.compile(r'(?:move[sd]?\s+into|proceed to|go(?:ing)? into|into) (?:a |an )?(?:closed|executive)[^.]{0,30}sess\w*,?(?: in order)?(?: to)?(?: for)?(?: the purpose of)?(?: discuss\w*)?:?(?=(.{0,420}))', re.I)
_END32 = re.compile(r'BE IT FURTHER|FURTHER RESOLVED|BE IT RESOLVED|COMMISSIONER|MAYOR|MADAM|THE CLERK|DEPUTY|MR\. |MS\. |WHEREAS|adversely', re.I)
_KIND32 = {'litigation': 'litigat', 'contract_talks': 'negotiat|contract', 'personnel': 'personnel', 'legal_advice': 'legal|attorney', 'property': r'propert|acquisition|real estate', 'budget': 'budget', 'safety': 'safety|security'}
_nights32, _stock32 = {}, set()
for f, p, t in q("""select source_file,page_number,text from pages where source_file GLOB '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]_*' and source_file>='2009' and source_file not like '%lanning%'
        and source_file not like '%oning%' and source_file not like '%_agenda_%' and (lower(text) like '%closed%sess%' or lower(text) like '%executive%sess%') order by 1,2"""):
    _T = flat(t); _U = _T + ' ' + page(f, p + 1)[:1500]
    for m in _SUB32.finditer(_U):
        if m.start() > len(_T): break
        s = _END32.split(m.group(1))[0].strip(' .,;:')[:300]
        if re.search('|'.join(_KIND32.values()), s, re.I): _nights32.setdefault(f[:10], []).append((f, p, s))
    if re.search(r'adversely\s+affect', _U, re.I): _stock32.add(f[:10])
_NAMED32 = {   # nights whose notice names a company, a case, a site or an ordinance (read by eye; the words are checked)
    '2015-07-07': ('2015-07-07_minutes', 16, 'legal advice regarding Hoffman LaRoche', 'the Roche site and affordable housing'), '2015-09-15': ('2015-09-15_minutes', 74, 'Ongoing Litigation with Hoffman La Roche', 'the Roche lawsuit'),
    '2015-09-23': ('2015-09-23_minutes', 20, 'Ongoing Litigation with Hoffman La Roche', 'the Roche lawsuit'), '2017-03-07': ('2017-03-07_resolution', 4, 'Contract Negotiations - Prism', 'Prism, affordable housing and a cell tower'),
    '2017-08-15': ('2017-08-15_resolution', 13, 'Potential Litigation - COAH', 'the affordable housing case'), '2018-07-03': ('2018-07-03_minutes', 5, 'Phase IIA Redevelopment Plan of the Roche site', 'a plan for the Roche site'),
    '2019-03-05': ('2019-03-05_resolution', 13, 'Redevelopment of the Ciccolini Property', 'the Ciccolini property'), '2020-02-18': ('2020-02-18_resolution', 17, 'Diamond Springs', 'the Diamond Spring lawsuit'),
    '2022-02-01': ('2022-02-01_minutes', 52, 'contract negotiations for the Ciccolini Property and 2022 Municipal Budget', 'the Ciccolini property and the 2022 budget'), '2022-11-01': ('2022-11-01_resolution', 52, 'Legal Advice on Ordinance No. 3501', 'Ordinance 3501')}
for d, (pre, p, w, _) in _NAMED32.items(): packet(pre, p, w)
_yn32 = lambda x: 'yes' if x else 'no'
rows = []
for d, L in sorted(_nights32.items()):
    s = ' | '.join(x[2] for x in L)
    rows.append((d, *(_yn32(re.search(k, s, re.I)) for k in _KIND32.values()), _yn32(d in _NAMED32), _NAMED32.get(d, ('',) * 4)[3], _yn32(d in _stock32), L[0][0], L[0][1]))
save('closed_session_subjects.csv', ['night', *_KIND32, 'names_what_it_was_about', 'what_it_names', 'stock_sentence_on_release', 'file', 'page'], rows)
check('closed nights with a stated subject since 2009', (len(rows), min(_nights32), max(_nights32), len(_NAMED32), sum(d in _stock32 for d in _nights32), set(_NAMED32) <= set(_nights32)), (298, '2009-05-05', '2026-10-20', 10, 297, True))
check('closed nights naming the budget', sorted(d for d, L in _nights32.items() if re.search('budget', ' '.join(x[2] for x in L), re.I)), ['2019-09-17', '2021-02-02', '2021-03-16', '2021-06-15', '2022-02-01'])
_kel = sorted(d for d in _nights32 if '2020-05-19' <= d <= '2022-11-01')
check('closed nights from Kelly joining to November 1, 2022', (len(_kel), [d for d in _kel if d in _NAMED32], [d for d in _kel if re.search(_KIND32['property'], ' '.join(x[2] for x in _nights32[d]), re.I)]), (49, ['2022-02-01', '2022-11-01'], ['2022-02-01']))

# 2. closed minutes approved years late (GGGGGGG)
_LATE32 = [  # sessions held in, oldest night listed, nights listed, what happened, date, file, page, words
    ('January to June 2008', '2008-01-02', 6, 'listed on the agenda; no minutes of that night are on file', '2008-12-02', '2008-12-02_agenda', 1, 'January 2, 2008'),
    ('July to October 2008', '2008-07-01', 5, 'listed on the agenda; no minutes of that night are on file', '2008-12-16', '2008-12-16_agenda', 1, 'July 1, 2008'),
    ('2012', '2012-01-20', 18, 'approved 5-0', '2014-04-15', '2014-04-15_minutes', 3, 'January 20th, January 25th, February 7th'),
    ('2013', '2013-01-15', 18, 'approved 5-0', '2014-04-15', '2014-04-15_minutes', 4, 'January 15th, February 19th, March 5th'),
    ('2011', '2011-02-01', 7, 'approved 5-0', '2014-08-05', '2014-08-05_agenda', 1, '2/1/11, 4/7/11, 8/16/11'),
    ('2014, to May', '2014-02-04', 7, 'approved 5-0', '2014-08-05', '2014-08-05_agenda', 1, '2/4/14, 2/18/14, 3/4/14'),
    ('2005', '2005-01-18', '', 'approved on two yes votes (Tucci and Evans, each excepting some nights); three abstained', '2014-10-07', '2014-10-07_minutes', 41, 'January 18th, March 14th, May 3rd, and August 2nd'),
    ('2007', '2007-02-07', '', 'approved on two yes votes (Tucci and Evans); three abstained', '2014-10-07', '2014-10-07_minutes', 43, 'February 7th and August 20th'),
    ('2008', '2008-03-04', '', 'approved on three yes votes; two abstained', '2014-10-07', '2014-10-07_minutes', 44, 'March 4th and March 18th'),
    ('2009', '2009-01-06', '', 'approved on four yes votes; one abstained', '2014-10-07', '2014-10-07_minutes', 44, 'with the exception of January 6th'),
    ('2010', '2010-01-26', '', 'approved on four yes votes; one abstained', '2014-10-07', '2014-10-07_minutes', 45, 'January 26th, August 17th, and November 9th')]
rows = []
for a, old, n, w, d, pre, p, words in _LATE32:
    rows.append((a, old, n, w, d, (dt.date.fromisoformat(d) - dt.date.fromisoformat(old)).days, found(pre, p, words), p))
save('closed_minutes_approved_late.csv', ['sessions_held', 'oldest_night_named', 'nights_listed', 'what_happened', 'date', 'days_after_the_oldest_night', 'file', 'page'], rows)
check('days late', [r[5] for r in rows], [335, 168, 816, 455, 1281, 182, 3549, 2799, 2408, 2100, 1715])
check('2005 minutes in years', round(3549 / 365.25, 1), 9.7)
packet('2008-01-02_minutes', 12, 'within the next thirty days'); packet('2014-10-07_minutes', 41, 'clean up some of the things that had not been done in the past'); packet('2014-10-07_minutes', 42, 'A simple majority of those not abstaining is enough')
packet('2014-10-07_agenda', 1, 'Executive Session Minutes 2005, 2007, 2008, 2009 & 2010'); check('minutes on file for December 2008', [f for f in FILES if f.startswith('2008-12') and 'minutes' in f and 'other_board' not in f], [])

# 3. the $1 million settlement (CCCCCCC): the money in seven audits, and no vote among the resolution numbers
_SET32 = {2019: (300000, 300000, 0), 2020: (250000, 440000, 110000), 2021: (250000, 580000, 110000), 2022: (200000, 670000, 110000), 2023: (0, 560000, 110000), 2024: (0, 450000, 110000), 2025: (0, 340000, 110000)}
_bal = 0
for y, (got, end, used) in _SET32.items():
    if got: in_audit(y, 'Litigation Settlement', got)
    in_audit(y, 'Litigation Settlement', end)
    if used: in_audit(y, 'Reserve for Litigation Settlement', used)
    _bal += got - used; check(f'settlement balance {y}', _bal, end)
save('settlement_money.csv', ['year', 'received', 'used_in_the_budget', 'left_at_year_end'], [(y, a, c, b) for y, (a, b, c) in _SET32.items()])
check('settlement totals', (sum(v[0] for v in _SET32.values()), sum(v[2] for v in _SET32.values()), round(700000 / 18, 2)), (1000000, 660000, 38888.89))
_num32 = set()
for t, in q("select text from pages where source_file>='2018-12-01' and source_file<'2019-12-31' and (source_file like '%_agenda_%' or source_file like '%_resolution_%') and source_file not like '%lanning%' and source_file not like '%oning%'"):
    _num32 |= {(m.group(2), int(m.group(1))) for m in re.finditer(r'\b0*(\d{1,3}) ?- ?(18|19)\b', flat(t))}
check('every number from December 18, 2018 to March 2019 is on file', [f'{n}-{y}' for y, a, b in (('18', 307, 336), ('19', 1, 98)) for n in range(a, b + 1) if (y, n) not in _num32], [])
check('items about a settlement, June 19, 2018 to the end of 2019', sorted({(d, m) for d, m in q("select meeting_date,measure_id from agenda_items where meeting_date between '2018-06-19' and '2019-12-31' and lower(description) like '%settle%'")}),
      [('2018-10-16', 'RES 238-18'), ('2019-03-05', 'RES 69-19'), ('2019-12-03', 'RES 324-19')])
for pre, p, w in [('2018-06-19_minutes', 85, 'Permits were issued. Application was submitted. It was reviewed.'), ('2018-06-19_minutes', 85, 'you need to go to the Board of Adjustment to address it'), ('2018-06-19_minutes', 86, 'whether or not there was a miss in that evaluation at that time'),
        ('2018-06-19_minutes', 100, "it's going to have to be formally approved by the board, which means that it should be in public"), ('2018-09-18_minutes', 49, "it's a potential litigation matter, and I'm not at liberty to discuss it in detail"), ('2018-12-18_minutes', 58, "There's no formal agreement"),
        ('2019-02-05_minutes', 29, "we've now reached a settlement, and that settlement agreement has been signed"), ('2019-02-05_minutes', 34, 'there were some mistakes that were made'), ('2019-02-05_minutes', 34, 'what are the legal risks that we face'),
        ('2019-02-05_minutes', 37, 'it will be made public starting tomorrow'), ('2019-02-05_minutes', 38, 'an appropriate settlement of the potential litigation'), ('2018-12-31_agenda', 2, '336-18'), ('2019-01-02_resolution', 11, 'Archer'), ('2019-05-21_minutes', 21, 'It is fully funded')]: packet(pre, p, w)
check('paid for the Code Department review', paid("replace(upper(vendor),' ','') like 'ARCHER%GREINER%' and po_number in ('19-01154','20-03091')"), 15200.19)

_zon32 = q("select source_file,text from pages where source_file GLOB '20[0-9][0-9]-*' and source_file like '%oning%' and source_file>='2018-06' and source_file<'2021'")
_SITE32 = re.compile(r'\b(109|113|117|119)\b[^.]{0,12}East Cent', re.I)
check('the search finds the site in the 2018-2019 agendas and minutes', any(_SITE32.search(flat(t)) for t, in q("select text from pages where source_file GLOB '201[89]-*' and lower(text) like '%east cent%' and source_file not like '%oning%'")), True)
check('zoning files after June 2018 that name the site', (len({f for f, _ in _zon32}), sorted({f for f, t in _zon32 if _SITE32.search(flat(t))})), (66, []))
_pl32 = q("select source_file,text from pages where source_file GLOB '20[0-9][0-9]-*' and lower(source_file) like '%planning%' and source_file>='2018-06' and source_file<'2021'")
check('planning files after June 2018 that name the site; none from 2020 is on hand', (len({f for f, _ in _pl32}), max(f[:4] for f, _ in _pl32), sorted({f for f, t in _pl32 if _SITE32.search(flat(t))})), (65, '2019', []))
# the settlement was to pay for the revaluation, which cost about half the estimate
for y, a in ((2019, 550000.00), (2021, 435775.71), (2023, 31210.00), (2025, 31210.00)): in_audit(y, 'Revaluation of Property', a) if y != 2019 else in_audit(y, 'Reserve for Revaluation of Property', a)
check('revaluation cost', round(550000 - 31210.00, 2), 518790.00)
found('undated_financial_2026_Adopted_Municipal_Budget', 27, 'Reserve for Litigation Settlement 08-246 110,000.00 110,000.00 110,000.00')
found('2019-02-05_minutes', 36, 'the monies that we collect will be set aside to offset that cost'); found('2019-02-05_minutes', 36, 'almost a million dollars in costs')

# 4. the outside lawyer for records and open-meetings law (KKKKKKK), from the signed or read-out resolutions
_LAW32 = [(2019, '276-18', 35000, '2018-12-04_resolution', 4), (2019, '248-19', 5000, '2019-10-15_resolution', 8), (2019, '339-19', 8500, '2019-12-17_resolution', 18), (2019, '72-20', 7100, '2020-03-17_resolution', 25),
    (2020, '294-19', 35000, '2019-11-18_resolution', 25), (2020, '171-20', 15000, '2020-08-11_resolution', 5), (2020, '193-20', 60000, '2020-09-01_resolution', 8), (2021, '300-20', 65000, '2020-12-15_resolution', 3), (2021, '297-21', 45000, '2021-11-04_resolution', 31),
    (2022, '346-21', 85000, '2021-12-07_minutes', 23), (2022, '351-22', 50000, '2022-12-06_resolution', 20), (2023, '322-22', 85000, '2022-11-14_resolution', 3), (2024, '265-23', 60000, '2023-11-09_minutes', 20), (2024, '36-25', 53000, '2025-02-04_minutes', 24),
    (2025, '291-24', 75000, '2024-10-15_minutes', 25), (2025, '246-25', 25000, '2025-09-16_resolution', 3), (2025, '378-25', 65000, '2025-12-16_resolution', 50), (2025, '52-26', 17799.58, '2026-03-03_resolution', 12), (2026, '301-25', 75000, '2025-11-05_minutes', 30), (2027, '297-26', 75000, '2026-11-05_resolution', 5)]
rows = [(y, 'RES ' + r, f'{a:.2f}', found(pre, p, f'{a:,.2f}' if a % 1 else f'{a:,}'), p) for y, r, a, pre, p in _LAW32]
save('records_law_contracts.csv', ['contract_year', 'resolution', 'approved', 'file', 'page'], rows)
_ly = {y: round(sum(x[2] for x in _LAW32 if x[0] == y), 2) for y in range(2019, 2028)}
check('records-law contracts by year', _ly, {2019: 55600, 2020: 110000, 2021: 110000, 2022: 135000, 2023: 85000, 2024: 113000, 2025: 182799.58, 2026: 75000, 2027: 75000})
check('2025 against 2019', (round(_ly[2025] / _ly[2019], 1), round(sum(_ly[y] for y in range(2019, 2026)), 2), round(_ly[2025] / 700)), (3.3, 791399.58, 261))
for pre, p, w in [('2020-09-01_resolution', 8, 'significant volume of the OPRA requests'), ('2018-11-20_minutes', 42, 'so we can track when we produce documents to the public'), ('2019-02-19_minutes', 84, 'the need to file an OPRA request is a standard policy'), ('2020-02-04_minutes', 83, "Every document has to be OPRA'd"),
        ('2016-12-20_minutes', 41, 'all issues have to be OPRA'), ('2018-04-17_minutes', 57, "You don't have to OPRA it"), ('2024-10-15_minutes', 24, '700 individual requests'), ('2014-12-31_minutes', 14, 'available by an OPRA request')]: packet(pre, p, w)

# 5. every refusal, delay or "can't discuss" worth listing, with the reason given and a test of that reason
_LAWYER, _TALKS, _DRAFT, _NOTPUB, _NOREC, _ASK, _PERS, _ORDER, _NONE = ('a lawsuit or lawyer\'s advice', 'talks still under way', 'not final yet', 'not a public document or not before the Board',
    'no such record', 'file a records request', 'personnel or police records', 'a court, State or prosecutor\'s limit', 'no reason recorded')
# label, case, date, who, a lawyer said it, words, file prefix, page, kind of reason, how it came out, what it then showed, does the reason hold up, why or why not, my reading of why, how sure
_CASE32 = [
 ('CCCCCCC', 'Talks over 18 apartments built without zoning approval, then the $1,000,000 settlement', '2018-09-18', 'Township Attorney Genitempo', 1, "it's a potential litigation matter, and I'm not at liberty to discuss it in detail", '2018-09-18_minutes', 49, _LAWYER, 'the Township told residents', 'a mistake, late step or wrong answer', 'partly', 'Lawsuit talks may be private. Genitempo had also said the deal should be approved in public, and no vote is on file', 'Legal risk: the Township had issued the permits itself', 'high'),
 ('DDDDDDD', 'The medical school tax and bond agreements the Board approved that night', '2016-08-02', 'special counsel Inglesino', 1, "They're still deliberative", '2016-08-02_minutes', 33, _DRAFT, 'not found', 'not known', 'partly', 'Drafts may be withheld, but the Board voted on these the same night "in the forms attached"', 'Papers held until every party signed, so residents could question a summary and not the text', 'medium'),
 ('EEEEEEE', 'What the economic advisory committee discussed', '2016-08-16', 'Evans', 0, 'I no longer have a public document', '2016-08-16_minutes', 62, _NOREC, 'not found', 'not known', 'partly', 'An advisory body need not keep minutes. Evans said the minutes stopped after a request had reached them', 'To keep the discussion from being requested', 'high'),
 ('EEEEEEE', 'The $17,200 inventory, survey and plan from the committee\'s consultant', '2016-08-16', 'Township Attorney Genitempo', 1, "You OPRA'd it and you received it", '2016-08-16_minutes', 65, _ASK, 'a records request', 'nothing unusual', 'partly', 'It was released to the person who asked. Nothing stopped the Township from posting it', 'Habit: papers go out one request at a time', 'medium'),
 ('FFFFFFF', 'That the 2021 budget was the subject of a closed session', '2021-06-15', 'the signed notice', 0, 'Contract Negotiations 2021 Municipal Budget', '2021-06-15_resolution', 26, _TALKS, 'not found', 'not known', 'partly', 'Contract talks are on the law\'s list of private subjects. A budget is not', 'State aid. Minutes after the session Evans said "We have made a lot of progress in negotiating our state aid"', 'medium'),
 ('FFFFFFF', 'The Board\'s talks about a possible tax shortfall', '2020-06-04', 'Evans', 0, 'Because it involves contract negotiations, potential personnel', '2020-06-04_minutes', 36, _TALKS, 'not found', 'not known', 'partly', 'Union talks may be private. A plan for a shortfall is budget policy, and Evans then said the contracts were "in place"', 'State aid, union costs and a budget the State had not cleared', 'medium'),
 ('GGGGGGG', 'Minutes of closed meetings from 2005 to 2010', '2014-10-07', 'Township Attorney Genitempo', 1, 'clean up some of the things that had not been done in the past', '2014-10-07_minutes', 41, _NONE, 'not found', 'not known', 'none given', 'Approved in 2014, nearly four to nearly ten years late. I found no posted copy', 'Neglect', 'high'),
 ('HHHHHHH', 'An open fire alarm violation in the occupied building the Township bought', '2017-05-16', 'Township Attorney Genitempo', 1, "everything was confidential, as you know, when we're dealing with a contract", '2017-05-16_minutes', 59, _TALKS, 'a records request', 'a mistake, late step or wrong answer', 'partly', 'Contract talks may be private. The sale closed on June 27, 2016, and I found no word of the violation then', 'Caution during the purchase, then nobody spoke up', 'medium'),
 ('IIIIIII', 'A $12,000 police study and who had ordered it', '2013-07-16', 'an unnamed lawyer for the Township', 1, "If Mayor sees to release the report, I'm happy to release it", '2013-07-16_minutes', 27, _NONE, 'a records request', 'a mistake, late step or wrong answer', 'none given', 'No reason is on record for refusing the police union in June 2013', 'A fight over police ranks, with a captain\'s legal claim pending', 'medium'),
 ('JJJJJJJ', 'Developers\' proposals for the Township\'s land on Franklin Avenue', '2021-11-04', 'Township Attorney Genitempo', 1, "It would affect the town's ability to negotiate", '2021-11-04_minutes', 49, _TALKS, 'a records request', 'nothing unusual', 'partly', 'Talks may be private "until an agreement is reached", as Genitempo later put it. A copy was promised once the commissioners had reviewed them, but the plan was adopted first', 'Bargaining position', 'medium'),
 ('KKKKKKK', 'The name of the Township\'s housing officer', '2016-12-20', 'Mayor Scarpelli', 0, "That's what I'm telling you", '2016-12-20_minutes', 41, _ASK, 'already public', 'nothing unusual', 'no', 'The Board had appointed a housing liaison by name at a public meeting on July 1, 2008', 'Habit, and a way to end the exchange', 'medium'),
 ('KKKKKKK', 'The State\'s yearly best-practices checklist', '2018-11-20', 'Township Attorney Genitempo', 1, "it has to be OPRA'd so we can track when we produce documents to the public", '2018-11-20_minutes', 42, _ASK, 'already public', 'nothing unusual', 'partly', 'Tracking is a reason to log a request, not to require one. The Township posted the next year\'s checklist itself', 'To keep track of what goes out', 'high'),
 ('KKKKKKK', 'The employee handbook', '2020-02-04', 'Township Attorney Genitempo', 1, "Whether or not it's a public document is another issue", '2020-02-04_minutes', 83, _NOTPUB, 'not found', 'not known', 'no', 'Genitempo had answered the same question "Yeah, sure, of course" in March 2018, and "It has to be OPRA\'d" in February 2019', 'Control over what goes out', 'medium'),
 ('LLLLLLL', 'Closed meetings between some commissioners and school officials', '2014-10-21', 'the Clerk\'s letter, as a resident read it', 0, 'saying that there were no joint meetings', '2014-10-21_minutes', 39, _NOREC, 'a resident asked aloud', 'nothing unusual', 'partly', 'Without a quorum of both boards it was not a "joint meeting", but officials had met twice about buying property', 'A narrow reading of the question', 'medium'),
 ('LLLLLLL', 'Developer fees collected in 2016', '2018-06-19', 'a records reply, as a resident described it', 0, 'no records existed', '2018-06-19_minutes', 61, _NOREC, 'a resident asked aloud', 'a mistake, late step or wrong answer', 'no', 'Evans said "That\'s not true" and that the reply may have been made in error', 'An error', 'medium'),
 ('LLLLLLL', 'A police report on a minor crash of a rented fire truck', '2018-04-17', 'a records reply, as a resident described it', 0, 'the OPRA said there was no police report', '2018-04-17_minutes', 56, _NOREC, 'a resident asked aloud', 'not known', 'no', 'Petracco said "as far as I know, there was a police report" and offered it', 'An error or a misunderstanding', 'low'),
 ('', 'Which property the Board and the school board were looking at', '2016-12-06', 'Township Attorney Genitempo', 1, 'if it gets out it could affect the ability to negotiate a deal', '2016-12-06_minutes', 68, _TALKS, 'not found', 'not known', 'yes', 'Buying property is on the law\'s list of private subjects', 'To keep the price down', 'high'),
 ('', 'The buyer of the Roche site', '2015-06-16', 'Township Attorney Genitempo', 1, "That's not public knowledge yet", '2015-06-16_minutes', 55, _TALKS, 'the press', 'nothing unusual', 'yes', 'The sale was private and unsigned. The press named the buyer within three weeks', 'Someone else\'s deal', 'high'),
 ('', 'What the Board said in closed session about parking on two streets', '2017-02-21', 'Township Attorney Genitempo', 1, "I'm not going to discuss in public what was discussed in executive", '2017-02-21_minutes', 57, _LAWYER, 'the Township told residents', 'nothing unusual', 'partly', 'Genitempo said legal advice and contracts came into it, and that some of it "may not be confidential"', 'Public business talked through in private first', 'medium'),
 ('', 'The name of a degree course on the bill list', '2018-09-18', 'Evans', 0, "it's not a matter before the board or the public, because it was voted down", '2018-09-18_minutes', 50, _NOTPUB, 'the Township told residents', 'nothing unusual', 'no', 'Tucci named it minutes later and said "it\'s no secret"', 'A dispute between two commissioners', 'high'),
 ('', 'How much the Township held in reserve', '2020-06-04', 'Evans', 0, "they're under guidance from the state", '2020-06-04_minutes', 35, _ORDER, 'already public', 'a mistake, late step or wrong answer', 'no', 'The 2018 audit had already printed $6,487,522.57 for one account alone. Evans had just said "a few million dollars" for all of them', 'The State still had to approve part of that year\'s distress aid', 'low'),
 ('', 'Terms of the Passaic River pollution settlement', '2013-03-19', 'the resolution', 0, 'continue to remain strictly confidential', '2013-03-19_minutes', 79, _ORDER, 'a court or the State', 'nothing unusual', 'yes', 'The Township\'s lawyer had signed a confidentiality agreement in a State lawsuit', 'A legal duty', 'high'),
 ('PPP', 'Results from the 2021 oil spill', '2021-11-30', 'Mayor Tucci', 0, 'happy to share everything and anything that he has', '2021-11-30_minutes', 104, _NONE, 'not found', 'not known', 'none given', 'This was an offer to share, and no public report follows it', "Can't tell", 'low'),
 ('KKKKKK', 'The flood study after Storm Ida', '2022-09-20', 'Mayor Scarpelli', 0, "a month, we'll have the final report", '2022-09-20_minutes', 18, _DRAFT, 'not found', 'not known', 'partly', 'It was a draft then. More than four years have passed', "Can't tell", 'low'),
 ('', 'How many employees lost their jobs during COVID', '2021-12-21', 'Township Attorney Genitempo', 1, "That's confidential information relative to personnel files", '2021-12-21_minutes', 35, _PERS, 'not found', 'not known', 'partly', 'Names in personnel files are private. A count is not a name', 'A real duty, stretched to cover a number', 'medium'),
 ('', 'An old traffic study of the Roche site', '2022-01-04', 'Township Attorney Genitempo', 1, "I'm not sure if it's a public document", '2022-01-04_minutes', 29, _NOTPUB, 'not found', 'not known', "can't tell", 'Genitempo said Roche had it done, for a plan eight or nine years old', "Someone else's document", 'medium'),
 ('JJJJJJ', 'What the data center settlement commits the Township to', '2026-10-20', 'Mayor Kelly', 0, "the attorney's communications to us are privileged communications", '2026-10-20_minutes', 58, _LAWYER, 'not found', 'not known', 'partly', 'A lawyer\'s advice is private. The signed settlement is a different document, and it isn\'t posted', 'Fear of another lawsuit', 'high'),
 ('', 'The amount of a settlement with a railroad company', '2026-05-19', 'the resolution', 0, 'a proposed settlement agreement is being negotiated', '2026-05-19_resolution', 15, _TALKS, 'not found', 'not known', 'partly', 'Talks may be private, but the Board authorized the deal before it had a figure', 'Voted before the deal was finished', 'medium'),
 ('', 'Records of a criminal investigation (ESX-L-1217-22)', '2022-03-15', 'the resolution', 0, "exempt from public disclosure under OPRA's criminal investigatory records exemption", '2022-03-15_minutes', 29, _PERS, 'not found', 'not known', "can't tell", 'Settled for up to $1,750 with no admission', 'Rules on police records', 'medium'),
 ('', 'Part of a 1996 police case file (ESX-L-5996-20)', '2022-04-19', 'the resolution', 0, 'the Township produced records which were not subject to any privilege or exemption', '2022-04-19_resolution', 7, _PERS, 'a court or the State', 'a mistake, late step or wrong answer', 'no', 'A judge ruled against the Township on February 11, 2022. It appealed, then settled for up to $22,500', 'Rules on police records, read too widely', 'high'),
 ('', 'Which property a zoning law firm was being hired to study', '2017-06-26', 'Township Attorney Genitempo', 1, "I'm not at liberty to reveal", '2017-06-26_minutes', 9, _LAWYER, 'not found', 'not known', 'partly', 'An owner had questioned the zoning, and Genitempo feared a lawsuit. The Board was voting to spend public money on it', 'Fear of a lawsuit', 'medium'),
 ('', 'A rumored investigation', '2018-11-07', 'Township Attorney Genitempo', 1, 'I am not at liberty to comment on it', '2018-11-07_minutes', 118, _NONE, 'not found', 'not known', 'none given', 'No reason was stated', "Can't tell", 'low'),
 ('', 'Records of the 2017 fire engine crash inquiry', '2017-08-15', 'Township Attorney Genitempo', 1, "now that we know that it's been closed", '2017-08-15_minutes', 48, _ORDER, 'a records request', 'not known', 'yes', 'The county prosecutor\'s inquiry was open until about then', 'A prosecutor\'s inquiry', 'high')]
_GR32 = ["A deal still being talked over or unsigned", "Control over what goes out, or habit", "A duty to keep it private", "Fear of a lawsuit or of its own mistakes", "State aid being decided", "Neglect, error or a narrow answer", "A fight inside the Township", "Can't tell"]
_MOT32 = [3, 0, 1, 1, 4, 4, 5, 0, 6, 0, 1, 1, 1, 5, 5, 5, 0, 0, 1, 6, 4, 2, 7, 7, 2, 2, 3, 0, 2, 2, 3, 7, 2]   # one group per row above, in order
check('a motive for every case', len(_MOT32), len(_CASE32))
rows = [(a, b, c, d, w, found(f, p, w), p, k, o, s, h, y, _GR32[g], m, u) for (a, b, c, d, _, w, f, p, k, o, s, h, y, m, u), g in zip(_CASE32, _MOT32)]
save('withheld_cases.csv', ['finding', 'what_was_kept_back', 'date', 'who_gave_the_reason', 'their_words', 'file', 'page', 'kind_of_reason', 'how_it_came_out', 'what_it_then_showed', 'does_the_reason_hold_up', 'why_or_why_not', 'likely_motive', 'my_reading_of_why', 'how_sure'], rows)
def _tally(i):
    c = {}
    for r in _CASE32: c[r[i]] = c.get(r[i], 0) + 1
    return dict(sorted(c.items(), key=lambda x: (-x[1], str(x[0]))))
_out32 = [r for r in _CASE32 if r[9] != 'not found']
check('cases, spoken by a lawyer, by Genitempo', (len(_CASE32), sum(r[4] for r in _CASE32), _tally(3)['Township Attorney Genitempo']), (33, 17, 15))
check('how the cases came out', _tally(9), {'not found': 16, 'a records request': 5, 'a resident asked aloud': 3, 'already public': 3, 'the Township told residents': 3, 'a court or the State': 2, 'the press': 1})
check('what the 17 that came out showed', {k: sum(r[10] == k for r in _out32) for k in ('a mistake, late step or wrong answer', 'nothing unusual', 'not known')}, {'a mistake, late step or wrong answer': 6, 'nothing unusual': 9, 'not known': 2})
check('does the reason hold up', _tally(11), {'partly': 16, 'no': 7, 'none given': 4, 'yes': 4, "can't tell": 2})
check('likely motives', [_MOT32.count(i) for i in range(8)], [6, 6, 6, 3, 3, 4, 2, 3])
check('how sure of the motive', _tally(14), {'medium': 17, 'high': 11, 'low': 5})
# facts used to test the reasons
for pre, p, w in [('2008-07-01_minutes', 26, 'is hereby appointed by the governing body of the Township of Nutley as the municipal housing liaison'), ('2016-12-20_minutes', 40, 'Dr. Joe'), ('2018-03-20_minutes', 64, 'Yeah, sure, of course'), ('2019-02-19_minutes', 87, "It has to be OPRA'd"),
        ('2016-08-02_resolution', 7, 'in the forms attached hereto as Exhibits A, B and C'), ('2021-10-05_minutes', 41, 'we received two proposals'), ('2021-10-05_minutes', 42, "once we do, we'll provide you with a copy"), ('2022-02-15_minutes', 36, 'similar to closed session minutes'), ('2022-02-15_minutes', 37, "we're entitled to maintain until an agreement is reached"), ('2021-06-15_minutes', 13, 'We have made a lot of progress in negotiating our state aid'), ('2020-06-04_minutes', 36, 'But the contracts are in place'), ('2020-06-04_minutes', 39, 'once we get clearance from the state'), ('2020-05-05_report_2020_Intro', 4, '15% is Pending Final Approval'), ('2019-02-19_minutes', 85, 'have requested it and received it'), ('2019-02-19_minutes', 85, 'we did negotiate on the terms that the settlement agreement would be available to the public'), ('2018-05-01_minutes', 69, 'you get the executive session minutes'), ('2019-08-06_minutes', 66, 'we give them to you from the executive sessions'), ('2017-06-26_minutes', 10, "that's why I don't want to reveal everything"), ('2022-11-01_minutes', 133, 'Over a year ago we received three proposals'),
        ('2018-04-17_minutes', 57, 'as far as I know, there was a police report'), ('2018-06-19_minutes', 62, 'they may have made that statement in error'), ('2014-10-21_minutes', 41, 'first of all, yes, there was meetings'), ('2015-07-07_minutes', 38, 'chosen to buy and redevelop the 116-acre Roche campus'), ('2018-09-18_minutes', 52, "But it's no secret"),
        ('2020-06-04_minutes', 34, 'We have a few million dollars'), ('2020-06-04_minutes', 35, 'Not at this time'), ('2019-09-03_minutes', 4, 'the corrective action plan on the audit'), ('2022-04-19_minutes', 14, 'the court ruled in favor of'), ('2017-02-21_minutes', 57, 'Budget. We can talk about contract, budget'), ('2017-02-21_minutes', 57, 'only because those things may not be confidential'),
        ('2016-07-19_minutes', 13, 'had signed their presale agreement'), ('2014-09-16_minutes', 44, 'there was things that were awarded before the vote'), ('2016-12-06_minutes', 69, 'like we did with the Davis property'), ('2017-05-16_minutes', 61, 'We knew there was a violation'), ('2017-06-08_minutes', 84, "You're correct"), ('2026-10-20_minutes', 59, 'unanimous consent of all 30,000 people')]: packet(pre, p, w)
check('the 2019 checklist is posted', len([f for f in FILES if f.startswith('2019-10-15_report_2019_Best_Pr')]), 1)
in_audit(2018, 'Pending Tax Appeals', 6487522.57)

# 6. promises to release something later
_PROM32 = [('Minutes of closed sessions', '2008-01-02', 'Mayor Cocchiola', 'within the next thirty days', '2008-01-02_minutes', 12, 'late', 'First listed for approval on December 2, 2008, 335 days later'),
 ('Facts behind a plan to change police ranks', '2012-11-20', 'Mayor Petracco', 'I will give everyone the information that they are seeking', '2012-11-20_minutes', 13, 'partly', 'A study was done, then refused to the police union. A resident later got a two-page draft by request'),
 ('The committee\'s notes', '2014-11-25', 'a Township lawyer the minutes don\'t name', 'we will produce those documents regardless of whether they are subject to OPRA or not', '2014-11-25_minutes', 54, 'kept', 'Released on request. The committee then stopped keeping minutes'),
 ('Subjects of a closed meeting with school officials', '2015-07-07', 'Township Attorney Genitempo', 'Once that information is available to the public, we will release it', '2015-07-07_minutes', 41, 'not found', 'I found no release naming the subjects. The Board voted on buying two properties that fall, which may be what was discussed'),
 ('The medical school agreements', '2016-08-02', 'special counsel Inglesino', 'at that time those documents will be available to the public', '2016-08-02_minutes', 34, 'not found', 'No signed copy is posted'),
 ('A public vote on the apartments settlement', '2018-06-19', 'Township Attorney Genitempo', "it's going to have to be formally approved by the board, which means that it should be in public", '2018-06-19_minutes', 100, 'not found', 'Announced as already signed on February 5, 2019'),
 ('A study of what new apartments cost the Township', '2018-08-07', 'Tucci', 'it will be for public consumption', '2018-08-07_minutes', 36, 'kept', 'Presented and put on the website in January 2019'),
 ('The apartments settlement itself', '2019-02-05', 'Township Attorney Genitempo', 'it will be made public starting tomorrow', '2019-02-05_minutes', 37, 'kept', 'By February 19, 2019 residents had "requested it and received it"'),
 ('Developers\' proposals for Franklin Avenue', '2021-10-05', 'Township Attorney Genitempo', "once we do, we'll provide you with a copy", '2021-10-05_minutes', 42, 'late', 'Released on request in 2022, after the redevelopment plan was adopted'),
 ('Oil spill results', '2021-11-30', 'Mayor Tucci', 'happy to share everything and anything that he has', '2021-11-30_minutes', 104, 'not found', 'No public report found'),
 ('The flood study', '2022-09-20', 'Mayor Scarpelli', "a month, we'll have the final report", '2022-09-20_minutes', 18, 'not found', 'No report found, though the engineer was paid $85,000')]
save('promises_to_release.csv', ['what', 'date', 'who', 'their_words', 'file', 'page', 'result', 'what_happened'], [(a, b, c, w, found(f, p, w), p, r, h) for a, b, c, w, f, p, r, h in _PROM32])
check('promises', [sum(x[6] == k for x in _PROM32) for k in ('kept', 'late', 'partly', 'not found')], [3, 2, 1, 5]); packet('2019-01-15_minutes', 24, 'on the website tomorrow')

# 7. do refusals bunch up in the year before an election?
_EL32 = ['2012-05-08', '2016-05-10', '2020-05-12', '2024-05-14']
_near = lambda d: any(0 < days(d, e) <= 365 for e in _EL32)
_mn32 = sorted({f[:10] for f in FILES if re.match(r'20(1[3-9]|2[0-6])-\d\d-\d\d_minutes_', f)}); _rn32 = sorted({r[2] for r in _CASE32 if r[2] >= '2013'})
check('dates in the year before an election: refusals, meetings with minutes', (sum(map(_near, _rn32)), len(_rn32), sum(map(_near, _mn32)), len(_mn32)), (2, 30, 75, 317))

# every other sentence WHAT_WAS_WITHHELD.md quotes from the Township's own files
_Q32 = [('2019-02-05_minutes', 34, "on our side, there were some mistakes that were made"), ('2019-02-05_minutes', 34, "some of the things that occurred in the past can't happen again"),
    ('2019-02-05_minutes', 35, 'the outcome was unclear as to the fact of whether or not we would prevail'), ('2018-07-03_minutes', 115, "It's with counsel. That's all I can say at this time"),
    ('2017-06-08_minutes', 82, 'everything gets deflected to Mr. Genitempo. He is not the elected official'), ('2020-05-05_minutes', 13, 'has historically been financially very strong'),
    ('2021-03-16_minutes', 30, 'some wrongdoings'), ('2016-08-02_minutes', 33, 'the documents themselves will not be available for public view at this time until they are executed'),
    ('2016-08-16_minutes', 25, "are these documents available on Nutley NJ.org? MAYOR SCARPELLI: No, they're not."), ('2016-08-02_ordinance_Ord_3346', 3, 'in accordance with the terms set forth in the financial agreement'),
    ('2019-03-05_minutes', 95, 'been on file with the clerks for the last two weeks'), ('2016-08-16_minutes', 61, "There's no minutes that are required."),
    ('2016-08-16_minutes', 62, 'I had a document, a public document. I no longer have a public document.'), ('2016-08-16_minutes', 62, "So you don't take minutes anymore"), ('2016-08-16_minutes', 62, 'Right. I have a good memory.'),
    ('2016-08-16_minutes', 61, "There's nothing to hide."), ('2016-08-16_minutes', 58, "I know what you're doing is not wrong by law"), ('2019-09-17_resolution', 16, 'Municpal Budget Negotiations (2019)'),
    ('2021-03-16_minutes', 18, 'budgetary items'), ('2020-06-04_minutes', 36, "Because it involves contract negotiations, potential personnel, and we need to follow very specific guidance and rules to protect everyone's interests"),
    ('2020-06-04_minutes', 36, 'But the contracts are in place'), ('2014-10-07_minutes', 41, 'had to summarize and put together for us other minutes'), ('2015-11-23_minutes', 23, 'currently occupied with tenants'),
    ('2017-06-08_minutes', 84, "until I OPRA'd it. MR. GENITEMPO: You're correct."), ('2017-06-08_minutes', 83, 'I thanked you for filing your OPRA request'), ('2017-05-16_minutes', 59, "At the time, everything was confidential, as you know, when we're dealing with a contract"),
    ('2013-07-16_minutes', 26, 'a secret study'), ('2014-09-16_minutes', 37, 'basically a two-page draft'), ('2014-09-16_minutes', 44, 'the vote should have been taken before we did it'), ('2014-09-16_minutes', 44, 'there was things that were awarded before the vote'),
    ('2021-11-04_minutes', 49, "there's a legal reason why we're not turning them over yet"), ('2022-11-01_minutes', 130, 'practically since my first day'), ('2022-11-01_minutes', 51, 'I got them from the OPRA office when you got in'),
    ('2016-12-20_minutes', 41, "And that all issues have to be OPRA'd? MAYOR SCARPELLI: Correct."), ('2019-02-19_minutes', 84, "the need to file an OPRA request is a standard policy we've adopted about every single document"),
    ('2018-08-07_minutes', 36, "You don't even have to OPRA it"), ('2015-10-06_minutes', 142, 'Litigation and contract negotiations'), ('2021-08-17_resolution', 14, 'the Highfield Lane crossing will remain open'),
    ('2019-08-06_minutes', 66, 'They may be redacted'), ('2018-05-01_minutes', 69, 'you get the executive session minutes')]
for _pre, _p, _w in _Q32: found(_pre, _p, _w)
for _c, _w in (('47:1A-5', 'Government records shall be made available to the public on a publicly available website to the extent feasible.'), ('47:1A-5', 'Immediate access ordinarily shall be granted to budgets, bills, vouchers, contracts'),
    ('10:4-7', 'purely advisory bodies with no effective authority are not covered'), ('10:4-12', 'a right to receive funds from the Government of the United States'), ('10:4-13', 'the general nature of the subject to be discussed')):
    check(f'law {_c}: {_w[:40]}', _w in flat(law('N.J.S.A. ' + _c)), True)

# ---------- thirty-third review: WATER_MONEY_AND_SUPPLY.md (NNNNNNN to BBBBBBBB) ----------
# 1. every Passaic Valley Water delivery bill over $30,000 since 2016. Each is one yearly price per million gallons times a volume in steps of 0.01.
_RATE33 = {2015: 523.26, 2016: 549.42, 2017: 576.89, 2018: 588.43, 2019: 588.43, 2020: 627.29, 2021: 646.11, 2022: 659.03, 2023: 698.57, 2024: 659.03, 2025: 784.91, 2026: 818.66}
_FIRST33 = {2016: '16-00706', 2017: '17-00737', 2018: '18-00771', 2019: '19-00711', 2020: '20-00793', 2021: '21-00489', 2022: '22-00673', 2023: '23-00768', 2024: '24-00680', 2025: '25-01394', 2026: '26-00559'}
_ODD33 = {'18-03239': 99.19, '19-00711': 91.69, '19-00804': 83.33, '23-00768': 90.61}      # a few cents to $3 off a whole step
_USE33 = {'21-00627': 2020, '19-03557': 2019, '19-04133': 2019, '19-04067': 2019, '23-01824': 2022}   # paid out of order
rows = []
for d, po, v, a, f, p in q("""select meeting_date,po_number,vendor,amount,source_file,page_number from payments where replace(upper(vendor),' ','') like 'PASSAICVALLEYWATER%' and amount>30000 and po_number is not null order by po_number"""):
    y = _USE33.get(po) or max((k for k, s in _FIRST33.items() if s <= po), default=2015)
    r = _RATE33[y]; n = round(a / r, 2); off = round(a - round(n * r, 2), 2)
    if po in _ODD33: check(f'odd bill {po}', n, _ODD33[po])
    elif abs(off) > 0.011: bad.append(f'delivery bill {po}: ${a:,.2f} is not a whole step at {r}')
    rows.append((d, po, round(a, 2), y, r, n, off, f, p))
save('water_delivery_bills.csv', ['paid_on', 'order_number', 'amount', 'year_of_use', 'price_per_million_gallons', 'million_gallons', 'cents_off_a_whole_step', 'file', 'page'], rows)
_mg33 = {y: (sum(r[3] == y for r in rows), round(sum(r[5] for r in rows if r[3] == y), 2)) for y in range(2015, 2027)}
check('bills and million gallons by year', _mg33, {2015: (2, 174.21), 2016: (12, 1114.14), 2017: (12, 1087.37), 2018: (11, 1083.52), 2019: (13, 1279.88), 2020: (12, 1190.01), 2021: (12, 1211.83), 2022: (12, 1177.28), 2023: (11, 1171.16), 2024: (12, 1172.03), 2025: (10, 977.41), 2026: (8, 811.36)})
_vol33 = {r[1]: r[5] for r in rows}
# the nine 2018 months whose bills the Board had seen by December 4, 2018, against the same months of 2017
_nine18 = [_vol33[k] for k in ('18-00771', '18-00944', '18-01203', '18-01578', '18-01995', '18-02267', '18-02950', '18-03239', '18-03675')]
_nine17 = [_vol33[k] for k in ('17-00737', '17-01144', '17-01638', '17-02073', '17-02370', '17-02386', '17-02907', '17-03386', '17-03807')]
check('nine months of 2018 and of 2017', (round(sum(_nine18), 2), round(sum(_nine17), 2), round(sum(_nine18) / sum(_nine17) - 1, 3), max(r[0] for r in rows if r[1] == '18-03675')), (858.91, 802.54, 0.07, '2018-12-04'))
check('2024 at the 2022 price', (_RATE33[2024] == _RATE33[2022], round(round(784.91 / 1.06, 2) * 1172.03 - 659.03 * 1172.03), round(698.57 * 1.06, 2), round(740.48 * 1.06, 2)), (True, 95462, 740.48, 784.91))

# 2. delivered against billed: water rents levied (audits), one flat price per 1,000 cubic feet, 7.48052 gallons a cubic foot
_LEVY33 = {2016: 4304710.64, 2017: 4039454.03, 2018: 3979957.88, 2019: 4049518.86, 2020: 4360863.36, 2021: 4144246.32, 2022: 4165922.34, 2023: 4153868.76, 2024: 4356379.97, 2025: 4323229.80}
_GAL33 = 7.48052
rows = []
for y, a in _LEVY33.items():
    in_audit(y, 'Water Rents Levied' if y != 2018 else 'er Rents Levied', a)
    price = 45.94 if y == 2025 else 40.48                                 # the old price for all of 2024 gives the highest possible volume
    billed = round(a / price * _GAL33 / 1000, 1)
    got = {2018: 1181.70, 2019: 1181.70, 2025: round(977.41 + 90.61 + 83.33, 2)}.get(y, _mg33[y][1])   # 2018 and 2019 averaged; January and February 2025 taken from 2023, the lowest of the four years before
    rows.append((y, _mg33[y][0], got, a, price, billed, round(got - billed, 1), round(100 * (got - billed) / got, 1), round((got - billed) * _RATE33[y]), {2018: 'the two years average 1,181.70: one bill for July 2018 came late', 2019: 'the two years average 1,181.70', 2024: 'price rose July 1, 2024; the old price is used all year, so the true gap is larger', 2025: 'January and February bills not found; the lowest volumes of 2021-2024 used'}.get(y, '')))
save('water_delivered_vs_billed.csv', ['year', 'bills_found', 'million_gallons_delivered', 'water_rents_levied', 'price_per_1000_cubic_feet', 'million_gallons_billed_at_most', 'not_billed_at_least', 'percent_not_billed_at_least', 'delivery_charge_on_the_gap', 'note'], rows)
_gap33 = {r[0]: (r[5], r[6], r[7], r[8]) for r in rows}
check('gap by year', {y: v[2] for y, v in _gap33.items()}, {2016: 28.6, 2017: 31.3, 2018: 37.8, 2019: 36.7, 2020: 32.3, 2021: 36.8, 2022: 34.6, 2023: 34.5, 2024: 31.3, 2025: 38.9})
check('2021 and 2025 gaps', (_gap33[2021], _gap33[2025]), ((765.8, 446.0, 36.8, 288184), (704.0, 447.3, 38.9, 351129)))
check('at the usual loss the same billed use fits the limit', (round(765.8 / (1 - .1213)), 1095, round(446.0 / 116.833, 1), round(446.0 / 365, 2)), (872, 1095, 3.8, 1.22))
check('value at the price residents pay', (round(446.0 * 1000 / _GAL33 * 40.48), round(447.3 * 1000 / _GAL33 * 45.94)), (2413479, 2746996))
# other water income: fire lines and "other miscellaneous". Even if every dollar were for water, it would add at most 19 million gallons in a year
_OT33 = {2016: (22446.84,), 2017: (42934.09,), 2018: (16589.64,), 2019: (58074.30,), 2020: (51164.55,), 2021: (77217.68,), 2022: (70451.00, 30471.09), 2023: (44168.37, 33030.22), 2024: (7360.11, 61380.28), 2025: (18147.00, 35197.69)}
for y, v in _OT33.items():
    in_audit(y, 'Other Miscellaneous', v[0])
    if len(v) > 1: in_audit(y, 'Fire Line', v[1])
_ot33 = max(_OT33.items(), key=lambda x: sum(x[1])); check('other water income at the regular price', (_ot33[0], round(sum(_ot33[1]), 2), round(sum(_ot33[1]) / 40.48 * _GAL33 / 1000, 1)), (2022, 100922.09, 18.6))
# what the unbilled water cost to supply in 2025, by volume. North Jersey charges a fixed share, so most of it would not fall if the loss did
in_audit(2025, 'NJ Water Supply', 1294113.00); in_audit(2025, 'Passaic Valley Water Commission', 873288.49)
check('supply cost of unbilled water, 2025', (round(1294113.00 + 873288.49, 2), round((1294113.00 + 873288.49) * _gap33[2025][1] / 1151.35, -3)), (2167401.49, 842000.0))
# the town-wide meter replacement was almost finished in February 2017, before the unbilled share rose
packet('2017-02-21_minutes', 8, "about 99.5 percent done with our water meter installation")
packet('2011-06-07_minutes', 115, '6,400 antiquated and malfunctioning water meters')

# 3. yearly water bond ordinances: approved, meant for water mains, still unspent at the end of 2025 (2025 audit, schedule D-12)
_WM33 = [('3370', '2017-11-08', 169000.00, 169000.00, 169000.00, '2017-11-08_ordinance_Ord_3370_Adopt', 1, 'The estimated cost of said purpose is $169,000', (8000.00, 161000.00)),
         ('3409', '2018-12-20', 256600.00, 183600.00, 234128.76, '2018-12-18_ordinance_Ord_3409_Adopt', 2, '183,600 174,750', (234128.76,)),
         ('3424', '2019-08-06', 257250.00, 187250.00, 232836.00, '2019-08-06_ordinance_Ord_3424_Adopt', 2, '187,250 177,890', (232836.00,)),
         ('3457', '2020-11-05', 255000.00, 185000.00, 235000.60, '2020-11-05_ordinance_Ord_3457_Adopt', 2, 'upgrade of the water main linings', (235000.60,)),
         ('3478', '2021-10-05', 285000.00, 185000.00, 231718.60, '2021-10-05_ordinance_BOC_Ord_3478_Adopt', 2, 'upgrade of the water main linings', (231718.60,)),
         ('3523', '2023-08-15', 288750.00, 163750.00, 246149.50, '2023-08-15_ordinance_BOC_Ord_3523_Adopt', 2, '163,750 163,750', (246149.50,)),
         ('3556', '2024-07-02', 285000.00, 160000.00, 280138.70, '2024-07-02_ordinance_BOC_Ord_3556_Adopt', 2, '160,000 152,300', (8888.70, 271250.00))]
rows = []
for o, d, ap, mains, left, pre, p, w, parts in _WM33:
    f = found(pre, p, w); near(2025, o, ap, *parts); check(f'{o} left', round(sum(parts), 2), left)
    rows.append((f'ORD {o}', d, f'{ap:.2f}', f'{mains:.2f}', f'{ap - left:.2f}', f'{left:.2f}', round(100 * left / ap, 1), f, p, AUD[2025], 133))
save('water_main_money.csv', ['ordinance', 'adopted', 'approved', 'of_which_for_water_mains', 'used_by_end_2025', 'left_at_end_2025', 'percent_left', 'ordinance_file', 'ordinance_page', 'audit_file', 'audit_page'], rows)
check('seven water ordinances', (round(sum(x[2] for x in _WM33), 2), round(sum(x[4] for x in _WM33), 2), round(sum(x[2] - x[4] for x in _WM33), 2), round(100 * sum(x[4] for x in _WM33) / sum(x[2] for x in _WM33), 1), sum(x[3] for x in _WM33[1:]), all(x[4] >= x[3] for x in _WM33)), (1796600.00, 1628972.16, 167627.84, 90.7, 1064600.0, True))
_paid33 = {2018: 13133.00, 2019: 32524.94, 2020: 67945.99, 2021: 97776.50, 2022: 88401.42, 2023: 116448.71, 2024: 70032.69, 2025: 109245.32}
for y, a in _paid33.items(): in_audit(y, f'{a:,.2f}', a)   # the schedule's total line
check('eight years of water projects', (round(sum(_paid33.values()), 2), round(sum(_paid33.values()) / 8, -2), 225000 / 3), (595508.57, 74400.0, 75000.0))
near(2025, 3322, 297000.00, 23851.65); near(2025, 3343, 178000.00, 34121.01); near(2025, 3140, 3100000.00, 73877.87, 1638303.00); check('meter ordinance', (73877.87 + 1638303.00, 3100000 - 73877.87 - 1638303), (1712180.87, 1387819.13))
packet('2021-10-05_minutes', 16, 'which is mainly water pipeline relining and various equipment, including a vehicle'); packet('2018-12-18_minutes', 66, 'our annual bonding with the water utility'); packet('2023-08-15_minutes', 10, 'the annual bond ordinance for the water utility'); packet('2019-01-15_report_Multi', 4, 'will in fact require cleaning and relining of water mains')
check('water main work on any agenda since 2010 (one item, paid for by Bloomfield)', sorted({m for m, in q("select measure_id from agenda_items where meeting_date>='2010' and description not like '%sewer%' and (replace(description,'-',' ') like '%water main%' or description like '%watermain%' or description like '%main lining%' or description like '%relining%')")}), ['RES 107-16'])
packet('2016-04-19_resolution', 11, 'shall be paid by the Township of Bloomfield')
packet('2020-03-17_resolution', 6, 'remain dedicated to projects now completed'); near(2025, 3296, 104500.00, 9500.00)   # $9,500 the Board voted to cancel in 2020

# 4. what the water department held back, and what property taxes paid in (audits; two printed columns, this year and last year)
_SA33 = {  # set aside unspent, accounts payable, set-asides released, old payables cancelled, paid in by the general budget, surplus at year end, page of the balance sheet
 2016: (518776.30, 11000.00, 87327.69, 0, 0, 331229.08, 39), 2017: (672087.61, 11000.00, 356236.58, 0, 0, 177788.34, 40), 2018: (480690.97, 368874.67, 29954.43, 0, 280663.25, 7788.34, 40), 2019: (398110.75, 27303.88, 217261.37, 368874.67, 0, 880024.57, 41),
 2020: (405557.26, 374.94, 65112.95, 0, 0, 806646.29, 42), 2021: (195702.94, 98.92, 17970.73, 0, 0, 607080.14, 42), 2022: (395486.50, 98.92, 89385.85, 0, 0, 397497.97, 42), 2023: (251006.50, 10941.17, 207629.77, 0, 0, 286715.68, 39), 2024: (160607.51, 10941.17, 73774.67, 0, 513000.00, 391600.89, 40), 2025: (548440.06, 10941.17, 46069.91, 0, 0, 561730.67, 39)}
for y, (s, ap, rel, can, gb, fb, p) in _SA33.items():
    in_audit(y, 'Total Appropriation Reserves', s); in_audit(y, 'Accounts Payable', ap); in_audit(y, 'Appropriation Reserves Lapsed', rel); in_audit(y, 'Fund Balance', fb)
    if can: in_audit(y, 'Accounts Payable Canceled', can)
    if gb: in_audit(y, 'Deficit - General Budget', gb)
save('water_set_asides.csv', ['year', 'budget_left_unspent_and_held', 'accounts_payable_at_year_end', 'held_money_released_to_surplus', 'old_payables_cancelled', 'paid_in_by_property_taxes', 'water_surplus_at_year_end', 'audit_page'], [(y, *(f'{v:.2f}' for v in x[:6]), x[6]) for y, x in _SA33.items()])
in_audit(2018, 'Accounts Payable', 357874.67); in_audit(2017, 'Salaries and Wages', 1610000.00, 259605.64); in_audit(2018, 'Salaries and Wages', 1610000.00, 154525.07)
check('held at the end of 2018, released in 2019', (round(480690.97 + 368874.67, 2), round(368874.67 + 217261.37, 2), round((368874.67 + 217261.37) / 280663.25, 1)), (849565.64, 586136.04, 2.1))
packet('2019-12-31_minutes', 9, 'it has been determined that these accounts payable should be canceled'); packet('2018-12-04_minutes', 15, 'We should have some reserves to roll over'); packet('2018-11-07_minutes', 33, 'we had it included in the property tax increase')

# 5. water rents collected, 2007 to 2025, with the price per 1,000 cubic feet
_WC33 = {2007: (3288074.60, 'undated_financial_2008_Adopted_Municipal_Budget', 55), 2008: (3709164.51, 'undated_financial_2009_Adopted_Municipal_Budget', 50), 2009: (3596577.14, 'undated_financial_2010_Adopted_Municipal_Budget', 49), 2010: (3708904.80, '2011-05-03_minutes', 113), 2011: (3706720.61, '2012-04-03_minutes', 139),
 2012: (3743425.61, '2013-03-19_minutes', 210), 2013: (3805128.40, '2014-04-01_minutes', 132), 2014: (4365411.40, 'undated_financial_2014_Audit', 40), 2015: (4173271.28, 'undated_financial_2016_Audit', 40), 2016: (4293202.96, 'undated_financial_2016_Audit', 40), 2017: (4036881.65, 'undated_financial_2018_Audit', 41), 2018: (3983533.14, 'undated_financial_2018_Audit', 41),
 2019: (4223780.53, 'undated_financial_2019_Audit', 42), 2020: (4141064.76, 'undated_financial_2020_Audit', 43), 2021: (4079471.84, 'undated_financial_2021_Audit', 43), 2022: (4180107.47, 'undated_financial_2022_Audit', 43), 2023: (4061774.69, 'undated_financial_2023_Audit', 40), 2024: (4478789.65, 'undated_financial_2024_Audit', 129), 2025: (4446696.51, 'undated_financial_2025_Audit', 40)}
rows = []
for y, (a, pre, p) in _WC33.items():
    f = found(pre, p, f'{a:,.2f}'); price = '35.98' if y < 2013 else '35.98, then 40.48 from April 1' if y == 2013 else '40.48' if y < 2024 else '40.48, then 45.94 from July 1' if y == 2024 else '45.94'
    fee = {2019: 299290.02, 2020: 268336.23, 2021: 237540.91, 2022: 275553.91, 2023: 274678.29, 2024: 349693.67, 2025: 409881.33}.get(y)
    if fee: in_audit(y, 'Utility Maintenance Fee', fee)
    rows.append((y, f'{a:.2f}', price, f'{fee:.2f}' if fee else '', f, p))
save('water_rents_collected.csv', ['year', 'water_rents_collected', 'price_per_1000_cubic_feet', 'maintenance_fee_collected', 'file', 'page'], rows)
_c33 = {y: v[0] for y, v in _WC33.items()}
check('2014 to 2018, and the fee', (round(_c33[2014] - _c33[2018], 2), round(100 * (_c33[2014] - _c33[2018]) / _c33[2014], 1), round(sum(float(r[3]) for r in rows if r[3]), 2)), (381878.26, 8.7, 2114974.36))
packet('2019-03-05_minutes', 26, "over the last four years we've lost a million dollars in revenue"); packet('2019-03-05_minutes', 26, 'a quarter of our revenue'); packet('2018-12-04_minutes', 10, '4.3 million in 2005'); packet('2018-12-04_minutes', 10, "we're down to $3.7 million in revenue"); packet('2018-12-04_minutes', 14, "The rate hasn't changed"); packet('2018-12-04_minutes', 12, 'The $3 a month should generate about $304,000 a year')
packet('2013-03-05_minutes', 39, '40.48'); packet('2024-06-18_ordinance_BOC_Ord_3552', 2, '$45.94'); check('collected at the old price', (round(_c33[2011] / 35.98 * _GAL33 / 1000, 1), round(_c33[2012] / 35.98 * _GAL33 / 1000, 1)), (770.7, 778.3))

# 6. what redevelopment plans require about drinking water. One planner signed all five.
_PL33 = [('Diamond Spring', '2022-08-16', 'ORD 3497', 'DMR Architects', '2022-07-19_attachment_Diamond_Springs_Redevelopment_Plan', 19), ('Franklin Avenue', '2022-11-01', 'ORD 3501', 'DMR Architects', '2022-10-04_attachment_Franklin_Ave_Redevelopment_Plan', 28),
         ('Roche Innovation Center', '2025-07-01', 'ORD 3589', 'FAR Planning', '2025-07-01_attachment_Innovation_Center_Redevelopment_Plan', 0), ('Roche Southside Kingsland Street (allows a data center)', '2025-07-01', 'ORD 3590', 'FAR Planning', '2025-07-01_attachment_Kingsland_Street_Redevelopment_Plan', 0), ('Roche Townhome (Windsor Place)', '2026-07-07', 'ORD 3617', 'FAR Planning', '2026-07-01_planning_board_Planning_Board_attachment_Windsor_Place_Redevelopment', 0)]
rows = []
for name, d, m, firm, pre, p in _PL33:
    f = next(x for x in sorted(FILES) if x.startswith(pre)); T = {n: flat(t) for n, t in q('select page_number,text from pages where source_file=?', f)}
    for w in (firm, 'Reiner, LLA - PP', 'LI00616700'): packet(pre, 1, w)
    hits = [n for n, t in sorted(T.items()) if re.search(r'potable|drinking water|water supply|water service|water main|gallon', t, re.I)]
    check(f'{name}: pages that mention drinking water', hits, [p] if p else [])
    if p: packet(pre, p, 'shall provide adequate potable water')
    v = {c: x for c, x in q('select commissioner,vote from votes where measure_id=? and meeting_date=?', m, d)}
    rows.append((name, d, m, firm, len(T), 'adequate potable water, to the satisfaction of the Township Engineer' if p else 'nothing', p or '', sum(x == 'AYE' for x in v.values()), sum(x not in ('AYE', 'ABSENT') for x in v.values()), f))
save('water_in_redevelopment_plans.csv', ['plan', 'adopted', 'ordinance', 'planning_firm', 'pages', 'what_it_requires_about_drinking_water', 'page', 'yes_votes', 'no_votes_or_abstentions', 'file'], rows)
check('votes on the plans', [(r[2], r[7], r[8]) for r in rows], [('ORD 3497', 4, 0), ('ORD 3501', 4, 0), ('ORD 3589', 5, 0), ('ORD 3590', 5, 0), ('ORD 3617', 5, 0)])
packet('2018-05-02_planning', 8, 'an interconnection for emergency water services using the supply provided by Jersey City'); packet('2021-11-16_news_13763', 1, 'The request for a water interconnect in case of water supply issues (Prism has failed to provide this)')
check('later mentions of that interconnection', [f for f, t in q("select source_file,text from pages where source_file>'2021-11-17' and source_file<'2027' and text like '%interconnect%' and source_file not like '%Diamond%'") if re.search(r'prism|on3|nutclif|jersey city', t, re.I)], [])

# 7. State sewer approvals the Board voted on. There is no matching vote on a State water permit.
_SV33 = [('2011-02-15', 'RES 33-11', 'State sewer (treatment works) application'), ('2015-10-06', 'RES 297-15', 'Roche: discharge of construction and storm water'), ('2017-04-18', 'RES 99-17', 'Medical school, 340 Kingsland Street'), ('2018-06-19', 'RES 159-18', 'PB Nutclif Master, 340 Kingsland Street'),
         ('2018-09-18', 'RES 207-18', 'Quest Diagnostics, Clifton side of the Roche site'), ('2022-01-18', 'RES 25-22', '200 Metro Boulevard'), ('2022-02-01', 'RES 49-22', '200 Metro Boulevard, second vote'), ('2025-04-01', 'RES 93-25', '85 apartments, 35 Evergreen Avenue (Diamond Spring)'),
         ('2025-12-16', 'RES 370-25', '158 apartments and shops, 531 Franklin Avenue'), ('2026-05-05', 'RES 116-26', 'Roche Innovation Center, 340 and 430 Kingsland Street'), ('2026-12-15', 'RES 407-26', 'Sewer metering, Metro Boulevard and Kingsland Street')]
rows = []
for d, m, what in _SV33:
    r = q("select source_file,page_number,description from agenda_items where meeting_date=? and measure_id=? order by 1", d, m); check(f'{m} is a State sewer item', bool(r) and bool(re.search('treatment works', r[0][2], re.I)), True); rows.append((d, m, what, r[0][0], r[0][1]))
save('state_sewer_votes.csv', ['meeting', 'resolution', 'what_it_was_for', 'agenda_file', 'page'], rows)
check('every State sewer item on an agenda since 2010', sorted({m for m, in q("select measure_id from agenda_items where meeting_date>='2010' and description like '%treatment works%'")}), sorted(r[1] for r in rows))
check('State water permit items on an agenda', q("select count(*) from agenda_items where description like '%water permit%' or description like '%safe drinking water%' or description like '%water allocation%' or description like '%water connection permit%' or description like '%BWSE%'")[0][0], 0)

# 8. the 2019 water model: 15 payments that add up to the full contract
_pm33 = q("select meeting_date,po_number,amount,source_file,page_number from payments where po_number='19-03438' and vendor like 'PENNONI%' order by 1")
save('water_model_payments.csv', ['paid_on', 'order_number', 'amount', 'file', 'page'], [(d, po, f'{a:.2f}', f, p) for d, po, a, f, p in _pm33])
check('water model paid in full', (len(_pm33), round(sum(r[2] for r in _pm33), 2), _pm33[0][0], _pm33[-1][0]), (15, 92500.0, '2020-05-05', '2023-12-05'))
packet('2019-11-07_resolution', 23, 'will be reimbursed by escrow accounts set up by each respective developer of the property'); packet('2019-11-07_resolution', 23, 'preparing a hydraulic model and analysis of the Nutley Water System'); packet('2019-11-07_minutes', 5, 'to see what it would take to get off North Water')
packet('2023-03-07_resolution', 1, 'establish an appropriate rate schedule for the next five years'); packet('2023-06-23_news_17458', 1, 'examining our ability to access other sources of water'); packet('2024-06-21_news_19526', 1, 'examining our ability to access other sources of water')

# 9. bills from the City of Newark for the homes it supplies
_nk33 = q("select meeting_date,po_number,amount,source_file,page_number from payments where vendor like 'CITY OF NEWARK%WATER%' order by 1,2")
save('newark_water_bills.csv', ['paid_on', 'order_number', 'amount', 'file', 'page'], [(d, po, f'{a:.2f}', f, p) for d, po, a, f, p in _nk33])
_ny33 = {y: round(sum(r[2] for r in _nk33 if r[0][:4] == y), 2) for y in ('2021', '2022', '2023', '2024', '2025', '2026')}
check('Newark bills', (len(_nk33), _ny33, [r[2] for r in _nk33[-5:]]), (101, {'2021': 118593.56, '2022': 99022.36, '2023': 44887.38, '2024': 52508.98, '2025': 54062.07, '2026': 33462.64}, [1450.72, 30.84, 30.84, 30.84, 31.76]))
packet('2019-08-20_minutes', 13, 'There are 436 homes of our approximate 8,000 residents that receive Newark water')

# 10. Badger meters: bid once, then bought without bids
rows = []
for d, m, seller, a, how, pre, p, w in [('2009-01-20', 'number not read', 'L/B Water Service', '', 'Bids opened December 30, 2008; lowest bidder', '2009-01-20_minutes', 20, 'was the lowest bidder'), ('2009-12-15', 'RES 315-09', 'L/B Water Service', 19637.00, 'Purchase approved; method not stated on the agenda', '2009-12-15_agenda', 2, '$19,637.00'),
        ('2010-08-03', 'RES 201-10', 'L/B Water Service', 30000.00, 'Bids opened July 13, 2010; lowest bidder', '2010-08-03_minutes', 3, 'was the lowest bidder'), ('2011-08-16', 'RES 169-11', 'Badger Meter', 1671850.00, 'Bids advertised for June 21, 2011; town-wide replacement', '2011-08-16_minutes', 115, '$1,671,850.00'),
        ('2026-04-21', 'RES 99-26', 'Badger Meter', 83040.00, 'No bids: called proprietary', '2026-04-21_resolution', 13, 'can only be provided by Badger Meter, Inc.'), ('2026-11-05', 'RES 329-26', 'Badger Meter', 88059.20, 'No bids: called proprietary', '2026-11-05_resolution', 36, 'can only be provided by Badger Meter, Inc.')]:
    rows.append((d, m, seller, f'{a:.2f}' if a else 'by the unit', how, found(pre, p, w), p))
save('badger_meter_purchases.csv', ['meeting', 'resolution', 'seller', 'amount', 'how_it_was_bought', 'file', 'page'], rows)
for d, m, a in (('2026-04-21', 'RES 99-26', '83,040.00'), ('2026-11-05', 'RES 329-26', '88,059.20')): check(f'{m} amount', any(a in flat(t) for t, in q("select text from pages where source_file like ?", d + '_resolution%')), True)
check('two no-bid meter orders', round(83040 + 88059.20, 2), 171099.20)

# 11. what officials said about water, tested against the bills, the audits and the State's sheet
_CL33 = [
 ('2018-03-20', 'Scarpelli', 'we had a decrease in consumption that we normally don\'t have', '2018-03-20_minutes', 68, 'In 2017 water delivered fell 2.4%. Water billed fell 6.2%.', 'Partly right'),
 ('2018-12-04', 'Scarpelli', 'since our consumption has gone down, our revenue has gone down', '2018-12-04_minutes', 10, 'Nine 2018 bills on hand that night show 858.91 million gallons delivered, up 7.0% from 802.54 in the same months of 2017.', 'Records say otherwise'),
 ('2018-12-04', 'Scarpelli', 'Our consumption has gone down from 4,173,100 cubic feet of water', '2018-12-04_minutes', 10, 'That number matches dollars, not water: $4,173,271.28 was collected in 2015.', 'Records say otherwise'),
 ('2018-12-04', 'Evans', "actual consumption is less -- it's actually declined now", '2018-12-04_minutes', 16, 'Same nine bills: deliveries were up 7.0%.', 'Records say otherwise'),
 ('2018-12-04', 'Scarpelli', 'our revenue has decreased from 4.3 million in 2005', '2018-12-04_minutes', 10, 'The $3.7 million covered part of 2018. The full year came to $3,983,533.14. Collections in 2007, the earliest year on file, were $3,288,074.60.', 'Overstated'),
 ('2018-12-04', 'Scarpelli', "The rate hasn't changed", '2018-12-04_minutes', 14, 'True of the price per cubic foot. The new fee added $36 a year to every bill, 44% more for the smallest users.', 'True but incomplete'),
 ('2019-03-05', 'Scarpelli', "over the last four years we've lost a million dollars in revenue", '2019-03-05_minutes', 26, 'Collections fell $381,878.26, or 8.7%, from 2014 to 2018.', 'Overstated'),
 ('2019-03-05', 'Scarpelli', "it doesn't seem like we're bringing in less water", '2019-03-05_minutes', 27, 'Right: deliveries rose in 2018.', 'Right'),
 ('2019-09-17', 'Scarpelli', 'we were able to find some unaccounted water through leak detection', '2019-09-17_minutes', 42, 'No amount was given. By the bills, at least 32.3% of water still went unbilled in 2020 and 38.9% in 2025.', 'No figure given'),
 ('2019-11-07', 'Scarpelli (resolution)', 'will be reimbursed by escrow accounts set up by each respective developer of the property', '2019-11-07_resolution', 23, 'The $92,500 was paid from water funds. I found no developer repayment in the water pages of six audits.', 'Not found'),
 ('2021-10-05', 'Evans', 'which is mainly water pipeline relining and various equipment, including a vehicle', '2021-10-05_minutes', 16, 'Of $285,000 approved, $231,718.60 was unspent at the end of 2025. $185,000 of it was for main linings.', 'Mostly not done'),
 ('2021-11-16', 'Township post', 'The request for a water interconnect in case of water supply issues (Prism has failed to provide this)', '2021-11-16_news_13763', 1, 'No later mention found in the records on file.', 'Unanswered'),
 ('2022-11-01', 'Scarpelli', 'We are not at our maximum water capacity at the present time.', '2022-11-01_minutes', 54, 'The State counts 1,211.833 million gallons in 2021 against a limit of 1,095, and August 2022 as the peak month, 120.952 against 111.6.', 'Records say otherwise'),
 ('2026-04-21', 'Scarpelli (resolution)', 'is proprietary in nature and can only be provided by Badger Meter, Inc.', '2026-04-21_resolution', 13, 'Another seller, L/B Water Service, was the low bidder for Badger meters in 2008 and 2010.', 'Earlier records say otherwise')]
for d, who, w, pre, p, got, res in _CL33: packet(pre, p, w)
save('water_claims_checked.csv', ['date', 'who', 'what_was_said', 'file', 'page', 'what_the_records_show', 'result'], [(d, who, w, found(pre, p, w), p, got, res) for d, who, w, pre, p, got, res in _CL33])
_n33 = {r: sum(x[6] == r for x in _CL33) for r in {x[6] for x in _CL33}}
check('water claims', (len(_CL33), _n33['Records say otherwise'], _n33['Overstated']), (14, 4, 2))
check('2017 against 2016', (round(100 * (1087.37 / 1114.14 - 1), 1), round(100 * (4039454.03 / 4304710.64 - 1), 1)), (-2.4, -6.2)); check('fee on the smallest bill', round(100 * 36 / (4 * 20.24)), 44)
check('mayor\'s numbers match dollars', (_c33[2015], _c33[2017]), (4173271.28, 4036881.65))
# the other exchanges quoted in the report
for pre, p, w in [('2018-12-04_minutes', 16, 'I have to attribute most of'), ('2018-12-04_minutes', 17, "we're doing pretty well with that"), ('2018-12-04_minutes', 17, 'Probably been leaking a while before it surfaced'), ('2018-12-04_minutes', 15, 'we pay a wheeling fee to Passaic Valley based on consumption'), ('2019-03-05_minutes', 27, "We're just billing less."), ('2019-03-05_minutes', 27, 'unaccounted for water?'),
        ('2019-03-05_minutes', 28, 'the question then becomes why is that difference coming'), ('2019-03-05_minutes', 29, "That suggests there's a metering problem."), ('2019-03-05_minutes', 131, '3 million gallons a day that is our allocation'), ('2019-03-05_minutes', 131, "that's what they consider your allocation"), ('2011-12-05_minutes', 29, "since you guys don't pay for water, but we're paying for it on the other end"),
        ('2018-02-20_minutes', 23, 'relative the existing water supply'), ('2026-06-03_planning', 3, 'how the water demand for the data center'), ('2025-07-30_planning', 5, 'Bureau of Water Safety Engineering'), ('2026-10-06_minutes', 59, 'Who gets water priority? What happens in a drought?'), ('2026-10-06_minutes', 55, 'water use, electricity consumption'), ('2019-01-15_report_Multi', 4, 'could prove to be problematic should additional units'),
        ('2017-02-21_minutes', 8, 'about 99.5 percent done with our water meter installation'), ('2023-12-06_planning_board_Planning_Board_minutes', 2, '14,325'), ('2010-08-03_minutes', 3, 'was the lowest bidder priced at 5/8'), ('2010-06-15_agenda', 2, 'Badger Water Meters'), ('2011-05-17_agenda', 2, 'Supply Water Meters'), ('2014-05-06_minutes', 9, 'we have a wheeling charge')]: packet(pre, p, w)
_dw33 = '2023-12-06_planning_board_Planning_Board_attachment_Diamond'
for p, w in [(1, 'NUTLEY WATER DEPARTMENT'), (2, 'The applicant shall be the Public Water System and not a developer'), (7, 'the application package will be returned'), (8, 'firm source capacity and allocation analysis')]: packet(_dw33, p, w)
packet('2025-07-01_attachment_Kingsland_Street_Redevelopment_Plan', 32, 'extensive transportation and utility infrastructure')

# 12. two hand-made tables from State pages: recheck their sums and rankings
_WL33 = rd(os.path.join(HERE, 'data', 'state_water_loss.csv')); _ES33 = rd(os.path.join(HERE, 'data', 'essex_water_supply.csv'))
check('State water loss list', {int(r['year']): (int(r['usable_figures']), float(r['middle_percent_not_billed']), int(r['systems_as_high_or_higher']), r['nutley_listed']) for r in _WL33 if r['year'] in ('2021', '2025')}, {2021: (206, 12.1, 11, 'no'), 2025: (214, 12.9, 9, 'no')})
check('my estimates in that table', {int(r['year']): float(r['nutley_percent_at_least_my_estimate']) for r in _WL33}, {y: _gap33[y][2] for y in range(2019, 2026)}); check('Nutley is in none of the seven years', {r['nutley_listed'] for r in _WL33}, {'no'})
_short33 = lambda k: sorted(r['system'].split()[0] for r in _ES33 if float(r[k]) < 0)
check('short on all three State measures', sorted(set(_short33('daily_surplus_or_shortage')) & set(_short33('monthly_surplus_or_shortage')) & set(_short33('yearly_surplus_or_shortage'))), ['Fairfield', 'Nutley'])
check('Essex supply sheets', (len(_ES33), len(_short33('daily_surplus_or_shortage')), len(_short33('monthly_surplus_or_shortage')), _short33('yearly_surplus_or_shortage')), (19, 9, 6, ['Cedar', 'Fairfield', 'Nutley']))
_nu33 = next(r for r in _ES33 if r['system'].startswith('Nutley')); check('Nutley sheet', (round(float(_nu33['yearly_limit_million_gallons']) - float(_nu33['yearly_demand_million_gallons']), 3), round(3.6 - 3.902, 3), round(111.6 - 120.952, 3)), (-116.833, -0.302, -9.352))
check('the 20% cushion is already in the daily and monthly limits, not in the yearly one', ('includes 120% overdraft provision' in _nu33['state_engineers_comment'], round(3.0 * 1.2, 1), round(3.6 * 31, 1), 3 * 365), (True, float(_nu33['firm_capacity_million_gallons_a_day']), 111.6, 1095))
check('the State\'s yearly demand is the sum of the twelve 2021 bills', (_mg33[2021][1], round(float(_nu33['yearly_demand_million_gallons']), 2), _vol33['23-01824']), (1211.83, 1211.83, 120.95))
check('years over the 1,095 limit by the bills', [y for y in range(2016, 2025) if (1181.70 if y in (2018, 2019) else _mg33[y][1]) > 1095], [2016, 2018, 2019, 2020, 2021, 2022, 2023, 2024])
# 13. words that never turn up again in the records on file
_only33 = lambda w: sorted({f[:10] for f, in q("select distinct source_file from pages where text like ? and source_file like '20%'", f'%{w}%')})
check('files that mention the water model, the rate study and the Accountability Act', (_only33('hydraulic model'), _only33('water rate study'), _only33('Accountability Act')), (['2019-11-07'], ['2023-03-07'], []))

# 14. the budget change of May and June 2026: planned water and sewer increases out, general-budget money in (ZZZZZZZ)
_WS33, _GB33 = 'water and sewer budget', 'general budget'
_SW33 = [
 (_WS33, 'income', 'Operating Surplus Anticipated', 31730.67, 350000.00, 3), (_WS33, 'income', 'Water Rents', 4415000.00, 4283877.06, 3), (_WS33, 'income', 'Sewer Rents', 6000000.00, 6015836.14, 3),
 (_WS33, 'income', 'Local Government Rents - Water & Sewer Usage', 0.0, 500000.00, 3), (_WS33, 'income', 'Water Rate Increase', 397146.39, 0.0, 3), (_WS33, 'income', 'Sewer Rents Increase', 305836.14, 0.0, 3),
 (_GB33, 'income', 'Surplus Anticipated', 5250000.00, 5500000.00, 1), (_GB33, 'income', 'Nutley Board of Education - Fiber Optics Cable', 7500.00, 0.0, 1),
 (_GB33, 'spending', 'Group Insurance for Employee', 9899944.00, 9805464.00, 2), (_GB33, 'spending', 'Local Government Rents - Water & Sewer Use', 0.0, 500000.00, 2), (_GB33, 'spending', 'Social Security', 1028000.00, 1003000.00, 2),
 (_GB33, 'spending', 'Unemployment Compensation Insurance', 250000.00, 125000.00, 2), (_GB33, 'spending', 'Group Insurance Plan for Employees', 3035922.00, 3030402.00, 2), (_GB33, 'spending', 'Nutley Board of Education - Fiber Optics Cable', 7500.00, 0.0, 2)]
_r134 = '2026-06-04_resolution_BOC_Resolutions_-_6-4-26'
for b, k, w, a, z, p in _SW33: packet(_r134, p, w + ' ' + ' '.join(f'{x:,.2f}' if x else '-0-' for x in (a, z)) if w not in ('Surplus Anticipated', 'Social Security', 'Water Rents') else f'{a:,.2f}')
_net33 = lambda b, k: round(sum(z - a for bb, kk, w, a, z, p in _SW33 if (bb, kk) == (b, k)), 2)
check('the 2026 change nets out', (_net33(_WS33, 'income'), _net33(_GB33, 'income'), _net33(_GB33, 'spending'), round(67904322.05 - 67661822.05, 2), round(397146.39 + 305836.14, 2)), (0.0, 242500.0, 242500.0, 242500.0, 702982.53))
save('utility_budget_swap_2026.csv', ['budget', 'side', 'line_as_printed', 'before', 'after', 'change', 'file', 'page'], [(b, k, w, f'{a:.2f}', f'{z:.2f}', f'{z - a:.2f}', found(_r134, p, f'{(z or a):,.2f}'), p) for b, k, w, a, z, p in _SW33])
_sl33 = 'undated_financial_2026_Adopted_Municipal_Budget_Presentation_with_Certified'
for p, w in ((16, 'is funded entirely by user rates'), (16, 'and has zero impact on your tax levy'), (16, 'This entire amount has been absorbed in the municipal budget without increasing the cost to taxpayers'), (9, 'Municipal & School W/S Usage 500,000'), (9, 'Municipal levy up $3,147,989 (+7.2%)'), (17, 'There will be no rate increase for 2026')): packet(_sl33, p, w)
packet('2024-06-18_ordinance_BOC_Ord_3553', 3, 'Commercial $10.00 $105.00 $52.50'); packet('2024-06-18_ordinance_BOC_Ord_3553', 3, 'Residential $5.76 $53.00 $26.50')
_own33 = [round(500000 / (45.94 + s) * _GAL33 / 1000, 1) for s in (105, 53)]
check('what $500,000 of water and sewer use would be, in million gallons, and its share of the 2025 gap', (_own33, [round(100 * x / 447.3, 1) for x in _own33]), ([24.8, 37.8], [5.5, 8.5]))

# 15. the yearly project plans: every year since 2008, and the two blank ones (AAAAAAAA)
_YP33 = [(2008, 'Adopted_Municipal_Budget_3', 67, 1356000.00, ''), (2009, 'Adopted_Municipal_Budget_7', 61, 1743500.00, 'eye'), (2010, 'Adopted_Municipal_Budget_1', 60, 1095000.00, 'eye'), (2011, 'Introduced_Municipal_Budget_d', 60, 2133000.00, ''), (2012, 'Adopted_Municipal_Budget_with', 62, 1565500.00, ''),
 (2013, 'Adopted_Municipal_Budget_f', 66, 2921700.00, ''), (2014, 'Adopted_Municipal_Budget_3', 63, 3507000.00, ''), (2015, 'Adopted_Municipal_Budget_7', 62, 2996830.00, 'eye'), (2016, 'Adopted_Municipal_Budget_b', 61, 1814500.00, ''), (2017, 'Adopted_Municipal_Budget_9', 61, 1853600.00, ''), (2018, 'Introduced_Municipal_Budget_5', 61, 2714580.00, ''),
 (2019, 'Adopted_Municipal_Budget_9', 61, 2355000.00, ''), (2020, 'Adopted_Municipal_Budget_1', 119, 3169964.00, ''), (2021, 'Adopted_Municipal_Budget_a', 154, 2682027.00, ''), (2022, 'Adopted_Municipal_Budget_4', 92, 0, ''), (2023, 'Adopted_Municipal_Budget_6', 106, 0, ''), (2024, 'Adopted_Municipal_Budget_c', 97, 4827479.68, ''), (2025, 'Adopted_Municipal_Budget_b', 89, 9259000.00, ''), (2026, 'Adopted_Municipal_Budget_7', 83, 11749568.00, '')]
_ch33 = {}
for d, m in q("select distinct meeting_date,measure_id from agenda_items where measure_id like 'RES %' and (description like '%capital budget%' or description like '%capital program%') order by 1"): _ch33.setdefault(int(d[:4]), []).append(f'{m} ({d})')
out = []
for y, b, p, tot, how in _YP33:
    f = [x for x in FILES if x.startswith(f'undated_financial_{y}_{b}')]; check(f'{y} budget on file', len(f), 1)
    if tot and not how: check(f'{y} plan total', f'{tot:,.2f}' in page(f[0], p), True)
    if how: check(f'{y} plan page has projects', len(re.findall(r'\d{1,3},\d{3}', page(f[0], p))) > 6, True)
    out.append((y, f'{tot:.2f}' if tot else 'blank', '; '.join(_ch33.get(y, [])) or 'none found', ('Total read from the page image; the scan garbles it. ' if how else '') + ('First version of the budget; the final one is not on file. ' if b.startswith('Intro') else ''), f[0], p))
save('project_plans_by_year.csv', ['year', 'plan_total', 'votes_that_changed_the_plan', 'note', 'file', 'page'], out)
check('only two years are blank, and neither has a vote changing the plan', ([r[0] for r in out if r[1] == 'blank'], [y for y in (2022, 2023) if y in _ch33]), ([2022, 2023], []))
_blank33 = [(f, p, t) for f, p, t in q("select source_file,page_number,text from pages where (source_file like 'undated_financial_2022_%Municipal_Budget%' or source_file like 'undated_financial_2023_%Municipal_Budget%') and (text like '%Current Year Action%' or text like '%6 YEAR CAPITAL PROGRAM%')")]
check('no amount on any plan page of any 2022 or 2023 version', (len({f for f, p, t in _blank33}) >= 5, sum(len(re.findall(r'\d{1,3},\d{3}', t)) for f, p, t in _blank33)), (True, 0))
packet('undated_financial_2022_Adopted_Municipal_Budget', 89, 'reflect the estimated needs for the Township of Nutley for the years 2022 through 2027'); packet('undated_financial_2023_Adopted_Municipal_Budget', 103, 'reflect the estimated needs for the Township of Nutley for the years 2023 through 2028')
check('law on project plans', 'only after the adoption of a capital budget and in accordance with such budget' in law('N.J.S.A. 40A:4-44'), True)
_PR33 = [('2022-01-18', 'ORD 3484', 'Chestnut Street roadway', 461269.00, 'State grant', 'before the 2022 budget'), ('2022-03-01', 'ORD 3487', 'Technology', 302000.00, 'Capital Improvement Fund', 'before the 2022 budget'), ('2023-05-02', 'ORD 3513', 'Technology', 134000.00, 'Capital Improvement Fund', 'before the 2023 budget'),
 ('2023-08-01', 'ORD 3519', 'School buildings, facilities and fields', 600000.00, 'Capital Improvement Fund', 'after it'), ('2023-08-15', 'ORD 3523', 'Water improvements', 288750.00, 'Bonds or notes', 'after it'), ('2023-08-15', 'ORD 3524', 'Various improvements', 2073750.00, 'Bonds or notes, plus $103,850 from the Capital Improvement Fund', 'after it'),
 ('2023-09-05', 'ORD 3527', 'School buildings, facilities and fields', 450000.00, 'Capital Improvement Fund', 'after it'), ('2023-10-03', 'ORD 3528', 'Vreeland Avenue roadway', 532772.00, 'State grant', 'after it'), ('2023-12-19', 'ORD 3535', 'Owens Park', 1028755.00, 'State grant', 'after it')]
out = []
for d, m, w, a, s, k in _PR33:
    if m != 'ORD 3523': in_audit(int(d[:4]), d[5:7] + '/' + d[8:] + '/' + d[2:4], a)
    V = q("select commissioner,vote from votes where measure_id=? and meeting_date=? and action='adoption'", m, d); check(f'{m} vote', len({c for c, v in V}), 5)
    out.append((d, m, w, f'{a:.2f}', s, k, sum(v == 'AYE' for c, v in V), '; '.join(sorted(c.title() for c, v in V if v != 'AYE')) or 'none'))
save('projects_approved_2022_2023.csv', ['adopted', 'ordinance', 'what_for', 'amount', 'paid_from', 'before_or_after_that_years_budget', 'ayes', 'absent_or_not_voting'], out)
check('projects approved after the 2023 budget, bond ordinances among them, all of 2023, and 2022', (sum(x[3] for x in _PR33 if x[5] == 'after it'), sum(x[3] for x in _PR33 if x[4].startswith('Bonds')), sum(x[3] for x in _PR33 if x[0][:4] == '2023'), sum(x[3] for x in _PR33 if x[0][:4] == '2022')), (4974027.0, 2362500.0, 5108027.0, 763269.0))
for y, p, w in ((2022, 118, '$5,964,908.69'), (2022, 118, '$7,641,227.16'), (2022, 118, '$7,247,015.89'), (2023, 115, '$3,669,397.84')):
    if APDF[y] is None: SKIPPED[0] += 1
    else: check(f'{y} audit p.{p} {w}', w.replace('$', '') in APDF[y].split('\f')[p - 1], True)
check('project money on hand when 2022 began', round(7641227.16 + 7247015.89, 2), 14888243.05)
packet('2023-08-15_ordinance_BOC_Ord_3524', 6, 'showing all detail of the amended capital budget or temporary capital budget and capital program'); packet('2023-07-18_minutes', 12, 'part of our ongoing capital and management program so that we do this every year')
check('2022 and 2023 budgets were adopted', sorted({(m, d) for m, d in q("select measure_id,meeting_date from agenda_items where measure_id in ('RES 167-22','RES 141-23') and description like 'Final Adoption%'")}), [('RES 141-23', '2023-06-20'), ('RES 167-22', '2022-06-07')])

# 16. water lines in the yearly plans, and the $7 million added in June 2025 (SSSSSSS)
_CP33 = [(2015, 'final', 'Purchase of Water Main Linings', 500000, 'that year', 'undated_financial_2015_Adopted_Municipal_Budget', 62), (2016, 'final', 'Purchase of Water Main Linings', 150000, 'that year', 'undated_financial_2016_Adopted_Municipal_Budget', 61), (2017, 'final', 'Water Distribution System Upgrade', 150000, 'that year', 'undated_financial_2017_Adopted_Municipal_Budget', 61),
 (2018, 'first', 'Water Improvements', 256600, 'that year', 'undated_financial_2018_Introduced_Municipal_Budget', 61), (2019, 'final', 'Water Main Lining', 175000, 'that year', 'undated_financial_2019_Adopted_Municipal_Budget', 61), (2020, 'final', 'Water Main Linings', 175000, 'that year', 'undated_financial_2020_Adopted_Municipal_Budget', 112), (2021, 'final', 'Water Main Linings', 175000, 'that year', 'undated_financial_2021_Adopted_Municipal_Budget', 147),
 (2024, 'final', 'WATER MAIN IMPROVEMENTS', 150000, 'that year', 'undated_financial_2024_Adopted_Municipal_Budget', 95), (2025, 'first', 'PUMP STATION PROJECT', 2000000, 'that year, from the Capital Improvement Fund', 'undated_financial_2025_Introduced_Municipal_Budget', 83), (2025, 'first', 'WATER INFRASTRUCTURE, VEHICLES AND EQUPMENT', 225000, 'that year', 'undated_financial_2025_Introduced_Municipal_Budget', 84),
 (2025, 'final', 'LEAD SERVICE LINE REPLACEMENT', 1000000, 'future years', 'undated_financial_2025_Adopted_Municipal_Budget', 88), (2025, 'final', 'TRANSMISSION AND DISTRIBUTION MAIN', 1000000, 'future years', 'undated_financial_2025_Adopted_Municipal_Budget', 88), (2025, 'final', 'PUMP STATION PROJECT', 5000000, 'future years', 'undated_financial_2025_Adopted_Municipal_Budget', 88),
 (2026, 'final', 'FIREHYDRANTS REPAIRS AND UPGRADES', 100000, 'that year', 'undated_financial_2026_Adopted_Municipal_Budget_7', 82), (2026, 'final', 'WATER SYSTEM UPDRADES AND IMPROVEMENTS', 100000, 'that year', 'undated_financial_2026_Adopted_Municipal_Budget_7', 82), (2026, 'final', 'PUMP STATIONS', 500000, 'that year', 'undated_financial_2026_Adopted_Municipal_Budget_7', 82),
 (2026, 'final', 'LEAD SERVICE LINE REPLACEMENT', 1000000, '2027', 'undated_financial_2026_Adopted_Municipal_Budget_7', 85), (2026, 'final', 'TRANSMISSION AND DISTRIBUTION MAIN', 1000000, '2027', 'undated_financial_2026_Adopted_Municipal_Budget_7', 85), (2026, 'final', 'PUMP STATION PROJECT', 5000000, '2027', 'undated_financial_2026_Adopted_Municipal_Budget_7', 85)]
for y, v, w, a, k, f, p in _CP33:
    packet(f, p, f'{a:,}.00')
    if y >= 2024: packet(f, p, w)
save('water_capital_plans.csv', ['year', 'version_of_the_budget', 'project_as_printed', 'amount', 'when_it_would_be_paid_for', 'file', 'page'], [(y, v, w, a, k, found(f, p, f'{a:,}.00'), p) for y, v, w, a, k, f, p in _CP33])
check('main lining lines and the $7 million', (sum(x[3] for x in _CP33 if 'Lining' in x[2]), sum(x[3] for x in _CP33 if x[4] == 'future years'), sum(x[3] for x in _CP33 if x[4] == '2027')), (1175000, 7000000, 7000000))
packet('2025-06-17_minutes', 28, 'which is a new requirement by the State of New Jersey'); packet('2025-06-17_minutes', 28, 'This is not a binding commitment of spending')
packet('undated_financial_2025_Adopted_Municipal_Budget', 91, '7,218,000.00'); packet('undated_financial_2026_Adopted_Municipal_Budget_7', 85, '7,000,000.00')
check('law on water systems', 'shall identify the infrastructure improvements to be undertaken in accordance with' in law('N.J.S.A. 40A:4-43') and 'amended 2021, c.184, s.7' in law('N.J.S.A. 40A:4-43'), True)
# the 2026 ordinance has two amounts the other way round from the budget
_o3615 = '2026-06-16_ordinance_BOC_Ord_3615_-_Adopt'
packet(_o3615, 2, 'and the upgrade of the pump stations'); packet(_o3615, 3, 'Totals $1,050,000 $997,500'); packet('2026-06-16_minutes', 22, 'the bulk of those monies go towards the sewer system improvements as well as the water system')
check('ORD 3615 adds up, water share first', (50000 + 100000 + 100000 + 500000, 50000 + 100000 + 100000 + 500000 + 50000 + 250000), (750000, 1050000))
# the 2017 fee ordinance that was never adopted (UUUUUUU)
for p, w in ((9, 'Fourteen dollars and twenty-four cents ($14.24) minimum charge'), (9, 'the Township will assume full cost for the maintenance and repair of the water supply line')): packet('2017-03-07_ordinance_Ord_3352_Intro', p, w)
check('ORD 3352 was never adopted', q("select count(*) from votes where measure_id='ORD 3352' and action='adoption'")[0][0], 0)

# ---- BBBBBBBB: the extra supply Nutley bought from Kearny until 2012, and the 2014 offer
_kc33 = found('2011-03-01_minutes', 96, 'additional two (2) years through 2012')
packet('2011-03-01_minutes', 96, 'has a surplus of potable water'); packet('2011-03-01_minutes', 96, 'dated December 5, 2006')
check('RES 44-11 ayes', len(aye('RES 44-11')), 5)
packet('2013-01-03_minutes', 40, 'Town of Kearny Water 0.00')
packet('2014-05-06_minutes', 10, 'you actually could increase your allocation from North Jersey directly')
packet('2014-05-06_minutes', 10, "it's take or pay"); packet('2014-05-06_minutes', 10, 'letters went out to all the Wanaque South communities')
packet('2014-05-06_minutes', 11, 'not allocation, just actual Wanaque South water')
packet('2013-03-19_minutes', 71, 'That has not been done since 2007')
# year: page and amounts in that year's audit (Kearny, North Jersey, Passaic Valley delivery), delivery price that fits every bill, audit page and amount of water billed
_KY33 = [(2010, 45, 242365.48, 1224619.08, 431619.66, 417.90, 112, 3795081.18), (2011, 42, 241497.32, 1218963.00, 443411.52, 438.80, 109, 3678621.36),
         (2012, 43, 233242.12, 1218962.72, 470662.99, 460.74, 108, 3803268.44), (2013, 43, 0.0, 1209474.52, 559215.35, 479.17, 110, 4223734.61),
         (2014, 43, 0.0, 1208591.00, 609379.77, 503.13, 111, 4259634.11)]
_ky33 = []
for y, p, k, nj, pv, r, p2, lev in _KY33:
    f = next(x for x in FILES if x.startswith(f'undated_financial_{y}_Audit'))
    for a in (k, nj, pv):
        if a: quote(f, p, f'{a:,.2f}')
    quote(f, p2, f'{lev:,.2f}')
    if not k: check(f'no Kearny purchase in the {y} audit', bool(re.search('Kea[rm]n?y', page(f, p))), False)
    _ky33.append((y, k or '', nj, pv, r, round(pv / r), '' if y == 2013 else round(lev / (35.98 if y < 2013 else 40.48) * _GAL33 / 1000), f, p, p2))
save('kearny_water_supply.csv', ['year', 'paid_to_kearny_for_water', 'paid_to_north_jersey_for_water', 'paid_to_passaic_valley_for_delivery', 'delivery_price_per_million_gallons',
     'million_gallons_delivered_at_most', 'million_gallons_billed_at_most', 'audit_file', 'audit_page', 'audit_page_for_water_billed'], _ky33)
quote(next(x for x in FILES if x.startswith('undated_financial_2009_Audit')), 44, '241,340.20')
check('delivered at most, 2010-2014', [x[5] for x in _ky33], [1033, 1011, 1022, 1167, 1211])
check('billed at most, 2010-2014', [x[6] for x in _ky33], [789, 765, 791, '', 787])
check('about what Kearny sold, by North Jersey\'s price', round(241497.32 / (1218963.00 / 1095)), 217)
# the older delivery prices fit every bill to the cent: (paid on, page, amount, price year)
_OB33 = [('2010-10-05', 22, 34167.5, 2010), ('2010-11-09', 27, 39884.38, 2010), ('2010-12-07', 90, 31041.61, 2010), ('2010-12-21', 89, 30757.44, 2010), ('2011-02-01', 110,
         30506.7, 2010), ('2011-03-01', 79, 34068.43, 2011), ('2011-04-07', 54, 30132.4, 2011), ('2011-05-03', 43, 37219.02, 2011), ('2011-06-07', 75, 31738.4, 2011),
         ('2011-06-21', 53, 40470.52, 2011), ('2011-08-16', 101, 39276.99, 2011), ('2011-08-16', 101, 42208.17, 2011), ('2011-10-04', 141, 46969.15, 2011), ('2011-10-18', 45,
         37416.48, 2011), ('2011-12-06', 90, 39224.33, 2011), ('2012-03-06', 52, 48833.83, 2012), ('2012-04-03', 77, 34841.16, 2012), ('2012-05-01', 37, 33256.21, 2012),
         ('2012-06-05', 75, 40254.85, 2012), ('2012-10-02', 51, 39006.25, 2012), ('2012-11-08', 38, 34947.13, 2012), ('2012-12-18', 76, 39079.97, 2012), ('2013-01-15', 46,
         25501.96, 2012), ('2013-02-05', 43, 41010.47, 2012), ('2013-03-05', 33, 35626.29, 2013), ('2013-04-02', 30, 41611.12, 2013), ('2013-04-25', 65, 39176.94, 2013),
         ('2013-06-04', 65, 45161.77, 2013), ('2013-07-02', 49, 45410.94, 2013), ('2013-08-06', 75, 48209.29, 2013), ('2013-10-01', 45, 57706.44, 2013), ('2013-10-01', 46,
         56594.77, 2013), ('2013-11-07', 68, 36987.13, 2013), ('2013-12-17', 71, 50034.93, 2013), ('2014-02-18', 35, 46163.24, 2013), ('2014-02-18', 35, 46594.49, 2013),
         ('2014-03-18', 80, 44083.64, 2013), ('2014-04-01', 62, 45422.58, 2014), ('2014-06-10', 83, 47153.34, 2014), ('2014-06-10', 83, 52838.71, 2014), ('2014-07-01', 143,
         49110.52, 2014), ('2014-08-05', 180, 57653.67, 2014), ('2014-08-19', 31, 54116.66, 2014), ('2015-02-03', 154, 58896.4, 2014)]
_op33 = {x[0] % 100 + 2000: x[4] for x in _ky33}
for d, p, a, y in _OB33:
    r = _op33[y]
    if abs(round(r * round(a / r, 2), 2) - a) > .011: bad.append(f'delivery bill {d} {a} does not fit the {y} price')
    packet(d + '_', p, f'{a:,.2f}')
check('older delivery bills', len(_OB33), 44)

# 18. what Nutley's yearly State reports say, beside other systems' (hand-made table; NNNNNNN, QQQQQQQ, SSSSSSS)
_SR33 = {(r['measure_number_on_the_site'], int(r['year'])): r for r in rd(os.path.join(HERE, 'data', 'state_water_reports.csv'))}
check('State reports: planned projects', [(_SR33['123', y]['nutley'], int(_SR33['123', y]['systems_with_a_lower_figure']), int(_SR33['123', y]['systems_listed'])) for y in (2023, 2025)], [('225000', 11, 220), ('225000', 13, 247)])
check('State reports: middle planned amount, 2025', _SR33['123', 2025]['middle_figure'], '4689400')
check('State reports: homes share, and systems with no loss figure', (float(_SR33['126', 2025]['nutley']), int(_SR33['126', 2025]['systems_listed']) - int(_SR33['126', 2025]['of_those_listed_how_many_also_show_a_water_loss_figure'])), (0.86, 60))
check('State reports: no loss figure for Nutley in any year', {_SR33['2', y]['nutley'] for y in range(2019, 2026)}, {'not listed'})
check('State reports: lead and unknown lines', (_SR33['120', 2025]['nutley'], _SR33['121', 2022]['nutley'], _SR33['121', 2025]['nutley'], _SR33['28', 2024]['nutley']), ('109', '3233', '2250', '24'))
# 19. wording used in the report and not checked above
for f, p, w in (('2018-09-18_minutes', 76, 'You admitted that we were at the maximum capacity for water usage'), ('2019-03-05_minutes', 131, 'you said we were already at that limit'), ('2018-12-04_minutes', 13, "it's $1,200. That's the average cost"), ('2018-12-04_minutes', 17, 'it to weather'), ('2019-03-05_minutes', 26, 'analysis')): packet(f, p, w)
check('votes that changed a project plan', sum(len(v) for v in _ch33.values()), 21)
check('held back and released, against the tax money', (round(849565.64 / 280663.25, 2), round(586136.04 / 280663.25, 2)), (3.03, 2.09))
check('water main share by ordinance adds up', sum((169000, 183600, 187250, 185000, 185000, 163750, 160000)), 1233600)

# ---------- thirty-fourth review: FRANKLIN_AVENUE_LAND.md (CCCCCCCC to VVVVVVVV) ----------
import math
# 1. the land. Sizes: the 2016 deed's survey for Lots 28 to 30, the 2025 deed for Lot 37, the State's lot list for the rest. Assessments: the State's list. Prices: the deeds and the State's sales file
_SV34 = [('N', 44, 49, 25, 'W', 150), ('S', 45, 10, 35, 'W', 100), ('N', 44, 49, 25, 'W', 73.39), ('S', 50, 29, 35, 'W', 17.51), ('N', 43, 43, 25, 'W', 54.73), ('N', 53, 18, 35, 'E', 156.49),
         ('S', 36, 41, 25, 'E', 46.96), ('N', 50, 29, 35, 'E', 269.26), ('S', 44, 49, 25, 'E', 86.15), ('S', 45, 10, 35, 'W', 100), ('S', 44, 49, 25, 'E', 100), ('S', 45, 10, 35, 'W', 200)]
_x34, _y34 = [0.0], [0.0]
for ns, dg, mi, se, ew, ln in _SV34:
    a = math.radians(dg + mi / 60 + se / 3600); _x34.append(_x34[-1] + ln * math.sin(a) * (1 if ew == 'E' else -1)); _y34.append(_y34[-1] + ln * math.cos(a) * (1 if ns == 'N' else -1))
_ar34 = abs(sum(_x34[k] * _y34[k + 1] - _x34[k + 1] * _y34[k] for k in range(len(_SV34)))) / 2
check('survey of Lots 28 to 30 closes, and its area', (abs(_x34[-1]) < .02 and abs(_y34[-1]) < .02, round(_ar34)), (True, 64671))
_LOT34 = [  # lots, address, who sold, who bought, date, square feet, land assessment, building assessment, price, deed or State sales file number
 ('28, 29, 30', '529, 535 (rear) and 537 Franklin Avenue', '8 CB Realty, LLC', 'Township', '2016-10-19', 64671, 130600 + 587500 + 370600, 75000 + 35000, 3425000, '2016091833'),
 ('28, 29, 30, 37', 'the same, plus 1 Franklin Terrace', 'Township', 'the redeveloper', '2025-12-05', 64671 + 39700, 130600 + 587500 + 370600 + 683400, 75000 + 35000 + 307900, 4500000, '2026028461'),
 ('32', '525 Franklin Avenue', '525 Franklin Avenue, LLC', 'the redeveloper', '2025-06-30', 50 * 150, 450000, 281700, 800000, '2025043011'),
 ('33', '521 Franklin Avenue', '521 Franklin Associates, LLC', "RB Salt Lake LLC, at the redeveloper's address", '2025-08-21', 41 * 130, 407500, 140500, 990000, '2025054053'),
 ('34', '517 Franklin Avenue', 'M.D.G. Realty Company, LLC', 'the redeveloper', '2025-11-12', 40 * 130, 404000, 301100, 1250000, '2025076473'),
 ('35', '513 Franklin Avenue', 'C.D.G. Realty Company, L.L.C.', 'the redeveloper', '2025-11-12', 40 * 130, 404000, 335300, 1250000, '2025076469')]
save('franklin_land_prices.csv', ['lots_in_block_3100', 'address', 'seller', 'buyer', 'date', 'square_feet', 'land_assessment_now', 'building_assessment_now', 'price', 'price_per_square_foot', 'land_assessment_per_square_foot', 'county_record'],
     [(l, ad, s, b, d, sf, la, bu, f'{pr:.2f}', f'{pr / sf:.2f}', f'{la / sf:.2f}', n) for l, ad, s, b, d, sf, la, bu, pr, n in _LOT34])
_n34 = [sum(x[k] for x in _LOT34[2:]) for k in (5, 6, 7, 8)]; _t34 = _LOT34[1]
check('price per square foot', (round(3425000 / 64671, 2), round(4500000 / 104371, 2), round(5500000 / 104371, 2), round(100 * (4500000 / 104371 / (3425000 / 64671) - 1), 1), round(100 * (5500000 / 104371 / (3425000 / 64671) - 1), 1)), (52.96, 43.12, 52.70, -18.6, -0.5))
check('the four neighbors together', (_n34[0], _n34[3], round(_n34[3] / _n34[0], 2), round(_n34[1] / _n34[0], 2), round(_t34[6] / _t34[5], 2)), (23230, 4290000, 184.67, 71.70, 16.98))
check('price gap against the assessor\'s own gap', (round(_n34[3] / _n34[0] / (4500000 / 104371), 1), round(_n34[1] / _n34[0] / (_t34[6] / _t34[5]), 1)), (4.3, 4.2))
check('price over total assessment', (round(4500000 / (_t34[6] + _t34[7]), 2), round(_n34[3] / (_n34[1] + _n34[2]), 2), 683400 + 307900), (2.05, 1.57, 991300))
check('the 2016 lots\' share of the 2025 price, by area and by assessment', (round(4500000 * 64671 / 104371), round(4500000 * 1198700 / 2190000)), (2788318, 2463082))
for _y34, _v34 in ((2016, '3,619,285,459'), (2025, '5,594,837,941')):
    if APDF[_y34]: check(f'average property value, {_y34} audit', _v34 in APDF[_y34], True)
    else: SKIPPED[0] += 1
check('rise in average property value', round(100 * (5594837941 / 3619285459 - 1), 1), 54.6)
check('apartments and acres', (round((104371 + 23230) / 43560, 2), round(158 / 2.93, 1), int(2.93 * 24), int(64671 / 43560 * 54), int(64671 / 43560 * 24), round(39 / (64671 / 43560))), (2.93, 53.9, 70, 80, 35, 26))
packet('2025-05-06_minutes', 86, "we're selling it for 4.5 million"); packet('2025-05-06_minutes', 86, "The taxpayers didn't lose"); packet('2025-05-06_minutes', 86, "it would've destroyed the business district")
packet('2022-11-01_minutes', 134, 'We have every intention of getting a return on our investment'); packet('2022-11-01_minutes', 134, 'I know him very well and actually sat with him and negotiated the deal'); packet('2022-11-01_minutes', 135, 'give a windfall to any developer')

# 2. how many apartments: what the rule allowed, and what the Board said it had stopped
_AP34 = [('2014-08-05', 'Scarpelli passes on a Planning Board request for a limit', '32 an acre suggested, no limit in force', '2014-08-05_minutes', 21, "We're at nothing. There is no"),
 ('2014-11-06', 'The Board re-adopts the zoning chapter', 'still no limit for buildings that mix shops and apartments', '2014-11-06_minutes', 80, 'shall not apply to a mixed use'),
 ('2015-11-23', 'The Board moves to buy the Ciccolini land', '70 to 80 apartments, no special approval needed', '2015-11-23_minutes', 25, 'they could build those 70 or 80 apartments without a variance'),
 ('2015-12-15', 'The Board buys it', '"So we bought it to stop development?" "Yes, absolutely."', '2015-12-15_minutes', 17, 'So we bought it to stop development? COMMISSIONER EVANS: Yes, absolutely.'),
 ('2018-11-07', 'A limit of 28 an acre is tabled', '28 an acre', '2018-11-07_minutes', 68, "It was re-proposed at 28"),
 ('2019-02-19', 'The Board adopts a limit', '24 an acre', '2019-02-19_minutes', 52, 'motion to amend from 28 units per acre to 24 units per acre'),
 ('2022-11-01', 'The Board adopts the redevelopment plan for this land', '54 an acre', '2022-11-01_minutes', 18, "The maximum density that we're permitting on the site is 54 units to the acre"),
 ('2025-11-12', 'The Planning Board approves the project', '158 apartments on 2.93 acres', '2025-10-15_planning_board_Planning_Board_minutes', 2, '158 residential rental units')]
save('franklin_apartment_limits.csv', ['date', 'what_happened', 'apartments', 'words_on_the_page', 'file', 'page'], [(d, w, a, x, found(pre, p, x), p) for d, w, a, pre, p, x in _AP34])
packet('2014-08-05_minutes', 21, 'they suggested 32 units per acre'); packet('2022-11-01_minutes', 18, 'The underlying zoning permits 24 units to the acre'); packet('2025-10-15_planning_board', 2, 'the property is 2.93 acres')
packet('2022-11-01_minutes', 107, 'We are committed as a board to not allow anywhere near 300 units on that site'); packet('2022-11-01_minutes', 53, 'density is added from our perspective because there is a tremendous amount of requirements')
check('warned to fixed, and bought to fixed, in days', (days('2014-08-05', '2019-02-19'), days('2015-12-15', '2019-02-19')), (1659, 1162))
_ST34 = [('2015-11-23', 'Evans', '70 to 80', '2015-11-23_minutes', 24, 'I need to build 70, 80 apartments here'), ('2019-03-20', 'Evans, to the Planning Board', 'more than 100', '2019-03-20_planning_board', 3, 'who wanted to put up 100+ apartments'),
 ('2022-11-01', 'Evans', 'more than 105', '2022-11-01_minutes', 134, 'planned for over 105 units'), ('2025-05-06', 'Evans', '125', '2025-05-06_minutes', 86, 'going to put 125 units there without a variance')]
save('franklin_stopped_project.csv', ['date', 'who', 'apartments_the_board_says_it_stopped', 'words_on_the_page', 'file', 'page'], [(d, w, a, x, found(pre, p, x), p) for d, w, a, pre, p, x in _ST34])

# 3. affordable housing: what was said about this land, then the fee the Board waived
_AH34 = [('2018-10-16', "The Township's redevelopment lawyer, on the court settlement", '2018-10-16_minutes', 35, 'There is no obligation to zone for affordable housing in any other area in town'),
 ('2018-10-16', 'Township Attorney Genitempo, on why the site sat idle', '2018-10-16_minutes', 77, 'we needed to know what our COAH obligation might be'),
 ('2018-11-07', 'Mayor Scarpelli', '2018-11-07_minutes', 158, "There's pending litigation that prevented that from going forward, and now I'm going to leave it at that"),
 ('2020-03-06', 'Commissioner Evans', '2020-03-06_minutes', 8, "That's been delayed a little bit because of the litigation posture that we took"),
 ('2021-04-20', 'Commissioner Evans', '2021-04-20_minutes', 50, "Because we didn't move on it, we stayed quiet about it"),
 ('2021-04-20', 'Commissioner Evans', '2021-04-20_minutes', 50, 'So the delay of the board was very deliberate'),
 ('2021-04-20', 'Commissioner Evans, on what comes next', '2021-04-20_minutes', 50, 'without a requirement for Affordable Housing'),
 ('2022-11-01', 'Commissioner Evans, as the plan passes', '2022-11-01_minutes', 134, 'we do not have to consider any affordable units requirements that many towns faced. We eliminated that.'),
 ('2025-06-03', 'RES 139-25', '2025-06-03_resolution', 11, 'residential development fees otherwise owed by the Redeveloper for the Franklin Avenue redevelopment project be and hereby are waived')]
save('franklin_affordable_housing.csv', ['date', 'who', 'words_on_the_page', 'file', 'page'], [(d, w, x, found(pre, p, x), p) for d, w, pre, p, x in _AH34])
packet('2021-04-20_minutes', 50, 'which would have included the Ciccolini property'); packet('2021-04-20_minutes', 51, "In the future, don't you think that would have been nice to share with the taxpayers? COMMISSIONER EVANS: Oh, absolutely"); packet('2021-04-20_minutes', 51, "it's been actually repeated for the taxpayers multiple times")
packet('2022-10-04_attachment_Franklin', 19, "The developer shall comply with the Township's affordable housing compliance regulations")
check('affordable homes in the project\'s planning minutes', [f for f in FILES if re.match(r'2025-1[01]-\d\d_planning_board.*minutes', f) and any(re.search('affordable|COAH|low.income', page(f, p), re.I) for p, in q('select page_number from pages where source_file=?', f))], [])
_FEE34 = [('May ask in writing, listing the public benefits', 'A designated redeveloper may apply', 'Applied May 21, 2025', 'yes', '2025-06-03_resolution', 10, 'on May 21, 2025, the Redeveloper submitted an application'),
 ('The Board holds a public hearing on it first', 'shall hold a public hearing thereon', 'The agenda lists it as an ordinary resolution. The minutes show no hearing on it, only a general comment period earlier', 'none found', '2025-06-03_minutes', 34, 'read that by title'),
 ('The Board makes "specific findings regarding public benefits"', 'shall make specific findings regarding public benefits', 'It lists the parking, the park, utilities and cleanup', 'partly', '2025-06-03_resolution', 10, 'the construction of a 5,000 square foot park'),
 ('... "and the impact of tax abatements, if any"', 'and the impact of tax abatements, if any', 'The resolution never mentions the tax exemption voted six months earlier', 'none found', '2025-06-03_resolution', 11, 'the said application be and hereby is approved')]
save('franklin_fee_waiver_steps.csv', ['what_the_boards_rule_asks', 'words_in_ord_3578_page_4', 'what_the_record_shows', 'done', 'file', 'page', 'words_on_the_page'], [(a, b, c, d, found(pre, p, x), p, x) for a, b, c, d, pre, p, x in _FEE34])
for x in ('may apply for a reduction or waiver of residential development fees', 'shall hold a public hearing thereon and shall make specific findings regarding public benefits of the redevelopment project and the impact of tax abatements, if any'): packet('2025-03-04_ordinance_BOC_Ord_3578', 4, x)
packet('2025-02-04_minutes', 21, 'about nine pages'); packet('2025-03-04_minutes', 25, 'rather extensive ordinance'); packet('2025-06-03_minutes', 34, 'Township Code Section 285-4(C)')
_w34 = ' '.join(page(f, p) for f in FILES if f.startswith('2025-06-03_resolution') for p in (10, 11))
check('the waiver names no sum and no tax break', ('$' in _w34, bool(re.search(r'PILOT|abatement|tax exemption|in lieu of tax', _w34, re.I))), (False, False))
check('fee on the land alone, and on the value behind $600,000 of tax', (round((4500000 + 4290000) * .015), round(600000 / .02632, -5), round(600000 / .02632 * .015, -3)), (131850, 22800000.0, 342000.0))
packet('2025-05-06_minutes', 88, 'over $600,000 a year'); check('2024 tax rate', '2.632' in APDF[2024] if APDF[2024] else True, True); SKIPPED[0] += not APDF[2024]; check('waived after the rule passed, in days', days('2025-03-04', '2025-06-03'), 91)

# 4. choosing the redeveloper
_RD34 = [('2021-10-01', 'Proposals are due. Three come in', '2022-11-01_minutes', 133, 'we received three proposals in response to our request for interest'),
 ('2022-11-01', 'The Board adopts the plan. Evans on the three proposals', '2022-11-01_minutes', 133, 'were rejected by the board'),
 ('2022-11-01', 'A resident asks if the three are "completely off the table". The redevelopment lawyer', '2022-11-01_minutes', 108, 'if I may, the answer is yes'),
 ('2022-12-06', 'The Board names one of the three, 4-0, for 120 days', '2022-12-06_resolution', 25, 'Redeveloper (as defined below) responded to such RFP'),
 ('2023-04-05', 'The 120 days end', '2022-12-06_resolution', 26, 'shall automatically terminate, with no notice required'),
 ('2023-09-19', 'The Board asks for a study of the private lots it needs', '2023-09-19_resolution', 33, 'Lots 31, 32, 33, 34, 35, 36, 38, and 39'),
 ('2024-12-03', 'The Board votes the tax exemption, 5-0', '2024-12-03_ordinance_BOC_Ord_3571', 2, 'by Resolution adopted on November 21, 2024, the Township authorized the execution of a redevelopment agreement'),
 ('2024-12-17', 'The Board votes the redevelopment agreement, 4-0', '2024-12-17_resolution', 37, 'authorized to execute and attest, respectively, a Redevelopment Agreement'),
 ('2025-03-28', 'The agreement is signed', '2025-08-19_resolution', 17, 'was executed by the Redeveloper and the Township on March 28, 2025'),
 ('2025-08-19', 'A Board resolution says the 2022 naming had lapsed', '2025-08-19_resolution', 16, 'expired and automatically terminated')]
save('franklin_redeveloper_timeline.csv', ['date', 'what_happened', 'words_on_the_page', 'file', 'page'], [(d, w, x, found(pre, p, x), p) for d, w, pre, p, x in _RD34])
check('days between the steps', (days('2022-11-01', '2022-12-06'), (dt.date(2022, 12, 6) + dt.timedelta(120)).isoformat(), days('2023-04-05', '2025-03-28'), days('2022-12-06', '2025-03-28'), days('2023-04-05', '2024-12-03'), days('2024-12-03', '2024-12-17')), (35, '2023-04-05', 723, 843, 608, 14))
packet('2022-11-01_minutes', 109, 'not only to vet potential redevelopers'); packet('2022-10-04_minutes', 23, 'there will be an opportunity to then select a redeveloper'); packet('2022-10-04_attachment_Franklin', 15, 'at the sole discretion of the Township Commissioners')
check('RES 356-22 vote', sorted(q("select commissioner,vote from votes where measure_id='RES 356-22'")), [('EVANS', 'ABSENT'), ('KELLY', 'AYE'), ('PETRACCO', 'AYE'), ('SCARPELLI', 'AYE'), ('TUCCI', 'AYE')])

# 5. the tax exemption, and the votes that name the land
for x in ('Proposed PILOT Terms', 'would not be feasible in its intended scope but for the provision of financial assistance'): packet('2024-12-03_ordinance_BOC_Ord_3571', 3, x)
packet('2024-12-03_ordinance_BOC_Ord_3571', 3, 'subject to additions, deletions, modifications, or revisions deemed necessary'); packet('2024-12-03_ordinance_BOC_Ord_3571', 4, 'The Mayor is hereby authorized to determine all matters and terms in connection with the financial agreement'); packet('2024-12-03_ordinance_BOC_Ord_3571', 4, 'Director of the Division of Local Government Services')
packet('2025-11-06_planning_board', 4, "municipalities can be surprised on the rents that we're going to achieve, and through your pilot program")
check('November 21, 2024: no redevelopment agreement on the agenda or in the packet', [f for f in FILES if re.match(r'2024-11-21_(agenda|resolution|minutes)', f) and any(re.search(r'execution of a redevelopment agreement|Town Center Redevelopers', page(f, p), re.I) for p, in q('select page_number from pages where source_file=?', f))], [])
_VT34 = [('ORD 3326', '2015-12-15', 'Buy the Ciccolini land', '4-0, Rogers absent', '28, 29, 30', '2015-12-15_minutes', 36, ''), ('RES 286-20', '2020-12-01', "Declare the Township's four lots a redevelopment area", '5-0', '28, 29, 30, 37', '2020-12-01_resolution', 8, ''),
 ('ORD 3486', '2022-02-15', 'First redevelopment plan', '5-0', '', '2022-02-15_minutes', 39, ''), ('ORD 3501', '2022-11-01', 'Second plan, 54 apartments an acre', '4-0, Tucci absent', '', '2022-11-01_minutes', 140, ''),
 ('RES 356-22', '2022-12-06', 'Name the redeveloper', '4-0, Evans absent', '31 to 36 and 38 (private)', '2022-12-06_resolution', 26, ''), ('RES 217-23', '2023-09-19', 'Ask the Planning Board to study eight private lots', '5-0', '31 to 36, 38, 39', '2023-09-19_resolution', 33, 'Lots 31, 32, 33, 34, 35, 36, 38, and 39'),
 ('not found', '', 'Declare those private lots a redevelopment area', 'no vote found', '31 to 36, 38, 39', '', '', ''), ('ORD 3571', '2024-12-03', 'Approve the tax exemption', '5-0', '', '2024-12-03_ordinance_BOC_Ord_3571', 5, ''),
 ('RES 382-24', '2024-12-17', 'Approve the redevelopment agreement and the $4.5 million price', '4-0, Tucci absent', '28, 30, 32, 33, 34, 35, 37 (not 29)', '2024-12-17_resolution', 37, 'Block 3100, Lots 28, 30, 32, 33, 34, 35 and 37'),
 ('RES 139-25', '2025-06-03', 'Waive the housing fee', '5-0', '', '2025-06-03_resolution', 11, ''), ('RES 212-25', '2025-08-19', 'Change the project schedule', 'posted copy shows no vote', '28, 30, 32, 33, 34, 35, 37 (not 29)', '2025-08-19_resolution', 17, 'Block 3100, Lots 28, 30, 32, 33, 34, 35 and 37'),
 ('RES 118-26', '2026-05-05', "Approve a developer's agreement for work outside the site", '5-0', '28, 30, 32, 33, 34, 35, 37 (not 29)', '2026-05-05_resolution', 19, 'Block 3100, Lots 28, 30, 32, 33, 34, 35 and 37')]
rows = []
for m, d, w, v, l, pre, p, x in _VT34:
    f = (found(pre, p, x) if x else next((y for y in sorted(FILES) if y.startswith(pre)), '')) if pre else ''
    if re.match(r'\d-0', v):
        got = collections_c34 = {}
        for c, b in q("select commissioner,vote from votes where measure_id=? and action='adoption'", m): got.setdefault(b, set()).add(c)
        check(f'{m} vote', (len(got.get('AYE', ())), len(got.get('ABSENT', ()))), (int(v[0]), 1 if 'absent' in v else 0))
    rows.append((m, d, w, v, l, f, p))
save('franklin_votes.csv', ['measure', 'date', 'what_it_did', 'vote', 'lots_it_names', 'file', 'page'], rows)
_RP34 = set()   # every resolution number printed on a resolution, agenda or minutes page of 2024
for f, t in q("select source_file,text from pages where source_file glob '202[45]*'"): _RP34 |= {int(n) for n in re.findall(r'\b(\d{1,3})-24\b', t or '')}
check('2024 resolution numbers printed nowhere, from the study to the agreement', [n for n in range(1, 383) if n not in _RP34], [73, 102, 143, 158, 159, 174, 175, 194, 229, 230, 239, 240, 260, 272, 303, 328])
for f in FILES:   # no Board paper after the study declares the private lots a redevelopment area
    if re.match(r'(2023-(09-(2|3)|1)|2024-)\d*', f) and re.search('resolution|agenda', f):
        for p, t in q("select page_number,text from pages where source_file=? and text like '%3100%'", f):
            if re.search(r'(designat|declar|determin)\w* (the|that|certain)[^.]{0,160}area in need of redevelopment', flat(t), re.I) and '382-24' not in flat(t) and 'authorizing the planning board' not in flat(t).lower(): bad.append(f'possible designation vote: {f} p.{p}')
for x in ('Nutley Town Center Redevelopers', 'recommended that the properties'): packet('2024-12-17_resolution', 37, x)

# 6. where the $4.5 million shows
def _aud34(y, label, *words):
    if APDF[y] is None: SKIPPED[0] += 1; return
    t = re.sub(r'\s+', ' ', APDF[y]); check(label, [w for w in words if w not in t], [])
_AFS34 = next(f for f in FILES if f.startswith('undated_financial_2025_Annual_Financial_Statement')); _BD34 = sorted(f for f in FILES if re.match(r'undated_financial_2026_(Adopted|Introduced)_Municipal_Budget', f))
_AU34 = next(f for f in FILES if f.startswith('undated_financial_2025_Audit'))
_SM34 = [("The Township's year-end statement", _AFS34, 7, '29,259,423.31', 'cash'), ("The Township's year-end statement", _AFS34, 8, 'SALE OF MUNICIPAL ASSETS 66,550.00', 'money held from land sales'),
 ('The audit', _AU34, 12, '33,759,531.26', 'cash'), ('The audit', _AU34, 13, 'Sale of Municipal Assets 4,566,657.95', 'money held from land sales'), ('The audit', _AU34, 74, 'closed on December 7, 2025', 'why: cash held in escrow'), ('The audit', _AU34, 89, '4,500,107.95', 'amount added')] + [
 ('2026 budget, ' + ('adopted' if 'Adopted' in f else 'as amended' if 'Amended' in f else 'introduced'), f, p, '29,259,423.31', 'cash') for f in _BD34 for p, in q("select page_number from pages where source_file=? and text like '%29,259,423.31%'", f)]
for a, f, p, x, w in _SM34: quote(f, p, x)
save('franklin_sale_money.csv', ['record', 'what_it_shows', 'words_on_the_page', 'file', 'page'], [(a, w, x, f, p) for a, f, p, x, w in _SM34])
check('the gap is the sale price', (round(33759531.26 - 29259423.31, 2), round(4566657.95 - 66550, 2), len(_SM34)), (4500107.95, 4500107.95, 9))

# 7. the owner of 513 and 517 Franklin, and gifts
_SG34all = q("select contribution_date,recipient,amount,employer from campaign_contributions where upper(contributor) like '%GELTRUDE%' order by 1,2")
check('gifts by the seller of 513 and 517, and who got them in 2023 and 2024', (len(_SG34all), sum(x[2] for x in _SG34all), len({x[1] for x in _SG34all if x[0] >= '2023'}), sum(x[2] for x in _SG34all if x[0] >= '2023')), (14, 8400.0, 5, 3000.0))
def _five34(a, b):   # words in a donor's or employer's name that reach all five members
    d = {}
    for n, e, m in q("select upper(contributor),upper(coalesce(employer,'')),member_key from campaign_contributions where contribution_date between ? and ?", a, b):
        for w in set(re.findall(r'[A-Z]{5,}', n + ' ' + e)): d.setdefault(w, set()).add(m)
    return sorted(w for w, s in d.items() if len(s) == 5 and w != 'NUTLEY')
check('names reaching all five members, by election', [_five34(f'{y}-01-01', f'{y + 1}-12-31') for y in (2011, 2015, 2019, 2023)], [[], [], [], ['GELTRUDE', 'SHOPRITE']])

# 8. the bicycle shop
_BK34 = [('2015-11-23', 'The Board adopts the ordinance to buy it', '2015-11-23_minutes', 60, "We're buying the building for an opportunity to correct the problems that are in the school system"),
 ('2019-10-01', 'Evans: the debt is paid', '2019-10-01_minutes', 40, "There's no debt on that building now, it's completely paid for"),
 ('2025-05-06', 'Evans: why it was bought', '2025-05-06_minutes', 85, 'It was a question of preserving space for the expansion of the school system')]
save('franklin_bike_shop.csv', ['date', 'what_happened', 'words_on_the_page', 'file', 'page'], [(d, w, x, found(pre, p, x), p) for d, w, pre, p, x in _BK34])
packet('2025-05-06_minutes', 85, 'about $12,000')
packet('2025-10-07_resolution', 21, 'in an effort to correct procedural protocols')

# 9. outside law firms and redevelopment advisers
_LF34 = [('Inglesino firm (redevelopment and special counsel)', 'INGLES[I1]NO|NGLESINO'), ('Piro Zinna (Genitempo, Township Attorney to 2022)', r'PIRO ?[,.]? ?Z|\bPIRO\b|GENITEMPO'), ('Scarinci Hollenbeck (labor)', 'CARINCI'), ('Antonelli Kantor', 'ANTONELLI K'), ("O'Toole Scrivo", r'O.?TOOLE ?,? ?SCRIVO|O.?TOOLE FERNANDEZ'),
 ('Hawkins Delafield (bonds)', 'HAWKINS'), ('Genova Burns', 'GENOVA BURN'), ('Gaccione Pomaco', 'GACCIONE'), ('Peyrouton', 'PEYROUTON'), ('McCarter & English', 'MCCARTER'), ('Archer & Greiner', 'ARCHER ?&'), ('Bruno & Ferraro', 'BRUNO AND FERRARO|BRUNO ?& ?FERRARO|BRUNO, ?FERRARO'), ('Stavitsky', 'STAVITSKY')]
_LP34 = {}; _land34 = 0
for d, v, a in q("select meeting_date,vendor,amount from payments where meeting_date>='2016'"):
    u = re.sub(r'\s+', ' ', (v or '').upper())
    for n, p in _LF34:
        if re.search(p, u):
            if n.startswith('Piro') and a > 100000: _land34 += a
            else: _LP34.setdefault(n, {}).setdefault(d[:4], 0); _LP34[n][d[:4]] += a
            break
_YR34 = [str(y) for y in range(2016, 2027)]
_LT34 = {n: round(sum(x.values()), 2) for n, x in _LP34.items()}
save('legal_spending_by_firm.csv', ['firm', *_YR34, 'total'], [(n, *(f'{_LP34[n].get(y, 0):.2f}' for y in _YR34), f'{_LT34[n]:.2f}') for n in sorted(_LT34, key=_LT34.get, reverse=True)])
check('outside law firms', (round(sum(_LT34.values()), 2), _LT34[_LF34[0][0]], round(_land34, 2), round(100 * _LT34[_LF34[0][0]] / sum(_LT34.values())), max(_YR34, key=lambda y: sum(x.get(y, 0) for x in _LP34.values()))), (4652315.56, 2924227.04, 4336229.12, 63, '2025'))
_RA34 = {2016: (270452.52, 49547.48, 189056.48, 75689.71), 2017: (76670.00, 198330.00, 75688.79, 247146.10), 2018: (230462.73, 19537.27, 247124.63, 118521.47), 2019: (231283.31, 18716.69, 218502.14, 161966.75), 2020: (105231.03, 144768.97, 161965.97, 186148.10)}
_RC34 = {y: round(c - (n - l) + p, 2) for y, (c, l, p, n) in _RA34.items()}
_RC34.update({2021: 378212.59, 2022: 522632.07, 2023: 273716.39, 2024: 439795.59})
for y, (c, l, p, n) in _RA34.items(): _aud34(y, f'{y} audit, redevelopment line', f'{c:,.2f}', f'{l:,.2f}')
save('redevelopment_advice_spending.csv', ['year', 'cash_paid_from_the_economic_redevelopment_line'], [(y, f'{v:.2f}') for y, v in sorted(_RC34.items())])
check('redevelopment budget line', round(sum(_RC34.values()), 2), 3062222.52)

# 10. four more streets
packet('2026-08-04_resolution', 31, 'Washington Avenue, Park Avenue, Chestnut Street, and East Centre Street corridors'); packet('2026-08-04_resolution', 31, 'a proposal dated August 3, 2026'); packet('2026-08-04_resolution', 31, '$50,640.00'); packet('2026-08-04_resolution', 31, 'public involvement')

# ---------- thirty-fifth review: OWNERS_SEATS_AND_DISCLOSURES.md (QQQQQQQQ to UUUUUUUU) ----------
# 1. the zoning seat and the heating contractor
_AM35 = q("select meeting_date,po_number,amount,parks_property,public_works,source_file,page_number from payments where replace(upper(vendor),' ','') like '%ADVANCEDMECH%' order by 1,2")
_seat35 = lambda d: 'before the seat' if d < '2021-01-11' else 'on the Zoning Board' if d <= '2024-06-17' else 'after'
_AP35 = {}
for d, po, a, pk, pw, f, p in _AM35: _AP35[_seat35(d)] = round(_AP35.get(_seat35(d), 0) + a, 2)
check('Advanced Mechanical by period', (_AP35, round(sum(_AP35.values()), 2)), ({'before the seat': 371180.28, 'on the Zoning Board': 2558421.80, 'after': 314675.30}, 3244277.38))
_ay35 = {}
for d, po, a, *_ in _AM35: _ay35[d[:4]] = round(_ay35.get(d[:4], 0) + a, 2)
save('zoning_member_firm_by_year.csv', ['year', 'paid_to_advanced_mechanical'], [(y, f'{v:.2f}') for y, v in sorted(_ay35.items())])
_st35 = [r for r in _AM35 if r[1] == '21-02818']
check('storm order', (round(sum(r[2] for r in _st35), 2), len(_st35), [r[2] for r in _st35 if r[0] == '2022-04-05']), (1188205.0, 9, [129250.0]))
save('storm_heating_order.csv', ['bill_list_date', 'order', 'amount', 'running_total', 'file', 'page'], [(r[0], r[1], f'{r[2]:.2f}', f'{sum(x[2] for x in _st35[:i + 1]):.2f}', r[5], r[6]) for i, r in enumerate(_st35)])
for p, x in ((52, 'James Citello'), (53, 'a vendor to the township'), (53, 'through a public bid'), (53, 'I appointed him to the Zoning Board'), (54, 'on a public bid')): packet('2022-04-05_minutes', p, x)
check('Tucci voted yes on the bills that night', q("select vote from votes where meeting_date='2022-04-05' and measure_id like '%BILL%' and commissioner='TUCCI'")[:1], [('AYE',)])
_zp35 = sorted({f[:10] for f, t in q("select source_file,text from pages where source_file like '%Zoning_Board%minutes%' and text like '%Sch%del%'") if re.search(r'\bSch(?:ei|ie)del\b', t)})
check('Zoning Board minutes that print the name', (len(_zp35), _zp35[0], _zp35[1], _zp35[-1]), (38, '2020-10-19', '2021-01-11', '2024-06-17'))
check('no disclosure on file', q("select count(*) from disclosure_statements where filer like '%Scheidel%' or filer like '%Schiedel%'"), [(0,)])
check('gifts from the firm or its president', q("select count(*) from campaign_contributions where upper(contributor||' '||coalesce(employer,'')) like '%SCHEIDEL%' or upper(contributor||' '||coalesce(employer,'')) like '%ADVANCED MECH%'"), [(0,)])

# 2. the insurance agency's new owner
_SE35 = [('2021-02-01', 'The agency joins World Insurance Associates', "World's website", '', ''), ('2021-11-30', 'RES 304-21', 'names only C. Walter Searle', '2021-11-30_resolution', 3), ('2022-11-14', 'RES 324-22', 'names only C. Walter Searle', '2022-11-14_resolution', 10),
 ('2023-10-17', 'RES 237-23', 'names only C. Walter Searle', '2023-10-17_resolution', 19), ('2024-10-15', 'RES 275-24', 'first to name World', '2024-10-15_resolution', 15)]
for d, m, w, pre, p in _SE35[1:]:
    t = ' '.join(page(f, p) for f in FILES if f.startswith(pre)); check(f'{m} names World', bool(re.search('World Ins', t, re.I)), d == '2024-10-15'); packet(pre, p, 'Searle')
check('no Board paper names World before that', [f for f, t in q("select source_file,text from pages where source_file glob '20[0-9][0-9]-*' and source_file<'2024-10-15'") if 'world insurance' in (t or '').lower()], [])
check('days from the sale to the first mention', days('2021-02-01', '2024-10-15'), 1352)
save('insurance_agency_sale.csv', ['date', 'event', 'what_it_says', 'file', 'page'], [(d, m, w, next((f for f in sorted(FILES) if pre and f.startswith(pre)), ''), p) for d, m, w, pre, p in _SE35])

# 3. the forms board members filed
_iso35 = lambda s: '-'.join((s.split('/')[2], s.split('/')[0].zfill(2), s.split('/')[1].zfill(2))) if re.match(r'\d+/\d+/\d{4}$', s or '') else ''
_TM35 = [r for r in sorted(set(q("select p.agency,s.filer,p.position,p.term_expires,s.filed_on from disclosure_positions p join disclosure_statements s on s.fds_id=p.fds_id where s.year_of_service=2026"))) if re.search('Planning|Zoning|Rent|Historic|Library', r[0] or '')]
_ex35 = [r for r in _TM35 if _iso35(r[3]) and _iso35(r[3]) < r[4]]
check('2026 board positions, and those with an ended term', (len(_TM35), len(_ex35)), (48, 19))
save('disclosure_terms_already_expired.csv', ['board', 'filer', 'position', 'term_end_the_filer_wrote', 'filed_on'], _ex35)
check('statements on hand for 2021 to 2025', q("select count(*),count(distinct filer) from disclosure_statements where year_of_service between 2021 and 2025"), [(5, 1)])
_zd35 = {re.sub(r'[^a-z ]', '', n.lower()) for n, in q("select filer from disclosure_statements where year_of_service=2026")}
check('zoning members with no 2026 form in the files on hand', [n for n in ('graziano', 'daniel tolve', 'doherty', 'cafone', 'duva', 'gregory tolve', 'wallace', 'castro', 'calicchio', 'lepre') if not any(all(w in x.split() for w in n.split()) for x in _zd35)], ['daniel tolve', 'wallace'])

# 4. the forms bidders hand in
_TB35 = next(f for f in FILES if 'Bid_tally_-_Tree_Removal' in f)
for p in (3, 6, 9, 12): check(f'tree bid p.{p} lists both forms', (bool(re.search(r'S?tatement of Ownership', page(_TB35, p), re.I)), bool(re.search(r'Disclosure of ?Political', page(_TB35, p), re.I))), (True, True))

# 5. how old the companies were when the Board first voted for them (formation dates from the State's list, typed in data/state_business_registry.csv)
_RG35 = {r['registered_name']: r['formed_or_registered_in_new_jersey'] for r in rd(os.path.join(HERE, 'data', 'state_business_registry.csv'))}
_NC35 = [('NUTLEY TOWN CENTER REDEVELOPERS URBAN RENEWAL ENTITY, LLC', '2022-12-06', 'RES 356-22', 'Named redeveloper of the Franklin Avenue land', '2022-12-06_resolution', 25, 'URBAN RENEWAL ENTITY, LLC AS REDEVELOPER'),
 ('FAR PLANNING L.L.C.', '2025-05-06', 'RES 113-25', 'Hired as planner for the Roche site', '2025-05-06_resolution', 7, 'FAR Planning'),
 ('DYNAMIC MUNICIPAL CONSULTING LLC', '2025-09-16', 'RES 247-25', 'Hired to run purchasing', '2025-09-16_resolution', 4, 'Dynamic Municipal Consulting, LLC')]
save('new_companies_hired.csv', ['company', 'formed', 'first_vote', 'days_old', 'measure', 'what_for', 'file', 'page'], [(n, _RG35[n], d, days(_RG35[n], d), m, w, found(pre, p, x), p) for n, d, m, w, pre, p, x in _NC35])
check('days old at the first vote', [days(_RG35[n], d) for n, d, *_ in _NC35], [14, 49, 89])
packet('2022-12-06_resolution', 25, 'responded to such RFP'); check('three weeks after the plan passed', days('2022-11-01', _RG35[_NC35[0][0]]), 21)
check('best-paid contractor not found in the State list', _RG35['F. BASSO JR. RUBBISH REMOVAL, INC.'], '')
packet('2022-10-04_attachment_Franklin', 19, 'the Township anticipates that it would be eligible for a PILOT')

# ---------- thirty-sixth review: PRISM_DEAL.md (WWWWWWWW and XXXXXXXX) ----------
_N36 = 'https://nutleynjgovthruline.substack.com/p/'
_T36 = [   # date, what happened, kind of source, file or link, page, words on that page
    ('2015-03-03', 'The Board declares the Roche land a condemnation redevelopment area', 'Township', '2025-07-01_ordinance_BOC_Ord_3589', 1, 'the Board of Commissioners determined that the Redevelopment Area constitutes'),
    ('2023-06-20', 'The Board directs its lawyers to negotiate a settlement with Prism', 'Township', '2023-06-20_minutes', 0, ''),
    ('2025-01-03', 'Mayor Kelly says the Township never turned down a data center or assisted living; the developer withdrew both', 'Township', '2025-01-03_news_20574', 1, 'the developer unilaterally withdrew them while we were conducting our due diligence'),
    ('2025-06-03', 'The Board approves the settlement, 5-0', 'Township', '2025-07-15_resolution', 8, 'on or about June 3, 2025, the Township adopted a resolution authorizing the execution of a global settlement agreement'),
    ('2025-06-17', 'The plan that allows a data center is introduced. The ordinance says the settlement requires a plan', 'Township', '2025-06-17_ordinance_BOC_Ord_3589', 1, 'which requires among other things, the adoption of a redevelopment plan'),
    ('2025-07-01', 'The plan is adopted, 5-0. The planner still calls the settlement something "they\'re working on"', 'Township', '2025-07-01_minutes', 80, "the settlement agreement that they're working on"),
    ('2025-07-15', 'The Board names Prism the redeveloper and approves the settlement again after unexplained changes', 'Township', '2025-07-15_resolution', 8, 'the parties have made modifications to the proposed form of settlement agreement'),
    ('2025-12-02', 'Evans says Prism is marketing a 65-megawatt data center', 'Township', '2025-12-02_minutes', 46, 'he is marketing for a 65-megawatt facility, 250,000 square feet'),
    ('2025-12-16', 'Evans says a data center there isn\'t final', 'Township', '2025-12-16_minutes', 56, "It's not final because we haven't voted on that"),
    ('2026-10-20', 'Kelly says the lawyers\' advice on the settlement is privileged', 'Township', '2026-10-20_minutes', 58, "the attorney's communications to us are privileged communications"),
    ('2026-11-05', 'State lawmakers answer questions. Officials promise to look into rezoning and a public vote', 'Newsletter', _N36 + 'nutley-has-never-had-state-lawmakers', '', ''),
    ('2026-12-01', 'Evans votes no on the Roche lawyers\' 2027 contract, and it is tabled', 'Newsletter', _N36 + 'lawyer-for-on3-redevelopment-area', '', ''),
    ('2026-12-02', 'Scarpelli says defining a data center might put the settlement at risk', 'Township', '2026-12-02_planning_board', 3, 'might put the settlement agreement in jeopardy'),
    ('2026-12-15', 'The Mayor cites "neutrality obligations" in the settlement. The lawyers\' contract passes 5-0', 'Newsletter', _N36 + '600000-tech-overhaul-cleared-first', '', ''),
    ('2026-12-31', 'The agenda amends the Prism agreement and gives no terms. The result is not known yet', 'Township agenda, online', 'https://www.nutleynj.org/meetingfiles/98498/agendas/c623fb98f0484633a54ad28ea25901a7.pdf', '', 'Amend the Global Agreement with Prism and the Township of Nutley')]
_r36 = []
for d, w, k, src, p, words in _T36:
    if k == 'Township' and p: src = found(src, p, words)
    elif k == 'Township': src = sorted(f for f in FILES if f.startswith(src))[0]; p = '25-27'
    _r36.append((d, w, k, src, p, words))
save('prism_timeline.csv', ['date', 'what_happened', 'kind_of_source', 'source', 'page', 'words_on_the_page'], _r36)
_P36 = '2025-07-01_attachment_Kingsland_Street_Redevelopment_Plan'
for p, w in ((10, 'entered into a redevelopment agreement with the Township'), (10, 'thirty (30) years from the date of approval'), (10, 'unacceptable levels of noise or vibration'), (11, 'the Governing Body will cooperate with Redeveloper to take actions to include such acquired property'),
             (13, 'no properties are proposed to be acquired through condemnation at this time'), (13, 'it would be eligible for a PILOT if the project commences within five (5) years'), (15, 'DATA CENTER: A facility or facilities used to house computer systems')): packet(_P36, p, w)
for a, p, w in (('2025-12-16_minutes', 55, "Otherwise, we wouldn't"), ('2025-12-16_minutes', 56, "we'd have to come up with an acceptable plan"), ('2026-10-06_minutes', 54, 'agree to exercise eminent domain on the part of the developer'), ('2026-10-20_minutes', 65, 'MAYOR KELLY: Possibly'),
                ('2026-10-20_minutes', 55, 'The Lorax'), ('2026-10-06_minutes', 66, 'having a muzzle on my mouth'), ('2025-07-15_resolution', 8, 'in a form and content acceptable to legal counsel for the Township'), ('2026-11-05_resolution', 42, 'necessary to ensure compliance with the multiple provisions of the settlement agreement')): packet(a, p, w)
for a, p, w in (('2025-07-15_ordinance_BOC_Ord_3591', 1, 'following the execution of a settlement agreement between PB and the Township'), ('2025-06-03_minutes', 11, 'a new anchor tenant'), ('2025-06-03_minutes', 11, 'allows for affordable housing'),
                ('2026-07-07_minutes', 72, 'it puts us back into litigation'), ('2026-07-07_minutes', 72, 'maybe is not part of that language in the settlement agreement'), ('2026-10-06_minutes', 55, 'use the soft should rather than the mandated shall'),
                ('2025-07-30_planning_board', 2, 'a Settlement Agreement that was discussed in the Executive Session'), (_P36, 14, 'the terms of this Redevelopment Plan shall control'), ('2025-07-01_minutes', 80, 'which is my understanding is a part of the settlement agreement'), ('2026-09-25_news_23273', 1, 'The settlement agreement contemplates the construction of a data center or other uses')): packet(a, p, w)
check('Roche lawyers, 2025 contract', 50000 + 45000 + 35000 + 13619 + 4897, 148516)
check('settlement votes', [q("select count(*) from votes where measure_id=? and meeting_date=? and vote='AYE'", m, d)[0][0] for m, d in (('RES 141-25', '2025-06-03'), ('ORD 3589', '2025-07-01'), ('RES 188-25', '2025-07-15'), ('RES 190-25', '2025-07-15'))], [5, 5, 5, 5])

# ---------- thirty-seventh review: PRISM_DEAL.md (YYYYYYYY, ZZZZZZZZ and AAAAAAAAA) ----------
_w37 = [('2023-03-15', '2023-03-15_planning_board_Planning_Board_minutes', 2, 'data centers', 'Zoning Board list at the joint meeting'),
        ('2024-04-24', '2024-04-24_planning_board_Planning_Board_minutes', 2, 'data center definitions', 'Zoning Board list at the joint meeting'),
        ('2025-01-03', '2025-01-03_news_20574', 1, 'turned down a data center or assisted living facility', 'Mayor Kelly in a Township post'),
        ('2025-02-19', '2025-02-19_planning_board_Planning_Board_minutes', 2, 'data center/computer facility definitions', 'Zoning Board list at the joint meeting'),
        ('2025-06-17', '2025-06-17_minutes', 17, 'the redevelopment plan contemplates a data center', "The Township's settlement lawyer"),
        ('2025-06-18', '2025-06-18_planning_board_Planning_Board_minutes', 2, 'data centers, offices, senior and assisted living', "The Township's redevelopment planner"),
        ('2025-07-01', '2025-07-01_minutes', 61, 'a lot of pollutants', 'A resident at the public hearing'),
        ('2025-12-02', '2025-12-02_minutes', 46, '65-megawatt facility', 'Deputy Mayor Evans'),
        ('2026-10-06', '2026-10-06_minutes', 62, 'no one commented negatively about that proposed use at the time', 'Mayor Kelly'),
        ('2026-10-06', '2026-10-06_minutes', 67, "data centers wasn't really a hot topic in America", 'Commissioner Petracco'),
        ('2026-12-02', '2026-12-02_planning_board_Planning_Board_minutes', 3, 'definition of a data center', 'Planning Board discussion')]
for d, f, p, w, who in _w37: packet(f, p, w)
save('data_center_warnings.csv', ['date', 'who', 'words_on_the_page', 'source_file_starts_with', 'page'], [(d, who, w, f, p) for d, f, p, w, who in _w37])
for f, p, w in (('2025-06-03_minutes', 10, 'remaining portion of the meeting out of order'), ('2025-06-03_minutes', 11, 'I assume no one has any questions'), ('2025-06-03_minutes', 13, 'public comment on agenda items only'),
                ('2025-07-30_planning_board_Planning_Board_agenda', 1, 'Legal advice and instruction'), ('2025-07-30_planning_board_Planning_Board_minutes', 6, 'under the settlement agreement, we have to take some further step'),
                ('2025-10-07_ordinance_BOC_Ord_3600', 2, 'would not be feasible in its intended scope'), ('2025-10-07_ordinance_BOC_Ord_3600', 3, 'subject to additions, deletions, modifications, or revisions deemed necessary'), ('2025-07-01_minutes', 87, 'roll back stormwater protections')): packet(f, p, w)
check('data center never said on the settlement nights', [q("select count(*) from pages where source_file like ? and lower(text) like '%data center%'", d + '_minutes%')[0][0] for d in ('2025-06-03', '2025-07-15')], [0, 0])
check('tax deal vote, and no dollar or percent figure in the ordinance', (q("select count(*) from votes where measure_id='ORD 3600' and vote='AYE'")[0][0], q("select count(*),sum(text like '%$%'),sum(text like '%!%%' escape '!') from pages where source_file like '2025-10-07_ordinance_BOC_Ord_3600%'")[0]), (5, (4, 0, 0)))
_t37 = ' '.join(t or '' for t, in q("select text from law_sections where citation='N.J.S.A. 40A:20-9'")); check('tax agreements need an ordinance', [w in re.sub(r'\s+', ' ', _t37) for w in ('shall not take effect until approved by ordinance', 'subject to approval by ordinance', 'within 30 years from the date of completion')], [True] * 3)
check('days from the third request to the settlement', (dt.date(2025, 6, 3) - dt.date(2025, 2, 19)).days, 104)

# ---------- thirty-eighth review: PRISM_PEOPLE.md (BBBBBBBBB, CCCCCCCCC and DDDDDDDDD) ----------
_TH = '2026-07-01_planning_board_Planning_Board_attachment_Windsor'
_w38 = [('Eugene Diaz', 'developer', 'Prism principal, spoke to the Board', '2025-06-17_minutes', 15, 'Eugene Diaz'),
        ('Baupost Private Investments C-3, L.L.C.', 'developer', 'Owns 19.10% of PB Nutclif I, LLC', '2021-06-02_planning_board_Planning_Board_attachment_100_200', 9, '19.10%'),
        ('Baupost Private Investments BVIV-3, L.L.C.', 'developer', 'Owns 36.71% of PB Nutclif I, LLC', '2022-02-16_planning_board_Planning_Board_attachment_150_and_200', 17, '36.71%'),
        ('Meryl Gonchar, Sills Cummis & Gross', 'developer', "Prism's lawyer at the July 1, 2025 hearing", '2025-07-01_minutes', 64, 'Sills Cummis & Gross, representing PB Nutclif Master'),
        ('Adam Faiella, Sills Cummis & Gross', 'developer', "Prism's lawyer at the Planning Board", '2021-09-15_planning_board_Planning_Board_minutes', 2, 'Adam Faiella'),
        ('Colliers Engineering & Design', 'developer', "Prism's engineers for the Innovation Center", '2025-07-15_minutes', 28, 'Colliers Engineering and Design'),
        ("Joshua Zielinski, O'Toole Scrivo", 'Township', 'Described the settlement to the Board', '2025-06-03_minutes', 10, 'redevelopment counselors, Mr. Josh Zielinski'),
        ('Francis Reiner, FAR Planning', 'Township', 'Redevelopment planner', '2025-06-18_planning_board_Planning_Board_minutes', 2, 'Francis Reiner, FAR Planning'),
        ('Inglesino Taylor', 'Township', 'Told to negotiate with Prism in 2023', '2023-06-20_minutes', 26, 'to engage in settlement negotiations with Pb Nutclif'),
        ('Barry Kozyra', 'Planning Board', "Billed for a call about Prism's application", '2025-07-30_planning_board_Planning_Board_minutes', 1, '$800.00'),
        ('Paul Ricci', 'Planning Board', 'Billed for reviewing the truck depot', '2025-11-06_planning_board_Planning_Board_minutes', 2, 'Ricci Planning, LLC'),
        ('Pennoni Associates', 'Planning Board', 'Billed for reviewing the truck depot', '2025-07-30_planning_board_Planning_Board_minutes', 1, 'Pennoni Associates'),
        ('Klein Traffic Consulting', 'Township', 'Traffic engineer', '2023-06-20_minutes', 23, 'Klein Traffic Consulting'),
        ('Commissioner Petracco', 'Board', 'Redevelopment committee, in Petracco\'s words', '2026-10-06_minutes', 66, 'the Mayor and myself are on the redevelopment committee'),
        ('Commissioner Evans', 'Board', 'Redevelopment committee, in Evans\'s words', '2026-01-06_minutes', 22, "who's on the redevelopment committee, and myself")]
for who, side, role, f, p, w in _w38: packet(f, p, w)
save('prism_people.csv', ['person_or_firm', 'side', 'role', 'source_file_starts_with', 'page', 'words_on_the_page'], [(who, side, role, f, p, w) for who, side, role, f, p, w in _w38])
for f, p, w in (('2021-06-02_planning_board_Planning_Board_attachment_100_200', 9, '36.71%'), ('2022-02-16_planning_board_Planning_Board_attachment_150_and_200', 17, '19.10%'),
                ('2025-05-06_resolution', 7, 'will be reimbursed by escrow accounts to be established with the designated redeveloper'), ('2020-06-04_resolution', 17, '$587,203.81/2020'), ('2025-06-17_resolution', 7, '$177,996.71'),
                ('2026-06-16_minutes', 18, "Just a clarification, that they're age restricted"), ('2026-07-01_planning_board_Planning_Board_minutes', 3, 'for age restriction'),
                (_TH, 10, 'restricted upon the basis of age'), (_TH, 10, 'not less than thirty (30) years'), (_TH, 12, 'designated as a condemnation Redevelopment Area'), (_TH, 15, 'construction of twelve townhomes'),
                ('2026-07-07_ordinance_BOC_Ord_3617', 1, 'by Resolution dated February 4, 2026, the Board of Commissioners declared'),
                ('2022-07-19_attachment_Diamond_Springs', 17, 'Age Restricted Residential Units'), ('2022-07-19_attachment_Diamond_Springs', 11, 'restricted upon the basis of age'),
                ('2022-10-04_attachment_Franklin_Ave', 23, 'Age Restricted Residential'), ('2022-10-04_attachment_Franklin_Ave', 13, 'restricted upon the basis of age')): packet(f, p, w)
for f, p, w in (('2021-06-21_other_board_Zoning_Board_of_Adjustment_minutes', 5, '147,900 square foot building'), ('2021-06-21_other_board_Zoning_Board_of_Adjustment_minutes', 5, '40 loading docks'), ('2025-12-02_minutes', 46, '65-megawatt facility, 250,000 square feet'),
                ('2025-12-02_minutes', 46, 'would not allow for any form of housing'), ('2025-07-01_attachment_Kingsland_Street_Redev', 18, 'Senior and assisted living'), ('2025-07-01_attachment_Kingsland_Street_Redev', 18, 'Self Storage'), ('2025-07-01_attachment_Kingsland_Street_Redev', 20, "75'-0"),
                ('2025-07-30_planning_board_Planning_Board_minutes', 3, '147,067 sq. feet'), ('2025-11-06_planning_board_Planning_Board_minutes', 3, 'approve the Innovation Center application'), ('2025-11-06_planning_board_Planning_Board_minutes', 3, 'formally withdrew')): packet(f, p, w)
for f, p, w in (('2025-11-06_planning_board_Planning_Board_minutes', 3, 'with prcjudice'), ('2025-07-01_attachment_Kingsland_Street_Redev', 18, 'Any use not expressly stated as a permitted or accessory use is considered a prohibited use'),
                ('2025-03-06_news_20893', 1, 'traffic and environmental nightmare for both the town and the neighborhood'), ('2025-03-06_news_20893', 1, 'We are confident of prevailing on appeal'), ('2025-03-06_news_20893', 1, '40 loading bays'),
                ('2026-07-07_minutes', 43, 'devastating to the residents in that area'), ('2026-10-06_minutes', 66, 'some huge payout')): packet(f, p, w)
check('Prism legal contract limits', (75000 + 50000 + 15000, 50000 + 45000 + 35000 + 13619 + 4897), (140000, 148516))
check('Baupost share and what is left', (round(19.10 + 36.71, 2), round(100 - 19.10 - 36.71, 2)), (55.81, 44.19))
check('pages naming Baupost', q("select count(*) from pages where text like '%baupost%'")[0][0], 2)
check('townhome plan never says senior, 55 or age-restricted', [q("select count(*) from pages where source_file like ? and lower(text) like ?", _TH + '%', w)[0][0] for w in ('%senior%', '%age-restrict%', '%age restrict%', '%55 and%', '%55 or%', '%active adult%')], [0] * 6)
check('age never mentioned at adoption', sum(len(re.findall(r'\bage\b|age.restrict', t or '', re.I)) for t, in q("select text from pages where source_file like '2026-07-07_minutes%' and page_number in (14,15)")), 0)
check('no Board paper dated February 4, 2026', q("select count(*) from pages where source_file like '2026-02-04%' and source_file not like '%planning_board%'")[0][0], 0)
_n38 = {int(m.group(1)) for (x,) in q("select distinct measure_id from agenda_items where measure_id like 'RES %-26' union select distinct measure_id from votes where measure_id like 'RES %-26'") for m in [re.match(r'RES 0*(\d+)-26', x)] if m}
check('2026 resolution numbers missing before July 7', [n for n in range(1, 175) if n not in _n38], [59, 60])
check('days from the firm\'s start to its contract', (dt.date(2025, 5, 6) - dt.date(2025, 3, 18)).days, 49)
_V38 = {}; _k38 = 0
for d, m in q("select distinct meeting_date,measure_id from agenda_items where meeting_date>='2016-09' and (description like '%prism%' or description like '%nutclif%' or description like '%on3%' or description like '%roche%' or description like '%hoffman%')"):
    r = q("select distinct commissioner,vote from votes where meeting_date=? and measure_id=?", d, m); _k38 += bool(r)
    for w, v in r: _V38[(w, v)] = _V38.get((w, v), 0) + 1
check('votes on Prism and Roche items', (_k38, sum(n for (w, v), n in _V38.items() if v in ('NAY', 'ABSTAIN')), [_V38.get((w, 'ABSENT'), 0) for w in ('TUCCI', 'PETRACCO', 'KELLY', 'EVANS', 'SCARPELLI')]), (66, 0, [13, 9, 4, 0, 0]))
check('no gifts found from Prism\'s side', sum(q("select count(*) from campaign_contributions where upper(contributor) like ? or upper(coalesce(employer,'')) like ?", '%' + w + '%', '%' + w + '%')[0][0] for w in ('PRISM', 'NUTCLIF', 'BAUPOST', 'DIAZ', 'GONCHAR', 'FAIELLA', 'SILLS', 'REINER', 'DMR ARCH', 'FAR PLAN', 'KOZYRA')), 0)

# ---------- thirty-ninth review: WHO_BENEFITS_FROM_ON3.md (EEEEEEEEE to GGGGGGGGG) ----------
_A39 = 'undated_financial_2025_Audit_14b4b2'
_t39 = [('medical school', 82, 688725.42, 234508.58, 382454.88, 21082.28), ('100 Metro Boulevard', 83, 1487051.84, 506335.92, 1011510.57, 56593.63), ('200 Metro Boulevard', 84, 1776848.86, 605010.78, 1351252.85, 66256.00)]
_r39 = []
for b, p, full, muni, got, cty in _t39:
    for x in (full, muni, got, cty): packet(_A39, p, f'${x:,.2f}')
    _r39.append((b, 2025, full, got, round(full - got, 2), muni, round(got - cty, 2), round(got - cty - muni, 2), round(full * .397 / 2.699, 2), cty, round(full * 1.383 / 2.699, 2), p))
for w in ('0.919', '0.397', '1.383', '2.699'): packet(_A39, 71, w)
_s39 = [round(sum(r[i] for r in _r39)) for i in range(2, 11)]
check('who gained in 2025', _s39, [3952626, 2745218, 1207408, 1345855, 2601286, 1255431, 581398, 143932, 2025373])
check('county gets less', _s39[6] - _s39[7], 437466)
save('on3_who_benefits.csv', ['property', 'year', 'full_tax_without_deal', 'owner_paid', 'owner_saved', 'township_share_of_full_tax', 'township_kept', 'township_kept_above_its_share', 'county_share_of_full_tax_my_estimate', 'county_owed_per_audit', 'school_share_of_full_tax_my_estimate', 'audit_page'], _r39)
check('no profit reports in posted papers', q("select count(*) from pages where source_file not like 'N.J%' and (lower(text) like '%excess profit%' or lower(text) like '%excess net profit%' or lower(text) like '%allowable net profit%' or lower(text) like '%allowable profit%')")[0][0], 0)
for a, w in (('40A:20-9', 'submit annually, within 90 days after the close of its fiscal year, its auditor'), ('40A:20-15', 'pay the excess net profits to the municipality'), ('40A:20-3', 'the greater of 12%'), ('40A:20-12', 'shall remit five percent of the annual service charge'), ('40A:12A-9', 'without the written consent of the municipality'), ('40A:9-22.5', 'direct or indirect financial or personal involvement')):
    check(a + ' says so', w in re.sub(r'\s+', ' ', q("select text from law_sections where citation=?", 'N.J.S.A. ' + a)[0][0]), True)
for p, w in ((31, "we've hired two Nutley residents from Roche"), (33, 'first source employment for certain levels of jobs'), (33, 'we highly support that')): packet('2017-06-08_minutes', p, w)
for f in ('2025-07-01_attachment_Kingsland_Street_Redev', '2025-07-01_attachment_Innovation_Center'):
    packet(f, 7, 'employment growth'); check(f + ' has no hiring rule', q("select count(*) from pages where source_file like ? and (lower(text) like '%first source%' or lower(text) like '%first-source%' or lower(text) like '%local hir%')", f + '%')[0][0], 0)
check('gifts from people who list Eisai', (q("select count(distinct contributor),sum(amount),min(contribution_date),max(contribution_date),group_concat(distinct member_key) from campaign_contributions where upper(coalesce(employer,'')) like '%EISAI%'")[0]), (2, 825.0, '2023-06-21', '2024-02-08', 'KELLY'))
check('Banker Group paid', q("select round(sum(amount),2) from payments where upper(vendor) like '%BANKER GROUP%'")[0][0], 176860.0)
check('RES 58-22, five yes', sorted(set(q("select commissioner,vote from votes where measure_id='RES 58-22'"))), [(n, 'AYE') for n in ('EVANS', 'KELLY', 'PETRACCO', 'SCARPELLI', 'TUCCI')])
check('no payments to or gifts from the bank and funds', sum(q("select count(*) from payments where upper(vendor) like ?", '%' + w + '%')[0][0] + q("select count(*) from campaign_contributions where upper(contributor||' '||coalesce(employer,'')) like ?", '%' + w + '%')[0][0] for w in ('PEAPACK', 'BAUPOST', 'CANTOR')), 0)

# ---------- fortieth review: WHO_BENEFITS_FROM_ON3.md (HHHHHHHHH to JJJJJJJJJ) ----------
_aud = lambda y: f'undated_financial_{y}_Audit'
_d40 = [r for r in csv.DictReader(open(os.path.join(HERE, 'data', 'roche_tax_deals.csv')))]
_mu = {('2019', 'medical school'): 172218.37, ('2020', 'medical school'): 173426.45, ('2020', '100 Metro Boulevard'): 382638.72, ('2021', 'medical school'): 172218.37, ('2021', '100 Metro Boulevard'): 379973.28,
       ('2022', 'medical school'): 175569.31, ('2022', '100 Metro Boulevard'): 387366.62, ('2022', '200 Metro Boulevard'): 415409.37, ('2023', 'medical school'): 224046.28, ('2023', '100 Metro Boulevard'): 483746.39, ('2023', '200 Metro Boulevard'): 578019.01,
       ('2024', 'medical school'): 228894.67, ('2024', '100 Metro Boulevard'): 494214.71, ('2024', '200 Metro Boulevard'): 590527.39, ('2025', 'medical school'): 234508.58, ('2025', '100 Metro Boulevard'): 506335.92, ('2025', '200 Metro Boulevard'): 605010.78}
for r in _d40: packet(_aud(r['year']), int(r['audit_page']), f"${_mu[(r['year'], r['property'])]:,.2f}")
_cty = {2019: [(86, 28474.74)], 2020: [(87, 18983.16), (88, 30486.96), (88, 15875.09)], 2021: [(87, 18983.16), (88, 63194.39)], 2022: [(12, 124202.81)], 2023: [(12, 139506.71)], 2024: [(12, 139010.86)], 2025: [(89, 143931.91)]}
_bud = {2020: [(16, 486852.00), (16, 330089.00)], 2021: [(16, 496469.00), (16, 334762.36)], 2022: [(16, 506398.00), (16, 334762.00)], 2023: [(16, 1167244.75), (16, 1114221.11), (16, 458681.00)], 2024: [(17, 923749.00), (17, 796154.00), (17, 354426.11)], 2025: [(16, 900000.00), (16, 800000.00), (16, 361372.60)]}
_777 = [(16, 206936.72), (16, 690589.28), (16, 876501.98)]; _left = [(13, 332817.78), (13, 825855.94)]
for _dd in (_cty, _bud, {2025: _777 + _left}, {2023: [(14, 1050000.00), (13, 206936.72), (13, 327616.72), (89, 338001.00), (82, 488494.84), (82, 19429.56), (82, 131064.28)]}, {2022: [(13, 876501.98), (91, 922633.98), (91, 78070.81)]}):
    for y, xs in _dd.items():
        for p, x in xs:
            if p not in (16, 17): packet(_aud(y), p, f'{x:,.2f}')
            elif not APDF[y]: SKIPPED[0] += 1   # the budget pages lose their numbers in the database text, so read the PDF itself
            else: check(f'{y} audit PDF p.{p} prints {x:,.2f}', f'{x:,.2f}' in APDF[y].split('\f')[p - 1], True)
check('county got its 2022 share for 200 Metro', (round(922633.98 - 876501.98, 2), round(124202.81 - 78070.81, 2)), (46132.0, 46132.0))
check('medical school 2023 by the cash page', (round(338001 + 19429.56, 2), round(488494.84 - 338001 - 19429.56, 2), round(327616.72 + 338001 - 458681, 2)), (357430.56, 131064.28, 206936.72))
_r40, _t40 = [], [0] * 6
for y in range(2019, 2026):
    d = [r for r in _d40 if int(r['year']) == y]
    full = sum(float(r['full_tax_without_deal']) for r in d); got = sum(float(r['collected']) for r in d) - (131064.28 if y == 2023 else 0)
    mun = sum(_mu[(r['year'], r['property'])] for r in d); ms = sum(float(r['municipal_and_school_part_of_full_tax']) for r in d)
    ct = sum(x for _, x in _cty[y]) - (15875.09 if y == 2021 else 0)   # the 2021 remittance includes 2020's unpaid $15,875.09
    row = [full, got, mun, ms - mun, full - ms, ct]; _t40 = [a + b for a, b in zip(_t40, row)]
    _r40.append((y, *[round(x, 2) for x in row], round(full - got, 2), round(got - ct, 2), round(got - ct - mun, 2), round(sum(x for _, x in _bud.get(y, [])), 2), 1050000 if y == 2023 else 0, 1774027.98 if y == 2025 else 0))
save('on3_seven_years.csv', ['year', 'full_tax_without_deals', 'owners_paid', 'township_share_of_full_tax', 'school_share_of_full_tax', 'county_share_of_full_tax', 'county_set_aside', 'owners_saved', 'township_kept', 'township_kept_above_its_share', 'used_in_township_budget', 'moved_to_savings', 'used_toward_777_bloomfield'], _r40)
f, g, mu, sc, co, cp = _t40
check('seven years, who gained', [round(x) for x in (f, g, f - g, mu, g - cp, g - cp - mu, sc, co, cp, co - cp)], [18136481, 14054657, 4081824, 6204124, 13347883, 7143758, 9129462, 2802895, 706775, 2096121])
_used = [sum(x for xs in _bud.values() for _, x in xs), sum(x for _, x in _777), 1050000.0, sum(x for _, x in _left)]
check('where the kept money went', [round(x) for x in _used], [9365181, 1774028, 1050000, 1158674]); check('the trail balances to the cent', round(g - cp - sum(_used), 2), 0.0)
check('shares', [round(100 * x / sum(_used)) for x in _used], [70, 13, 8, 9])
check('shortfall with the cash figure', (round(420408), round(sum(float(r['municipal_and_school_part_of_full_tax']) - float(r['collected']) for r in _d40 if r['year'] in ('2023', '2024', '2025')) + 131064.28)), (420408, 1485962))
packet('2020-03-06_minutes', 6, 'set aside for the pilot that are due to the school'); packet('2016-08-02_minutes', 29, 'the equivalent of full municipal taxes'); packet('2016-07-06_planning', 2, 'ERG')
check('no posted page gives the State credit amounts', q("select count(*) from pages where source_file not like 'N.J%' and (text like '%13,972,500%' or ((text like '%20,000,000%' or text like '%20 million%') and (text like '%garage%' or text like '%parking%') and (text like '%Kingsland Street Urban%' or text like '%Hackensack Meridian%' or text like '%medical school%')))")[0][0], 0)
_e = 'https://www.njeda.gov/wp-content/uploads/'
_sc = [('Hackensack Meridian School of Medicine', 'Job credits (Grow NJ)', 13972500, '2015-11-13', 'issued in 2023', 1336500 + 1161500 + 1397250 + 1236250, _e + '2024/09/2023-Annual-Report-Attachments-FINAL.pdf'),
       ('Kingsland Street Urban Renewal, LLC', 'Garage credits (ERG)', 20000000, '2017-01-10', 'issued in 2025', 4000000, _e + '2026/11/2025-Annual-Report-Project-Lists-FINAL.pdf'),
       ('Ralph Lauren Corporation', 'Job credits (Grow NJ)', 33085000, '2017-11-14', 'not on the 2023 or 2025 lists', '', _e + '2021/02/Approved_EOA_GrowNJ.pdf'),
       ('Quest Diagnostics Incorporated (Clifton side)', 'Job credits (Grow NJ)', 55172500, '2017-11-14', 'issued in 2023', 3975750, _e + '2024/09/2023-Annual-Report-Attachments-FINAL.pdf'),
       ('Modern Meadow, Inc.', 'Job credits (Grow NJ)', 6300000, '2017-07-13', 'not on the 2023 or 2025 lists', '', _e + '2021/02/Approved_EOA_GrowNJ.pdf')]
save('on3_state_credits.csv', ['company', 'program', 'approved_at_most', 'date_approved', 'what_i_can_see', 'amount_issued', 'state_list'], _sc)
check('medical school credits', (_sc[0][2] + _sc[1][2], _sc[0][5]), (33972500, 5131500))

# ---------- forty-first review: NEW_WAYS_TO_FIND_TIES.md (KKKKKKKKK to MMMMMMMMM) ----------
import collections
def _zcases():
    F=collections.defaultdict(list)
    for f,p,t in q("select source_file,page_number,text from pages where source_file like '%zoning_board%minutes%' order by 1,2"): F[f].append((p,re.sub(r'\s+',' ',t or '')))
    R=[]
    for f,ps in F.items():
        T,pos='',[]
        for p,t in ps: pos.append((len(T),p)); T+=' '+t
        head=re.sub(r'[^a-z]','',T[:1500].lower()); pres=head.split('excused')[0]
        ms=[m for m in re.finditer(r'\bN[oO0][.:]{1,2} ?(\d{1,2}) ?[:.]? ?(?=\d|[A-Z])',T) if not re.search(r'(Ord\.?|Block|Lot|Lots|Section|Ordinance) ?$',T[max(0,m.start()-12):m.start()]) and (int(m[1])<=16 or re.search(r'\* ?$',T[max(0,m.start()-3):m.start()]))]   # a scan can run the case and house numbers together: "No. 3600" is case 3 at number 600
        for i,m in enumerate(ms):
            b=T[m.end():ms[i+1].start() if i+1<len(ms) else len(T)]; h=b[:150]
            if not re.search(r'applic|annlic|anvpl|auul|aool|request',b[:900],re.I): continue
            s=re.sub(r'[^a-z0-9]','',b.lower()); e=s.split('publiccomment')[0]
            ap=re.search(r'approv|granted',h,re.I); dn=re.search('denied',h,re.I); ad=re.search(r'adjo?u|contin|carried|tabled',h,re.I); wd=re.search('withdr',h,re.I)
            o='denied' if dn else 'withdrawn' if wd else 'adjourned' if ad else 'approved' if ap else None
            if not o:
                if re.search(r'motion(isto|to)deny|(variance|appeal|application)(was|were|is)?denied',e): o='denied'
                elif re.search(r'withdrawn|dismissedwithoutprejudice',e): o='withdrawn'
                elif re.search(r'(motion|made|board)[a-z0-9]{0,60}(adjourn|continue|carry|movethiscase)',e): o='adjourned'
                elif re.search(r'(granted|passed|approved)(with|by)?avote|motion[a-z0-9]{0,30}(grant|approve|modify)|votedinfavor|variancewasgranted|agreewiththeapplicant',e): o='approved'
                else: o='unclear'
            if (f[:10], pos and [x for a,x in pos if a<=m.start()][-1], h[:3]) == ('2020-05-18', 1, '789'): o='approved'   # approved except for one mural
            R.append(dict(d=f[:10],f=f,p=[x for a,x in pos if a<=m.start()][-1],a=h[:40],o=o,s=s,
              fence=bool(re.search(r'(erect|install|replace|leave|construct|solid|picket)[a-z0-9]{0,60}fence',s[:s.find('chapter700') if 'chapter700' in s else 900])),
              here='cafone' in pres, rec=bool(re.search(r'cafone[a-z0-9]{0,40}recus|recus[a-z0-9]{0,20}cafone',s)),
              law='dibiasi' if 'dibiasi' in s else 'gaccione' if 'gaccione' in s else 'other lawyer' if re.search(r'esq|onbehalfofyourclient',re.sub(r'mcgov[a-z]{0,8}esq','',s)) else 'no lawyer', haines='haines' in s, corvino='corvino' in s, gave=False))
    return F,R

_zf, _z = _zcases(); _zc = collections.Counter(r['o'] for r in _z)
check('zoning decisions', (len(_zf), _zc['approved'], _zc['denied'], round(100 * _zc['approved'] / (_zc['approved'] + _zc['denied']))), (119, 408, 14, 97))
check('zoning by lawyer', [(sum(r['o'] == 'approved' for r in _z if r['law'] == k), sum(r['o'] == 'denied' for r in _z if r['law'] == k)) for k in ('no lawyer', 'dibiasi', 'gaccione', 'other lawyer')], [(336, 7), (29, 2), (12, 1), (31, 4)])
_rest = {('2023-06-12', 5), ('2023-06-12', 6), ('2024-06-17', 6), ('2024-06-17', 7)}   # "recuses himself for the remaining applications", said earlier that night
for _d, _p, _w in (('2023-06-12', 4, 'recuses himself for the remaining applications'), ('2024-06-17', 6, 'recuses himself for the rest of the applications')): packet(_d + '_other_board_Zoning', _p, _w)
for r in _z: r['rest'] = bool(r['fence'] and r['here'] and not r['rec'] and (r['d'], r['p']) in _rest)
_fx = [r for r in _z if r['fence'] and r['here'] and r['o'] == 'approved']
check('fence cases', (len(_fx), sum(r['rec'] or r['rest'] for r in _fx), sum(r['rest'] for r in _fx), min(r['d'] for r in _fx)[:4]), (41, 33, 5, '2019'))
check('fence cases without a recusal', [r['d'][:7] for r in _fx if not (r['rec'] or r['rest'])], ['2019-10', '2020-09', '2020-09', '2021-07', '2021-07', '2021-11', '2021-11', '2023-09'])
check('recusals not mainly about a fence', sum(r['rec'] and not r['fence'] for r in _z), 9)
check('zoning conflict law', 'on any matter in which he has, either directly or indirectly, any personal or financial interest' in law('N.J.S.A. 40:55D-69'), True)

save('zoning_cases.csv', ['date', 'page', 'result', 'who_appeared', 'fence_case', 'cafone_listed_present', 'cafone_recusal', 'minutes_file'],
     [(r['d'], r['p'], r['o'], r['law'], 'yes' if r['fence'] else '', 'yes' if r['here'] else '', 'yes' if r['rec'] else 'covered by an earlier note that night' if r['rest'] else '', r['f']) for r in _z])
_odd = [('2018-04-16', 3, 6, 0, '7-0'), ('2018-04-16', 4, 6, 0, '7-0'), ('2019-09-16', 3, 7, 1, '7-0'), ('2019-10-21', 2, 7, 1, '7-0'), ('2019-10-21', 2, 7, 2, '7-0'), ('2019-11-18', 4, 7, 1, '7-0'), ('2024-10-21', 10, 7, 1, '7-0')]
_mem = 'Rossi|Doherty|Cafone|Greg\\w* ?Tolve|Daniel ?Tolve|Duva|Battaglia|Brown|Graziano|Fraginals|Castro|S\\w*h\\w*del|Wallace|S\\w*irica|DaCosta|Marino|LePre'
for d, p, n, a, v in _odd:
    f = [k for k in _zf if k.startswith(d)][0]; t = re.search('PRESENT(.*?)(EXCUSED|ABSENT)', _zf[f][0][1])[1]
    check(f'members listed {d}', len(set(re.findall(_mem, t))), n)
    b = [re.sub(r'\\D*$', '', r['s']) for r in _z if r['d'] == d and r['p'] == p and 'voteof70' in r['s']]; check(f'7-0 printed {d}', len(b) >= 1, True)
save('zoning_votes_that_dont_add_up.csv', ['date', 'page', 'members_listed', 'stepped_aside_or_not_voting', 'recorded_vote'], _odd)

# ---------- forty-second review: NEW_WAYS_TO_FIND_TIES.md (NNNNNNNNN) ----------
_inc = lambda who, y: [r[0] for r in q("select i.name from disclosure_items i join disclosure_statements s using(fds_id) where s.filer like ? and s.year_of_service=? and i.section='A'", f'%{who}%', y)]
check('attorney 2020 and 2026 firms', [any('Zimmerer' in n for n in _inc('Powell McGovern', 2020)), any('Gaccione' in n for n in _inc('Powell McGovern', 2020)), any('Gaccione' in n for n in _inc('Powell McGovern', 2026)), any('Zimmerer' in n for n in _inc('Powell McGovern', 2026))], [True, False, True, False])
check('chair 2020 household income', any('Zimmerer' in n for n in _inc('Graziano', 2020)), True)
packet('2020-04-20_other_board_Zoning', 2, 'will reach out to Gaccione Pomaco')
packet('2021-11-04_resolution', 10, 'cost of services will not exceed $50,000.00')
packet('2023-08-15_resolution', 2, 'period January 1, 2023 through December 31, 2023')
packet('2025-02-04_resolution', 12, 'the contract will not exceed $15,000.00')
packet('2025-12-16_resolution', 6, 'the contract will not exceed $7,500.00')
_sum = lambda k, y='': round(sum(r[0] for r in q('select amount from payments where upper(vendor) like ? and meeting_date like ?', k, y + '%')), 2)
check('paid to the two firms', (_sum('%CONYNGHAM%'), _sum('%GACCIONE%'), _sum('%GACCIONE%', '2025'), round(_sum('%CONYNGHAM%') + _sum('%GACCIONE%'), 2)), (4862.20, 24709.50, 13889.0, 29571.70))
check('votes on the two firms', [sorted({(r[0], r[1]) for r in q("select commissioner,vote from votes where measure_id=? and source_file like ?", m, f + '%')}) for m, f in (('RES 287-21', '2021-11-04_resolution'), ('RES 10-25', '2025-02-04_resolution'))], [sorted((n, 'AYE') for n in w) for w in (('EVANS', 'KELLY', 'PETRACCO', 'SCARPELLI', 'TUCCI'),) * 2])
check('no Board paper ties the attorney to a firm', [r[0][:10] for r in q("select source_file,text from pages where source_file>='2020' and source_file<'2027' and source_file like '%BOC_%' and source_file not like '%bill%' and upper(text) like '%DIAN% MCGOVERN%' and (upper(text) like '%GACCIONE%' or upper(text) like '%CONYNGHAM%')")], [])
save('zoning_attorney_firms.csv', ['date', 'event', 'firm', 'limit_or_paid', 'source'], [
    ('2020-04-13', "Zoning Board chair's State form lists the firm as household income", 'Zimmerer, Murray, Conyngham & Kunzier', '', 'State disclosure 2020, statement of Frank Graziano'),
    ('2020-04-16', "Zoning Board attorney's State form lists the firm as income", 'Zimmerer, Murray, Conyngham & Kunzier', '', 'State disclosure 2020, id 200619'),
    ('2021-11-04', 'Hired to defend the Zoning Board against PB Nutclif Master (RES 287-21)', 'Zimmerer, Murray, Conyngham & Kunzier', 'up to $50,000; $4,862.20 paid', '2021-11-04 resolutions pp.9-11'),
    ('2023-01-23 to 2023-03-20', 'Argues private cases before the Zoning Board', 'Gaccione Pomaco', '', 'Zoning minutes 2023-01-23, 2023-02-13 and 2023-03-20'),
    ('2023-08-15', 'Hired to defend the Zoning Board in a different lawsuit (RES 168-23)', 'Gaccione Pomaco', 'up to $7,500', '2023-08-15 resolutions p.2'),
    ('2025-01-07', 'Hired to defend the Zoning Board against PB Nutclif Master (RES 10-25)', 'Gaccione Pomaco', 'up to $15,000', '2025-02-04 resolutions p.12'),
    ('2025-12-16', 'Hired again for 2026 (RES 358-25)', 'Gaccione Pomaco', 'up to $7,500', '2025-12-16 resolutions p.6'),
    ('2026-04-01', "Zoning Board attorney's State form lists the firm as income", 'Gaccione Pomaco', '$24,709.50 paid since 2023, $13,889.00 of it in 2025', 'State disclosure 2026, id 365887')])

# ---------- forty-third review: OTHER_AGENTS_REVIEWED.md ----------
# findings first raised by another agent are kept only where the Township's own pages bear them out
def _one43(where, *a): return [tuple(r) for r in q(f'select meeting_date,page_number,po_number,amount from payments where {where} order by meeting_date,page_number,line_no', *a)]
# PPPPPPPPP the engineer's orders, by the year on the order number, against every award found
_AW43 = {'17': [(165000, 'RES 43-17'), (18982, 'RES 358-16')], '18': [(165000, 'RES 29-18')], '19': [(165000, 'RES 321-18'), (24500, 'RES 159-19'), (92500, 'RES 273-19')],
         '20': [(165000, 'RES 311-19')], '21': [(165000, 'RES 283-20'), (25000, 'November 4, 2021 packet, p.41')], '22': [(165000, 'RES 350-21'), (85000, 'RES 28-22')], '23': [(165000, 'RES 341-22')],
         '24': [(165000, 'RES 330-23')], '25': [(165000, 'RES 358-24')], '26': [(165000, 'RES 374-25 and 95-26')]}
for m, d in (('RES 43-17', '2017-02-07'), ('RES 29-18', '2018-02-06'), ('RES 321-18', '2018-12-18'), ('RES 311-19', '2019-12-03'), ('RES 283-20', '2020-12-01'), ('RES 350-21', '2021-12-07'), ('RES 341-22', '2022-12-06'), ('RES 330-23', '2023-12-19'), ('RES 358-24', '2024-12-03'), ('RES 374-25', '2025-12-16'), ('RES 95-26', '2026-04-21'), ('RES 380-26', '2026-12-15')):
    check(m + ' is a yearly engineering award of $165,000', any('Pennoni' in t and '165,000' in t for t, in q('select description from agenda_items where measure_id=? and meeting_date=?', m, d)), True)
for m, d, w in (('RES 358-16', '2016-12-29', '18,982'), ('RES 159-19', '2019-06-18', '24,500'), ('RES 273-19', '2019-11-07', '92,500')): check(m, any('Pennoni' in t and w in t for t, in q('select description from agenda_items where measure_id=? and meeting_date=?', m, d)), True)
check('RES 28-22 is the $85,000 flood study', any('Pennoni' in t and '85,000' in t for t, in q("select text from pages where source_file like '2022-01-18_resolution%' and page_number in (25,26)")), True)
check('the November 2021 condemnation engineering award', any(re.search(r'25,000', t) and 'Pennoni' in t for t, in q("select text from pages where source_file like '2021-11-04_resolution%' and page_number=41")), True)
rows = []
for y, aw in _AW43.items():
    got = paid("upper(vendor) like '%PENNONI%' and substr(po_number,1,3)=?", y + '-'); a = sum(x for x, _ in aw)
    big = q("select po_number,round(sum(amount),2) s from payments where upper(vendor) like '%PENNONI%' and substr(po_number,1,3)=? group by 1 order by s desc limit 1", y + '-')[0]
    rows.append(('20' + y, f'{got:.2f}', f'{a:.2f}', f'{max(0, got - a):.2f}', '; '.join(r for _, r in aw), big[0], f'{big[1]:.2f}', 'through December 15, 2026' if y == '26' else ''))
save('engineer_orders_vs_awards.csv', ['order_year', 'paid_on_orders_of_that_year', 'awards_found', 'over_the_awards', 'awards', 'largest_order', 'largest_order_paid', 'note'], rows)
_ov = [(r[0], float(r[3])) for r in rows if float(r[3]) > 0]; check('engineer over its awards', (_ov, round(sum(v for _, v in _ov), 2)), ([('2018', 82487.0), ('2019', 91954.6), ('2023', 36611.61), ('2024', 61550.32), ('2025', 51478.04)], 324081.57))
# OOOOOOOOO the auditor's firm
_NV = "upper(vendor) like 'NISIVOCCIA%LLP%'"
check("auditor's 2025 orders", q(f"select po_number,round(sum(amount),2) from payments where {_NV} and po_number like '25-%' group by 1 order by 1"), [('25-00274', 161168.0), ('25-01713', 53550.0), ('25-03779', 32500.0)])
for m, d, w in (('RES 289-24', '2024-10-15', '175,000'), ('RES 277-25', '2025-10-21', '178,500'), ('RES 298-26', '2026-11-05', '182,070')): check(m, any('Nisivoccia' in t and w in t for t, in q('select description from agenda_items where measure_id=? and meeting_date=?', m, d)), True)
check("auditor's 2026 orders and the possible 2024 extra", (paid(f"{_NV} and po_number like '26-%'"), paid(f"{_NV} and po_number='24-04071'")), (127314.0, 18000.0))
check('no other 2025 award names the auditor', sorted({(d, m) for d, m in q("select meeting_date,measure_id from agenda_items where description like '%Nisivoccia%' and meeting_date>='2024-06-01' and meeting_date<'2026'")}), [('2024-06-06', 'RES 156-24'), ('2024-10-15', 'RES 289-24'), ('2025-10-21', 'RES 277-25')])
# PR4 police radios
_PM = "(upper(vendor) like '%CASCIANO%' or upper(vendor) like 'PMC ASSOC%')"
_pm = q(f"select po_number,round(sum(amount),2) s from payments where {_PM} group by 1 having s>30000 and po_number<>'25-04303' order by 1")   # 25-04303 ($31,541.90) came after the limit rose to $53,000
check('radio orders over the limit', (_pm, round(sum(s for _, s in _pm), 2), q(f'select count(*),round(sum(amount),2) from payments where {_PM}')[0]), ([('19-00963', 42416.97), ('21-04012', 30784.34), ('24-02918', 31288.5), ('24-04120', 90182.22)], 194672.03, (66, 544983.71)))
check('no Board paper names the radio dealer', [(f, p) for f, p, t in q("select source_file,page_number,text from pages where text like '%Casciano%' or text like '%CASCIANO%' or text like '%PMC Assoc%' or text like '%PMC ASSOC%'") if 'bill_list' not in f.lower()], [])
packet('2017-11-08_resolution', 3, '30,000'); check('the later radio order', paid("po_number='25-04303'"), 31541.9)
# PY0a the stipend payroll
_st = next(f for f in FILES if f.startswith('2026-01-06_bill_list')); _sp = [236583.32, 10000.0, 43333.33, 39166.67, 34266.66, 66833.33, 42983.33]
quote(_st, 7, 'PAYROLL STIPEND - DECEMBER 29, 2025'); [quote(_st, 7, f'{x:,.2f}') for x in _sp[1:]]; check('stipend payroll adds up', round(sum(_sp[1:]), 2), _sp[0]); packet('2026-01-06_minutes', 4, 'Stipend payroll')
# RE1 to RE3 the "One Nutley" school money
_NB43 = [('2022-06-07', 'Minutes, p.20', '2022-06-07_minutes', 20, 'one-year revenue contribution from the Board of Education for school crossing guards', '', 'Money from the schools to the Township, in the year the news later gives for the agreement'),
 ('2022-11-01', 'RES 287-22, packet p.9', '2022-11-01_resolution', 9, 'regarding the employ of a physician/school phys', '15400.00', 'The only 2022 shared-services vote with the schools I found: one more year of a school doctor'),
 ('2023-06-08', 'RES 138-23, packet p.13', '2023-06-08_resolution', 13, 'hereby authorize their ad-hoc subcommittee to work with the Board of Education subcommittee to establish and memorialize', '', 'Tells a subcommittee to work on an agreement'),
 ('2023-06-08', 'Tucci, minutes p.35', '2023-06-08_minutes', 35, 'But we never really formalized the way we go about doing things', '', 'Said the night of that vote'),
 ('2023-06-12', 'Township news post', '2023-06-12_news_17390', 1, 'passed a resolution to enter into a shared services agreement', '', 'Tells residents the Board voted to enter an agreement'),
 ('2023-08-01', 'ORD 3519 adopted', '2023-08-01_ordinance_BOC_Ord_3519', 1, '$600,000', '600000.00', 'Cites a Shared Use Agreement "on file or to be filed"'),
 ('2023-09-05', 'ORD 3527 adopted', '2023-09-05_ordinance_BOC_Ord_3527', 1, '$450,000', '450000.00', 'Same wording'),
 ('2023-11-09', 'Bill list p.2, order 23-03402', '2023-11-09_bill_list', 2, '600,000.00', '600000.00', 'Listed paid to the schools'),
 ('2023-12-19', 'Bill list p.1, order 23-03893', '2023-12-19_bill_list', 1, '100,000.00', '100000.00', 'Listed paid to the schools'),
 ('2024-01-22', 'Joint meeting notice', '2024-01-11_news_18593', 1, 'ceremonial signing of the Shared Use Agreement (Resolution No. 138-23)', '', 'The signing was set for after $700,000 was paid'),
 ('2025-07-15', 'Bill list p.1, order 25-02142', '2025-07-15_bill_list', 1, '116,850.00', '116850.00', 'Listed paid to the schools'),
 ('2025-07-01', 'ORD 3592 introduced, text p.1', '2025-07-01_ordinance_BOC_Ord_3592', 1, '$650,000', '650000.00', 'The posted text says $650,000; it was read aloud, noticed and adopted at $700,000'),
 ('2026-05-19', 'Bill list p.2, order 26-01501', '2026-05-19_bill_list', 2, '700,000.00', '700000.00', 'Listed paid to the schools'),
 ('2026-06-16', 'RES 155-26, packet p.9', '2026-06-16_resolution', 9, '$150,000.00', '150000.00', 'Cancelled as "unexpended" from the same $700,000'),
 ('2026-09-28', 'Township news post', '2026-09-28_news_23287', 1, '$550,000 from the municipality', '550000.00', 'Tells residents the Township paid $550,000'),
 ('2026-09-28', 'Township news post', '2026-09-28_news_23287', 1, 'The One Nutley Committee was established in 2022 through a shared-services agreement', '', 'The only 2022 vote I found was for a school doctor'),
 ('2026-10-01', 'Township news post', '2026-10-01_news_23422', 1, 'One Nutley was established in 2022 through a shared-services agreement', '', 'Same claim again')]
for d, a, f, p, w, v, n in _NB43: packet(f, p, w)
save('one_nutley_money.csv', ['date', 'record', 'words_on_the_page', 'amount', 'note', 'file', 'page'], [(d, a, w, v, n, found(f, p, w), p) for d, a, f, p, w, v, n in sorted(_NB43)])
_sp43 = q("select po_number,sum(amount),min(meeting_date) from payments where po_number in ('23-03402','23-03893','25-02142','26-01501') and (upper(vendor) like 'NUTLEY BOARD OF ED%' or upper(vendor) like 'TREASURER OF SCHOOL%') group by 1 order by 3")
check('school money under the three ordinances', (_sp43, sum(x[1] for x in _sp43), sum(x[1] for x in _sp43 if x[2] < '2024-01-22')), ([('23-03402', 600000.0, '2023-11-09'), ('23-03893', 100000.0, '2023-12-19'), ('25-02142', 116850.0, '2025-07-15'), ('26-01501', 700000.0, '2026-05-19')], 1516850.0, 700000.0))
check('ORD 3592 notice and adoption vote', (sum('700,000' in page(f, 1) for f in FILES if '2025' in f and '3592' in f and 'notice' in f), sorted(c for c, v in q("select commissioner,vote from votes where measure_id='ORD 3592' and meeting_date='2025-08-05'") if v == 'AYE')), (2, ['EVANS', 'KELLY', 'PETRACCO', 'SCARPELLI']))
packet('2025-07-01_minutes', 18, '700,000')
check('the only shared-services vote with the schools on a 2022 agenda', [(d, m) for d, m, t in q("select distinct meeting_date,measure_id,description from agenda_items where meeting_date like '2022%'") if re.search(r'shared (service|use)|one nutley', t, re.I) and re.search(r'board of education|school', t, re.I)], [('2022-11-01', 'RES 287-22')])
# RE3 the third spending figure equals a Town Hall plaza payment
check('the plaza order', (paid("po_number='24-02000' and amount=117600 and upper(vendor) like 'ZUCCARO%'"), q("select meeting_date,page_number from payments where po_number='24-02000' and amount=117600")), (117600.0, [('2024-09-03', 3)]))
packet('2024-04-02_resolution', 5, 'Zuccaro, Inc., 64 Commerce St, Garfield, NJ 07026 was the lowest responsible bidder at a Cost of $596,000.00')
def _near43(y, pat, *amounts):   # a row whose label matches, with these amounts on it or on the next two printed lines
    if APDF[y] is None: SKIPPED[0] += 1; return
    L = APDF[y].split('\n'); check(f'{pat} in the {y} audit', any(re.search(pat, l) and all(f'{a:,.2f}' in ' '.join(L[i:i + 3]) for a in amounts) for i, l in enumerate(L)), True)
# FF18 crossing guards
packet('2023-06-08_resolution', 1, 'BOE Contribution for Crossing Guards 0.00 300,000.00'); packet('2025-06-17_minutes', 29, 'This amendment includes an item of revenue for $300,000, which addresses the cost of crossing guards')
packet('2026-06-11_news_22824', 1, "As a way to financially assist the BOE's financial struggles, the BOC took on the cost of providing crossing guards")
_sl43 = [(f, p) for f, p, t in q("select source_file,page_number,text from pages where source_file like '%2026%' and text like '%300,000%' and lower(text) like '%crossing guard%'") if 'discontinued its $300,000 crossing guard contribution' in flat(t)]
check('the budget slide on crossing guards', len(_sl43) > 0, True)
in_audit(2017, 'Reimbursement for School Crossing Guards', 476000); in_audit(2018, 'Reimbursement for School Crossing Guards', 437715.40)
for y in (2022, 2023, 2025): in_audit(y, 'Board of Education Contribution for Crossing Guards', 300000)
_CG43 = [(2017, '476000.00', '437715.40', 'The money arrived in 2018 (2018 audit, p.17)'), (2022, '300000.00', '300000.00', 'Called a "one-year revenue contribution" (June 7, 2022 minutes, p.20)'),
 (2023, '300000.00', '0.00', 'Added by RES 127-23 on June 8, 2023. Budgeted, but nothing received (2023 audit, p.16)'), (2025, '300000.00', '300000.00', 'Added June 17, 2025 to cut the tax bill by about $30 (minutes, p.29)'), (2026, '0.00', '', 'The budget slides say the schools "discontinued" it; the Mayor\'s June 11, 2026 address says the Township "took on the cost" to help the schools')]
save('crossing_guard_money.csv', ['year', 'budgeted_from_the_schools', 'received', 'note'], _CG43)
# PY1 the hazmat pay line, and the County money for the same team
_HZ43 = [(2023, 156274, 156202.90, 'Paid out in 2024 (2024 audit, p.98)'), (2024, 163854, 10850, '$153,000 moved elsewhere by votes on December 17, 2024 and June 17, 2025; $4 lapsed (2025 audit, p.97)'), (2025, 176887, 0, 'Nothing spent by December 31, 2025 (2025 audit, p.21); $83,000 moved out on April 21, 2026 (RES 83-26)')]
_near43(2023, 'Hazardous Materials:', 156274); _near43(2024, 'Hazardous Materials:', 156274, 156202.90, 71.10); _near43(2024, 'Hazardous Materials:', 163854, 70854); _near43(2025, 'Hazardous Materials:', 70854, 10854, 10850, 4); _near43(2025, 'Hazardous Materials:', 176887)
for w in ('Hazmat Stipend S/W', '$97,156.46', '$90,000.00', '$4,156.46', '$3,000.00'): packet('2024-12-17_resolution', 3, w)
packet('2025-06-17_resolution', 13, 'HAZ MAT STIPEND S/W 60,000.00'); packet('2025-06-17_resolution', 13, 'UTILITIES- GASOLINE O/E 70,000.00'); packet('2025-06-17_resolution', 13, 'TO CAPITAL IMPROVEMENT FUND O/E'); packet('2026-04-21_resolution', 2, 'Haz-Mat Stipend S/W'); packet('2026-04-21_resolution', 2, '83,000.00'); packet('2026-09-01_resolution', 9, 'IN THE ANNUAL AMOUNT $157,500.00')
check('hazmat 2024 budget', 163854 - 93000 - 60000, 10854)
save('hazmat_pay_line.csv', ['budget_year', 'budgeted_for_hazmat_pay', 'paid_for_it', 'what_happened'], [(y, f'{a:.2f}', f'{b:.2f}', n) for y, a, b, n in _HZ43])
# FF8 the economic development reserve: opening, added, closing
_ER43 = [(2015, 0, 246000, 246000), (2016, 246000, 82000, 328000), (2017, 328000, 75150, 403150), (2018, 403150, 150000, 553150), (2019, 553150, 27200, 580350), (2020, 580350, 81495, 661845), (2021, 661845, 258849.97, 920694.97), (2022, 920694.97, 189782.75, 1110477.72), (2023, 1110477.72, 0, 1110477.72), (2024, 1110477.72, 117500, 1227977.72), (2025, 1227977.72, 0, 1227977.72)]
check('the reserve only grows', (all(round(a + b, 2) == c for _, a, b, c in _ER43), round(sum(b for _, _, b, _ in _ER43), 2)), (True, 1227977.72))
for y, a, b, c in _ER43:
    if y > 2015: in_audit(y, 'Economic Development Project', *[x for x in (a, b, c) if x])
_a15 = next(f for f in FILES if f.startswith('undated_financial_2015_Audit')); quote(_a15, 101, 'Economic Development Project 246,000.00 246,000.00'); quote(_a15, 92, 'Reserve for Economic Development Project 246,000.00')
packet('2015-01-06_minutes', 30, 'Economic Development Project Other Expenses $210,000.00'); packet('2021-03-16_resolution', 29, 'Econ Development O/E $160,000.00')
save('economic_development_reserve.csv', ['year', 'start_of_year', 'added', 'spent', 'end_of_year'], [(y, f'{a:.2f}', f'{b:.2f}', '0.00', f'{c:.2f}') for y, a, b, c in _ER43])
# FF3 health premiums taken after tax, and FF4 water projects spent ahead of borrowing
_aud34(2023, 'after-tax premiums', 'health insurance deductions, for certain employees, were being deducted after tax, and not pre-tax', 'comprehensive review of all years impacted', 'employee remediation will occur')
_aud34(2024, 'premium fix resolved, water bonds', 'pre-tax basis going forward and all new employees having their payroll information reviewed prior to receiving wages has been resolved', 'combined amount of $181,605', '2026 budget'); _aud34(2025, 'water bonds again', 'combined amount of $256,049', 'without the related debt being issued')
packet('2024-06-06_resolution', 15, 'correcting health insurance being withheld as a post-tax withholding'); packet('2024-06-06_resolution', 16, 'Not to Exceed $20,000'); packet('2024-09-03_resolution', 2, 'The Township has engaged an accounting firm to review all years impacted and report on its findings comprehensively')
# NF1 the Prism agreement: two votes on file, and a third change on the December 31, 2026 agenda (that agenda isn't in this database)
packet('2025-06-03_resolution', 13, 'same or similar form as the Prism/Nutley global settlement agreement'); packet('2025-07-15_resolution', 8, 'the parties have made modifications to the proposed form of settlement agreement and desire, for the avoidance of doubt, to re-authorize the execution')
check('both settlement votes', [(d, sum(v == 'AYE' for v, in q('select vote from votes where measure_id=? and meeting_date=?', m, d))) for m, d in (('RES 141-25', '2025-06-03'), ('RES 190-25', '2025-07-15'))], [('2025-06-03', 5), ('2025-07-15', 5)])
# NF2 the Mayor's former firm
_KV43 = [('2023-11-21', 'RES 296-23', 'AYE'), ('2024-12-03', 'RES 361-24', 'AYE'), ('2025-01-07', 'RES 8-25', 'AYE'), ('2025-08-05', 'RES 193-25', 'AYE'), ('2025-11-05', 'RES 299-25', 'AYE'), ('2025-11-17', 'RES 320-25', 'ABSENT'), ('2025-11-17', 'RES 321-25', 'ABSENT'), ('2026-01-06', 'RES 5-26', 'ABSENT'), ('2026-02-03', 'RES 28-26', 'AYE'), ('2026-06-04', 'RES 140-26', 'AYE')]
_OT43 = q("select contribution_date,contributor,amount from campaign_contributions where (upper(employer) like '%TOOLE%') and recipient like 'KELLY%' order by 1,3 desc")
check("the firm on Kelly's 2014 reports", ([(d, a) for d, _, a in _OT43], sum(a for _, _, a in _OT43), [d for d, c, _ in _OT43 if 'KELLY' in c.upper()]), ([('2014-05-12', 234.0), ('2014-05-20', 214.0), ('2014-09-21', 500.0)], 948.0, ['2014-05-12', '2014-05-20']))
check('partners to Tucci', (lambda r: (len(r), sum(x[0] for x in r)))(q("select amount from campaign_contributions where upper(employer) like '%TOOLE%' and recipient like 'TUCCI%'")), (6, 7000.0))
check('paid to the firm', q("select count(*),round(sum(amount),2) from payments where upper(vendor) like 'O''TOOLE SCRIVO%'")[0], (44, 276907.50))
_KT43 = [(d, m, v) for d, m, v in q("select distinct v.meeting_date,v.measure_id,v.vote from votes v join agenda_items a on a.measure_id=v.measure_id and a.meeting_date=v.meeting_date where v.commissioner='KELLY' and (a.description like '%Toole%' or a.description like '%Scrivo%') order by 1")]
check("Kelly's recorded votes on the firm", sorted((d, m, v) for d, m, v in _KT43 if d >= '2023-11'), _KV43)
_KS43 = [(d, m) for d, m, s in q("select distinct meeting_date,measure_id,sponsor from agenda_items where (description like '%Toole%' or description like '%Scrivo%') and sponsor like '%KELLY%' order by 1")]
check('Kelly brought the Prism contract', _KS43, [('2025-11-17', 'RES 321-25'), ('2026-11-05', 'RES 307-26'), ('2026-12-01', 'RES 367-26'), ('2026-12-15', 'RES 397-26')])
check('no posted minutes or packet mentions the old job', [(f, p) for f, p, t in q("select source_file,page_number,text from pages where source_file>='2020' and source_file<'2027' and (source_file like '%minutes%' or source_file like '%resolution%') and (lower(text) like '%toole%' or lower(text) like '%scrivo%')") if any(re.search(r'used to work|former(ly)? (firm|employ|associate|colleague)|my (old|former)|worked (there|with them|for them|at)|recus|conflict of interest|past relationship', flat(t)[max(0, m.start() - 350):m.end() + 350], re.I) for m in re.finditer(r'toole|scrivo', flat(t), re.I))], [])
# NF4 the fire station design contract
packet('2026-03-03_resolution', 20, 'for a sum not to exceed $10,900.00'); packet('2026-05-05_agenda', 3, 'Total: $16,800.00'); packet('2026-05-19_resolution', 2, 'is hereby rescinded'); packet('2026-05-19_resolution', 3, 'for the sum not to exceed $27,700.00')
check('fire station design', (10900 + 16800, q("select count(*) from votes where (measure_id='RES 54-26' and meeting_date='2026-03-03') or (measure_id='RES 107-26' and meeting_date='2026-05-05')")[0][0], [f for f in FILES if f.startswith('2026-05-05_resolution') and any('No. 107-26' in page(f, p) for p in range(1, 23))], paid("po_number='26-00755'")), (27700, 0, [], 14000.0))
# NF5 $15,000 to the sellers of 777
check("the sellers' 2026 payments", q("select meeting_date,page_number,po_number,amount,revenue_finance from payments where upper(vendor) like '777 NUTLEY%' and meeting_date like '2026%' order by 1"), [('2026-02-03', 1, '26-00157', 1750.0, 1750.0), ('2026-12-01', 2, '26-04166', 15000.0, 15000.0)])
check('no agenda item explains it', [(d, m) for d, m, t in q("select distinct meeting_date,measure_id,description from agenda_items where meeting_date like '2026%'") if re.search(r'777 (Nutley|Bloomfield)', t)], [])
# TR8 Medicare refunds: three $100 items to the same surname are something else
_M43 = q("select meeting_date,po_number,amount from payments where upper(vendor)='MAURO TUCCI' and amount>1000 order by 1")
check('Medicare refunds to Tucci', (len(_M43), round(sum(x[2] for x in _M43), 2), _M43[0][0], _M43[-1][0]), (18, 86328.0, '2018-06-07', '2026-12-01'))
check('votes on those lists', len(q("select distinct meeting_date from votes where measure_id='BILLS' and commissioner='TUCCI' and vote='AYE' and meeting_date in (" + ','.join('?' * len(_M43)) + ')', *[x[0] for x in _M43])), 13)
packet('2021-12-07_minutes', 7, "it's a Medicare reimbursement") if any("it's a Medicare reimbursement" in page(f, 7) for f in FILES if f.startswith('2021-12-07_minutes')) else packet('2021-12-07_minutes', 8, "Medicare reimbursement")
# TR9 two officials' listed income and two Township law firms
check('Genova Burns and McCarter', (q("select count(*),round(sum(amount),2) from payments where upper(vendor) like 'GENOVA%'")[0], q("select count(*),round(sum(amount),2) from payments where upper(vendor) like 'MCCARTER%'")[0], sorted(q("select i.name,s.year_of_service,s.filer from disclosure_items i join disclosure_statements s using(fds_id) where i.section='A' and (i.name like 'Genova%' or i.name like 'McCarter%')"))),
      ((18, 35859.93), (2, 15731.86), [('Genova Burns LLC', 2020, 'Joseph Michael Hannon'), ('Genova Burns LLC', 2026, 'Joseph Michael Hannon'), ('McCarter & English, LLP', 2020, 'Brenda C. Sherman')]))
# RDC the Roche tax appeals, RDD the Van Riper House lease
_rd = next(f for f in FILES if f.startswith('2019-03-05_resolution')); _dk = re.findall(r'\b\d{3,5}-1[678]\b', page(_rd, 7)[page(_rd, 7).find('Docket Nos'):].split('WHEREAS')[0]); check('20 tax appeals', (len(_dk), '5604.18' in page(_rd, 7)), (19, True))
packet('2019-03-05_resolution', 7, 'PROPERTY TAX APPEAL SETTLEMENT AGREEMENT BETWEEN THE TOWNSHIP OF NUTLEY AND PB NUTCLIF MASTER, LLC')
packet('2019-12-17_resolution', 16, 'commencing on December 18, 2019 and ending on December 17, 2039'); packet('2019-12-17_resolution', 16, 'rent $1.00 per year')
check('a town leases to a nonprofit by ordinance', 'the lease shall be authorized by resolution, in the case of a county, or by ordinance, in the case of a municipality' in law('N.J.S.A. 40A:12-14'), True)
packet('2019-03-05_resolution', 8, 'in a form and with conditions and revisions as deemed advisable by the Township Attorney')
# the title company payment the day after the 777 deed
packet('2025-12-02_bill_list', 2, '25-04024 GUARDIAN TITLE SERVICES, LLC 24,442.00'); packet('2025-12-02_minutes', 5, 'Aye, with the exception of Item Number 25-04024')
# OW1 a tax refund to the other building the brother's group bought
packet('2024-08-20_resolution', 5, 'in the amount of $16,661.10'); _rf = [float(x.replace(',', '')) for x in re.findall(r'800 BLOOM[FD]IELD AVE \$([\d,.]+)/2024', page(next(f for f in FILES if f.startswith('2024-08-20_resolution')), 5))]
check('refund on 12 units, and who was paid', (len(_rf), round(sum(_rf), 2), _one43("upper(vendor) like '800 NUTLEY%'")), (12, 9256.33, [('2024-09-17', 1, '24-02788', 9256.33)]))
check('the refund vote on the recording', [(r['result'], r['what_was_heard'], r['second']) for r in csv.DictReader(open(os.path.join(HERE, 'data', 'votes_heard_on_recordings.csv'))) if r['measure'] == 'RES 223-24'], [('Passed', 'Five ayes', '1431')])
packet('2025-09-16_minutes', 49, 'recused myself from every vote that had anything to do with any of that building'); packet('2025-09-16_minutes', 49, 'along with 800 Bloomfield Avenue and the parking lot on the corner')
packet('2026-03-12_other_board_Rent_Leveling', 1, 'the State exemption for rent control due to new construction did not apply'); packet('2025-12-16_resolution', 52, '777 Nutley LLC and 789 Bloomfield C95 LLC')
# every claim the other agents added, and what happened when I checked it (labels are theirs)
_OK, _PT, _FG, _NO, _HAD = 'Confirmed', 'Partly confirmed', 'Figures confirmed', 'Not rechecked', 'Confirmed, and already here'
_SITE = 'It rests on a download from a State or federal site that I can\'t open'; _CLS = 'It rests on closed-session minutes posted on a records site that blocks me'
_CL43 = [
 ('OOOOOOOOO', "The auditor got two 2025 orders that no vote names", _OK, 'The total is right. It missed RES 156-24 ($20,000, June 2024), which probably covers an $18,000 order from 2024', 'OOOOOOOOO'),
 ('PPPPPPPPP', "The engineer's orders passed every award found in five of ten years", _OK, 'Same totals on my corrected payment list', 'PPPPPPPPP'),
 ('QQQQQQQQQ', 'The uniform firm gave Petracco $200, and 110 days later Petracco brought its contract extension', _PT, 'The gift and the vote are on file. That the firm never filed a State statement rests on a download I can\'t open', 'PPPP'),
 ('PY0a', 'A separate stipend payroll paid all six departments on December 29, 2025', _OK, 'On the bill list. It came on top of the usual early-December extra pay', 'PY0a'),
 ('PY0b', "A back-pay payroll was dated five days before the chiefs' pay ordinances took effect", _PT, 'The payroll is on file (May 7, 2024 bill list, p.9). What it was for is not stated', ''),
 ('PY0c', "The chiefs' reported pay is about 16% over their pay ordinances", _NO, _SITE + '. Longevity and holiday pay could explain it', ''),
 ('PY0d', 'The code allows up to 11 weeks of leave at retirement, and a written policy says 100 days', _PT, 'The code text is on file (ORD 3496, p.5). I did not find the policy', ''),
 ('PY1', 'Hazmat pay is budgeted every year and mostly spent on something else', _OK, 'Three budget years traced through the audits', 'PY1'),
 ('PY2', 'The code still lets the Township pay staff up to 50% of the savings for skipping health coverage', _OK, 'State law allows at most 25% or $5,000 for waivers filed since 2010 (N.J.S.A. 40A:10-17.1). It missed that the Board cut its rate to 25% in May 2010 (RES 129-10). Only the code text is out of date. I did not find the rate paid now', 'this report'),
 ('PY3', 'Leave payouts reached $792,605.41 in 2025', _FG, 'My own finding on unused leave already covers the shortfall', 'GGGG'),
 ('PY4', 'Back pay in 2026 went out before the pay ordinances were adopted', _FG, 'Small, and labor contracts may have set the pay first', ''),
 ('PY6', "Ten union agreements aren't on the State labor board's list", _NO, _SITE, ''),
 ('PY7', 'No posted paper applies the $15,000 sick-leave cap to dispatchers', _FG, 'True of the posted papers. Newer contracts may not be posted', ''),
 ('RDA', 'The Township filed no housing plan for 2025 to 2035', _PT, "The State's own workbook lists Nutley as needing no new units and 85 repairs, so Evans was right about new units", ''),
 ('RDB', 'The 2025 housing-fee ordinance still waits for a State agency abolished in 2024', _PT, 'ORD 3578 does name that agency. What that means for spending the fund is a legal question', ''),
 ('RDC', 'Twenty Roche-site tax appeals were settled with no amount made public', _OK, 'All 20 case numbers are in the March 5, 2019 packet', 'RDC'),
 ('RDD', 'The Van Riper House was leased for $1 a year by resolution, not ordinance', _OK, 'The law in this database says "by ordinance" for a town', 'RDD'),
 ('RDE', "Invoices were wrongly charged to Prism's escrow, and the refund came partly from Township budgets", _HAD, 'New detail: a county board ordered the first part back on March 22, 2022 (RES 144-25)', 'PRISM_PEOPLE.md'),
 ('TR1', 'In closed session in 2019 the Board agreed to stop requiring a $100 permit fee', _NO, _CLS, ''),
 ('TR2', 'The 2019 closed minutes show State aid and budget cuts discussed as "contract negotiations"', _NO, _CLS, ''),
 ('TR3', 'Closed minutes record three decisions made in private', _NO, _CLS, ''),
 ('TR4', "Four records requests show no answer on a public request site", _NO, 'The site blocks me', ''),
 ('TR5', 'Four commissioners filed campaign reports 7 to 42 days late', _PT, 'The filing dates match my table. The due dates are theirs', ''),
 ('TR6', 'Closed minutes released from 2025 are blacked out down to the headings', _NO, 'The site blocks me', ''),
 ('TR7', 'Asked in 2026 for the vote on the Prism settlement, the Township said it had no records', _NO, 'I can\'t see the reply. Two votes approved that settlement (RES 141-25 and RES 190-25), so the answer would be wrong if it was given', 'NF1'),
 ('TR8', 'Tucci gets twice-yearly Medicare refunds and votes for the lists that pay them', _OK, 'Tucci explained them in public in 2021', 'TR8'),
 ('TR9', "Two officials' law firms were also Township vendors", _OK, 'Both reported the income to the State', 'TR9'),
 ('TR10', "A law firm reported giving Tucci $2,500, and Tucci's committee lists $1,000", _NO, _SITE, ''),
 ('FF1', "The 2025 audit says payroll backup wasn't kept and the contracts law was missed twice", _HAD, 'Same pages of the audit', 'PURCHASING_AND_GRANTS.md'),
 ('FF2', '$255,144.08 from the dissolved rescue squad has sat unused since 2022', _HAD, 'Same figure', 'ORGANIZATIONS.md'),
 ('FF3', "Some workers' health premiums were taken after tax for years", _OK, 'Two audits, a corrective plan and RES 156-24', 'FF3'),
 ('FF4', 'Two water bond ordinances were spent ahead of their borrowing', _OK, 'The gap grew from $181,605 to $256,049 in a year', 'FF4'),
 ('FF5', 'An old federal flood receivable stayed unchanged for years', _FG, 'My storm report already explains it as an outdated entry', 'STORM_MONEY_AND_OLD_PROJECTS.md'),
 ('FF6', 'At the end of 2023 the main fund owed other funds $19.5 million', _OK, 'Repaid in 2024. It looks like year-end timing', ''),
 ('FF7', 'Twelve small reserves did not move for 8 to 13 years', _FG, '$175,839.99 in all', ''),
 ('FF8', 'The economic development reserve has only grown', _OK, 'Eleven years of audits', 'FF8'),
 ('FF9', 'Taxpayers covered a $20,965.95 gap in police off-duty billing in 2018', _FG, 'The account closed in 2019', ''),
 ('FF10', '37 capital ordinances holding $3.5 million did not move in 2025', _FG, 'Ten of the oldest are already in my storm report', 'STORM_MONEY_AND_OLD_PROJECTS.md'),
 ('FF11', 'Leftover health insurance money was moved into the economic development line', _OK, 'RES 57-21, March 16, 2021', 'FF8'),
 ('FF12', 'A 2015 vote to cancel $210,000 was not carried out as written', _OK, 'The audit shows $246,000 moved into the reserve instead', 'FF8'),
 ('FF13', "Prior-year money was moved after the law's three-month window", _HAD, 'The $750,000 they could not explain is the extra pension bill in my finding LL', 'HH'),
 ('FF14', 'School money for crossing guards came late in 2017 and not at all in 2023', _OK, 'Both audits', 'FF18'),
 ('FF15', 'How $6,093,000 reached the trust reserves', _FG, 'Useful detail for my finding WW', 'WW'),
 ('FF16', '$195,560.16 of 2026 payroll was charged to the storm reserve', _FG, 'Most of it is from March, after winter storms', ''),
 ('FF17', "The State's aid sheets and the 2021 budget differ by $800,000", _NO, _SITE, ''),
 ('FF18', 'The $300,000 the schools owed in 2023 never appears', _OK, 'Checked on the page image. Residents were later given two different reasons', 'FF18'),
 ('FF19', 'Health contributions were collected a year late three times', _FG, 'Small amounts', ''),
 ('FF20', 'Refund income swings from $30,062.73 to $536,759.40 a year', _FG, 'Refunds and insurance dividends often do', ''),
 ('PR1', "The engineer's firm reported a $150 gift to Scarpelli 40 days before its contract", _PT, 'The contract wording is on file. The gift is only in their download', ''),
 ('PR2', 'Three firms paid $50,000 or more have no State statement for that year', _NO, _SITE, ''),
 ('PR3', 'Two garbage contracts should have been reported to the State Comptroller', _PT, "The contracts and the law are right. A page I can't find isn't a missed report", ''),
 ('PR4', 'Four police radio orders passed the bid limit with no vote naming the firm', _OK, 'No Board paper names the firm at all', 'PR4'),
 ('RE1', 'The Board cancelled $150,000 of school money it had already listed as paid', _OK, 'The Township then told residents it paid $550,000', 'RE1'),
 ('RE2', 'The One Nutley agreement was never approved with its terms', _OK, 'The 2023 vote told a subcommittee to write it', 'RE2'),
 ('RE3', 'One year of school-building spending matches a Town Hall payment to the cent', _OK, 'The audit gives no detail', 'RE3'),
 ('RE4', "Tucci chairs the insurance fund whose lawyer is a former Township Attorney's firm", _NO, "It rests on the fund's own papers, which I haven't read", ''),
 ('RE5', "The Township and the schools pay 28% of that fund's charges", _NO, "It rests on the fund's own papers, which I haven't read", ''),
 ('RE6', 'Four commissioners sat on the One Nutley committee, with no notices or minutes', _PT, 'I found no minutes either. Who sat on it rests on news posts', 'RE2'),
 ('RE7', 'A $500,000 State fire grant announced in 2024 has no Nutley vote', _NO, 'Most 2024 minutes are not posted, so this would prove little', ''),
 ('OW1', "Tucci voted for a tax refund on a building the brother's group had just bought", _OK, 'The recording has Tucci saying "Aye". It said nobody can tell who got the money; the September 17, 2024 bill list names 800 NUTLEY LLC', 'OW1'),
 ('OW2', "Ralph Lauren's building may owe $61,673 to $111,907 a year more", _NO, _SITE + '. Worth a lawyer\'s look if someone can download it', ''),
 ('OW3', "One of 777's owners also bought into a company Tucci voted on", _HAD, 'Same dates and votes', 'ZZZ'),
 ('OW4', 'One mailing address gets tax bills for 16 parcels', _NO, 'I did not copy private mailing details', ''),
 ('CN1', "A Township law firm's partners gave $14,500 to county party committees", _NO, _SITE, ''),
 ('CN2', "The engineer's firm gave to county party committees", _NO, _SITE, ''),
 ('CN3', "Law firms and Tucci's committee give different dates for the same gifts", _NO, _SITE, ''),
 ('CN4', 'Two Rent Leveling Board members report rental property or income', _OK, 'On their 2026 State forms. The minutes show no vote that stands out', 'this report'),
 ('CN5', 'The county party paid the Nutley party committee $7,300', _NO, _SITE, ''),
 ('CN6', "The library banks outside the Township's approved list", _NO, _SITE + '. The library has its own board', ''),
 ('Walsh Act, rank 1', 'About $9.9 million of leftover budget money was moved late', _HAD, 'My own count is $9,045,000, because I left out amounts I could not tie to one vote', 'HH'),
 ('Walsh Act, rank 2', "Two firms' campaign gifts fell inside their no-bid contracts", _HAD, 'Same gifts and votes', 'R'),
 ('Walsh Act, rank 3', "$770,000 of 777's price was most likely paid at closing", _PT, 'The audit does show it paid. The unposted April 15, 2025 bill list fits better than the closing', 'YYY'),
 ('Walsh Act, rank 5', "O'Toole Fernandez was a different firm from O'Toole Scrivo", 'Wrong', "The firm's own website says it was renamed in 2017", 'NF2'),
 ('Recheck of WWWW', 'My 2018 State checklist score should be 48, not 53', 'Wrong', 'The State\'s 2018 notice counts "prospective" answers, which gives 53, the 87 percent Evans announced. A later State workbook leaves them out', 'WWWW'),
 ('Recheck of my weights', 'The mistake counts behind my scores had stopped growing', _OK, 'Right. The counts now come from a tagged list of every mistake', 'mistake_evidence.csv'),
 ('Cursor branches', 'Code, wider file limits and a way to transcribe videos', 'Not a research claim', 'I read the code but took nothing from it. One branch would also collect residents\' zoning applications', '')]
save('other_agents_claims_checked.csv', ['their_label', 'what_they_said', 'result', 'what_I_found', 'where_it_is_here'], _CL43)
_R43 = {k: sum(r[2] == k for r in _CL43) for k in dict.fromkeys(r[2] for r in _CL43)}
check('results of checking the other agents', (_R43, len(_CL43)), ({'Confirmed': 24, 'Partly confirmed': 10, 'Not rechecked': 21, 'Figures confirmed': 11, 'Confirmed, and already here': 7, 'Wrong': 2, 'Not a research claim': 1}, 76))
# CN4 two members of the board that decides rent increases, and the waiver cap in State law
check('rent board members with rental property', sorted((s, p, t) for s, p, t in q("select s.filer,p.position,p.term_expires from disclosure_positions p join disclosure_statements s using(fds_id) where p.agency='Rent Leveling Board' and s.year_of_service=2026 and (s.filer like '%onaco%' or s.filer like '%Tedesco%')")), [('Stephen Tedesco', 'Member', '12/31/2025'), ('lori ann monaco ms', 'Member', '12/31/2025')])
check('the waiver cap in State law', '25%, or $5,000, whichever is less' in law('N.J.S.A. 40A:10-17.1'), True); packet('2010-05-18_minutes', 7, 'twenty five percent (25%) for the period June 1, 2010 to December 31, 2010') if any('June 1, 2010 to December 31, 2010' in page(f, 7) for f in FILES if f.startswith('2010-05-18_minutes')) else packet('2010-05-18_minutes', 8, 'June 1, 2010 to December 31, 2010')

# NF6 to NF8, State credits for the campus's tenants (WHO_BENEFITS_FROM_ON3.md). The State's own pages aren't in the database,
# so their words and amounts are typed in from the packets and are not rechecked here
_JL43 = 'State board packet, August 8, 2017, pp.2-4'; _NV43 = 'State board packet, December 12, 2017, pp.2-8'; _RL43 = 'State memo on Ralph Lauren, November 14, 2017 packet'
_SB43 = [('2017-07-13', 'Modern Meadow, Nutley', 3221750 * 10, 11, 11, 'Scrivo present and called the meeting to order', _JL43),
         ('2017-11-14', 'Ralph Lauren, Nutley', 3308500 * 10, 12, 12, 'Scrivo present and called the meeting to order', _NV43),
         ('2017-11-14', 'Quest Diagnostics, Clifton side', 5517250 * 10, 12, 12, 'Scrivo present and called the meeting to order', _NV43),
         ('2017-11-14', 'Quest Diagnostics, Clifton side, sales tax exemption', 5862302, 12, 12, 'Scrivo present and called the meeting to order', _NV43),
         ('2017-11-14', 'An energy company not on the campus', '', 11, 12, 'Chairman Scrivo recused himself because his firm represents the applicant.', _NV43)]
save('state_board_votes_2017.csv', ['date', 'whose_credit', 'most_it_could_pay', 'yes_votes', 'voting_members_present', 'what_the_minutes_say', 'source'], _SB43)
check('credits for the two Nutley tenants', sum(r[2] for r in _SB43 if r[1].endswith('Nutley')), 65302500)
_cr43 = lambda base: 250 * (base + 2500) + 518 * (base + 2500) // 2   # new jobs in full, kept jobs at half; the $2,500 is the other increases in the State's memo
check("Ralph Lauren's credit with and without the distressed label", (_cr43(4000), _cr43(3000), 10 * (_cr43(4000) - _cr43(3000))), (3308500, 2799500, 5090000))
for c, w in (('34:1B-246', 'within a distressed municipality but not qualifying under paragraph (1) of this subsection, $4,000 per year; (3) for a project in a priority area, $3,000 per year'),
             ('34:1B-243', 'to be facing serious fiscal distress'), ('34:1B-243', 'not located within a distressed municipality and which: a. are designated pursuant to the "State Planning Act,"'),
             ('52:27D-304.3', 'exempt from responsibility for any fair share prospective need obligation'), ('40A:20-11', 'influencing the locational decisions of probable occupants')):
    check(f'{c}: {w[:40]}', w in flat(law('N.J.S.A. ' + c)), True)
packet('2022-10-04_attachment_Franklin_Ave', 44, 'places the Township of Nutley in Planning Area 1')
_HM43 = [('2017-06-08', "Prism's Eugene Diaz, to the Board", 'its status with the EDA', '2017-06-08_minutes', 22, 'Prism says it is seeking State incentives for the site, in general terms'),
         ('2017-11-14', "Ralph Lauren's chief executive, certified to the State", 'but for the Grow New Jersey award, the creation and/or retention of jobs would not occur', _RL43, 77, 'The State approves up to $33,085,000. Typed in from the memo'),
         ('2018-07-03', 'Prism, to the Board', 'Ralph Lauren Corporation has executed a lease', '2018-07-03_minutes', 11, 'The lease is signed'),
         ('2018-07-03', 'Prism, to the Board', 'will last more than a decade and a half', '2018-07-03_minutes', 12, 'How long the lease runs'),
         ('2018-07-03', 'Prism, to the Board', 'requires action by the Township', '2018-07-03_minutes', 12, 'The lease depended on parking and other work'),
         ('2018-11-07', 'Commissioner Evans, to residents', 'the building that will be occupied by Ralph Lauren', '2018-11-07_minutes', 135, 'A tax deal is being negotiated'),
         ('2019-03-05', 'Commissioner Evans', 'critical to securing that leasehold, and having that tenant', '2019-03-05_minutes', 87, 'At the hearing on the tax deal'),
         ('2019-03-05', 'Ordinance 3416', 'would not be feasible without such assistance', '2019-03-05_ordinance_Ord_3416', 2, 'Adopted 5-0'),
         ('2019-03-05', "Prism's Eugene Diaz", "what's in it for Prism?", '2019-03-05_minutes', 96, 'The question Diaz raised'),
         ('2019-03-05', "Prism's Eugene Diaz", 'important thing for us is certainty', '2019-03-05_minutes', 97, 'And the answer')]
save('help_for_100_metro.csv', ['date', 'who', 'words_on_the_page', 'file', 'page', 'note'], [(d, who, w, f if f == _RL43 else found(f, p, w), p, n) for d, who, w, f, p, n in _HM43])
check('ORD 3416 vote', q("select vote,count(*) from votes where meeting_date='2019-03-05' and measure_id='ORD 3416' group by 1"), [('AYE', 5)])
_SC43 = re.compile(r'tax credits?|Grow N(?:ew|J)|Economic Development Auth|\bN?J?EDA\b|State (?:grants?|incentives?|awards?)', re.I)
_hit43 = lambda rows: (len(rows), sum(bool(_SC43.search(flat(t))) for _, _, t in rows))
check('the search for State credits finds a page that has one', _hit43(q("select source_file,page_number,text from pages where source_file like '2017-06-08_minutes%' and page_number=22")), (1, 1))
check('pages naming Ralph Lauren or its building, and those that mention a State credit', _hit43(q("select source_file,page_number,text from pages where source_file between '2017-11-14' and '2020-01' and (text like '%Ralph Lauren%' or text like '%100 Metro%')")), (72, 0))
check('the 2019 hearing, pages 86 to 100', _hit43(q("select source_file,page_number,text from pages where source_file like '2019-03-05_minutes%' and page_number between 86 and 100")), (15, 0))
_fm43 = q("select source_file,page_number,text from pages where text like '%Scrivo%' and source_file>='2017' and source_file not like 'N.J.%'")
check('pages naming the law firm since 2017, and those that mention the State board', (len(_fm43), sum(bool(re.search(r'Economic Development Auth|\bN?J?EDA\b|Grow N(?:ew|J)', flat(t), re.I)) for _, _, t in _fm43)), (109, 0))   # "tax credits" alone also means residents' property tax credits, so it isn't used here
packet('2018-10-02_minutes', 34, "we've received a total of $21,525,000"); packet('2018-11-07_minutes', 132, 'we went to the State and'); packet('2018-11-07_minutes', 133, 'actually wrote modifications to the existing Transitional Aid definition that actually allowed a town like Nutley to be included')
packet('2018-11-07_minutes', 133, 'Nutley did not qualify')
_DL43 = [("The Township's budget", 'State aid after Roche left', 'in serious fiscal distress', '21525000.00', '2015-12-15_minutes', 141, 'The total is what Evans told residents on October 2, 2018 (p.34)'),
         ("Prism's tenant", 'A larger State credit for Ralph Lauren', 'Nutley Township is a designated Distressed Municipality', '5090000.00', _RL43, 78, 'My calculation: $4,000 a job against $3,000, for ten years. Typed in from the memo'),
         ("The Township's housing plans", 'No new affordable homes to plan for until 2035', "because every ten years they look at it, and right now, we're exempt", '', '2025-05-06_minutes', 84, "The State's workbook lists Nutley among 47 qualified urban aid towns. It still counts 85 homes that need repair"),
         ("The Township's housing plans", 'The exemption sought in 2018', 'Nutley is an urban aid distressed city', '', '2018-03-06_minutes', 38, 'Evans, to a resident'),
         ("The Township's budget", 'How Nutley came to qualify', 'Nutley ranked number 323 on the list', '', '2018-11-07_minutes', 133, 'Evans: it qualified because of the change Nutley helped write in 2013')]
save('distressed_label.csv', ['who_it_helps', 'benefit', 'words_on_the_page', 'amount', 'file', 'page', 'note'], [(a, b, w, v, f if f == _RL43 else found(f, p, w), p, n) for a, b, w, v, f, p, n in _DL43])
check("the owner's 2025 saving at 100 Metro Boulevard", [r['owner_saved'] for r in csv.DictReader(open(os.path.join(HERE, 'data', 'on3_who_benefits.csv'))) if r['property'] == '100 Metro Boulevard' and r['year'] == '2025'], ['475541.27'])

# ---------- forty-fourth review: THE_BIG_PICTURE.md ----------
_r44 = lambda n: list(csv.DictReader(open(os.path.join(HERE, 'data', n))))
_lab44 = {r['label'] for r in _r44('findings_index.csv')}
def _labels44(name, labels):   # every finding named in a hand-made table exists
    for l in labels:
        if l and l not in _lab44: bad.append(f'{name}: no finding {l}')
# BP1 two costs that left the municipal line, and the ranking of 22 towns with them put back
_W44 = {}
for x in _r44('essex_levy_by_year.csv'): _W44.setdefault(x['town'], {})[int(x['year'])] = {k: float(x[k]) for k in ('municipal', 'library', 'school', 'county', 'whole_bill')}
check('22 towns, 8 years', (len(_W44), {len(v) for v in _W44.values()}), (22, {8}))
check('same State figures as the earlier table', [x['town'] for x in _r44('essex_tax_comparison.csv') if [_W44[x['town']][y][k] for k in ('municipal', 'school', 'whole_bill') for y in (2018, 2025)] !=
      [float(x[f'{k}_levy_{y}']) for k in ('municipal', 'school', 'total') for y in (2018, 2025)]], [])
_sh44 = {int(x['year']): x for x in _r44('shared_aid_by_year.csv')}
for y, x in _sh44.items():
    for k in ('passed_to_schools', 'passed_to_county'):
        v = f'{float(x[k]):,.2f}'
        if v not in page(x['source_file'], int(x['page'])) and v[:-3] not in page(x['source_file'], int(x['page'])): bad.append(f'shared aid {y}: {v} not on the page')
check('aid passed on, 2014 to 2021', tuple(round(sum(float(x[k]) for x in _sh44.values()), 2) for k in ('passed_to_schools', 'passed_to_county')), (13591821.09, 4616848.96))
_KEPT = (1352920 - 79705) + (427238 - 25774)
for v in ('1,352,920', '79,705', '427,238', '25,774'): packet('2021-08-03_resolution', 11, v)
_MOVED = {2024: 2859674, 2025: 5243724}; _BILLED = {2024: 1745072.51, 2025: SEWER[2025]}
check('aid kept in 2021 and sewer cost moved', (_KEPT, _MOVED[2025]), (1674679, 2673760 + 185914 + 2202589 + 181461))
_sch = lambda y: float(_sh44[y]['passed_to_schools']) if y in _sh44 else 0
_M44 = [('Municipal tax, as printed', 'municipal', lambda y: 0), ('Municipal tax, with the State aid put back', 'municipal', lambda y: _KEPT * (y >= 2021)),
        ('Municipal tax, with the sewer cost put back', 'municipal', lambda y: _MOVED.get(y, 0)), ('Municipal tax, with both put back', 'municipal', lambda y: _KEPT * (y >= 2021) + _MOVED.get(y, 0)),
        ('School tax, as printed', 'school', lambda y: 0), ('School tax before shared State aid', 'school', _sch), ('County tax, as printed', 'county', lambda y: 0),
        ('Whole bill, as printed', 'whole_bill', lambda y: 0), ('Whole bill, with the sewer cost put back', 'whole_bill', lambda y: _MOVED.get(y, 0)),
        ('Whole bill, with sewer charges collected', 'whole_bill', lambda y: _BILLED.get(y, 0))]
_rk44 = []
for a, b in ((2018, 2025), (2023, 2025), (2020, 2021)):
    for n, k, add in _M44:
        g = {t: 100*((v[b][k] + (add(b) if t == 'Nutley' else 0))/(v[a][k] + (add(a) if t == 'Nutley' else 0)) - 1) for t, v in _W44.items()}
        s = sorted(g.values(), reverse=True); o = sorted(v for t, v in g.items() if t != 'Nutley')
        _rk44.append((f'{a} to {b}', n, f"{g['Nutley']:.2f}", s.index(g['Nutley']) + 1, f'{o[10]:.2f}'))
save('whole_bill_rankings.csv', ['period', 'measure', 'nutley_growth_percent', 'nutley_place_of_22', 'middle_of_the_other_21_towns_percent'], _rk44)
_rk = {(p, n): (float(g), r) for p, n, g, r, _ in _rk44}
check('Essex places', [_rk[('2018 to 2025', n)] for n, _, _ in _M44], [(10.21, 20), (14.41, 18), (23.38, 10), (27.58, 7), (23.97, 4), (19.69, 10), (8.22, 7), (16.96, 11), (21.53, 6), (22.52, 6)])
check('Essex places, shorter periods', [_rk[('2023 to 2025', _M44[i][0])] for i in (0, 2, 7, 8)] + [_rk[('2020 to 2021', _M44[i][0])] for i in (0, 1, 4, 7)],
      [(4.36, 19), (16.83, 1), (4.89, 11), (8.98, 2), (-0.48, 20), (3.65, 6), (7.55, 1), (4.77, 3)])
_n44 = _W44['Nutley']; check('the 2024 bill with and without the moved sewer cost', (round(100*(_n44[2024]['whole_bill']/_n44[2023]['whole_bill'] - 1), 2), round(100*((_n44[2024]['whole_bill'] + _MOVED[2024])/_n44[2023]['whole_bill'] - 1), 2)), (2.05, 4.29))
for p, w in ((18, 'while the municipal side goes down a little bit'), (18, "it's just right pocket/left pocket"), (19, 'because under the rules, it has to'), (20, 'the municipal budget is up 3.69 percent')): packet('2021-08-17_minutes', p, w)
for w in ('the allocation of aid to the School and County was not possible', 'a distortive impact when comparing tax rate changes'): quote('undated_financial_2021_Adopted_Budget_Presentation_faed01.pdf', 3, w)
# BP2 last-minute cuts and who paid for them
_cut44 = _r44('last_minute_cuts.csv')
for x in _cut44:
    for k, f, p in (('first_levy', 'first_file', 'first_page'), ('final_levy', 'final_file', 'final_page')):
        if f'{float(x[k]):,.2f}' not in page(x[f], int(x[p])): bad.append(f"last-minute cuts {x['budget_year']}: {x[k]} not on the page")
    if x['words'] and x['words_page'].isdigit(): quote(x['words_file'], int(x['words_page']), x['words'])
_sum44 = lambda a, b: (round(sum(float(x['cut']) for x in _cut44 if a <= int(x['budget_year']) <= b), 2), sum(float(x['moved_to_another_bill']) for x in _cut44 if a <= int(x['budget_year']) <= b))
check('cuts and the part moved', (_sum44(2021, 2025), _sum44(2017, 2025)), ((4783213.0, 2811679.0), (6358194.95, 3287679.0)))
check('shares, and without 2021', tuple(round(100*b/a, 1) for a, b in (_sum44(2021, 2025), _sum44(2017, 2025), _sum44(2022, 2025))), (58.8, 51.7, 44.6))
packet('2017-09-05_resolution', 1, 'Reimbursement for School Crossing Guards 0 476'); packet('2023-06-08_resolution', 1, 'BOE Contribution for Crossing Guards 0.00 300,000.00')
for v in ('2,149,142', '2,386,142'): check(f'2024 sewer rents {v}', any(v in page(f, p) for f in FILES if f.startswith('2024-06-18_resolution') for p in range(11, 15)), True)
# BP3 when each budget was first shown
for x in _r44('budget_first_shown.csv'):
    quote(x['source_file'], int(x['page']), x['words'])
    if x['election_day']: check(f"days before the {x['budget_year']} election", int(x['days_before_election']), (dt.date.fromisoformat(x['election_day']) - dt.date.fromisoformat(x['budget_introduced'])).days)
check('election budgets', [int(x['days_before_election']) for x in _r44('budget_first_shown.csv') if x['election_day']], [56, 35, 21, 7, -7])
check('latest first showing in 19 years', max((x['budget_introduced'][5:], x['budget_year']) for x in _r44('budget_first_shown.csv')), ('05-21', '2024'))
# BP4 which way the mistakes lean
from math import comb
_e44 = _r44('direction_of_errors.csv'); _labels44('direction_of_errors.csv', [x['finding'] for x in _e44])
_wr = [x for x in _e44 if x['result'] in ('Wrong or incomplete', 'Partly right')]
_lean = lambda kind: tuple(sum(x['kind'] == kind and x['leans'] == l for x in _wr) for l in ("Helps the Township's case", 'Hurts it', 'Neither'))
check('leans', [_lean(k) for k in ('Told to residents', 'Asked residents for money', 'State form, something at stake', 'Routine form', 'Other paperwork')], [(47, 0, 1), (3, 0, 0), (11, 0, 0), (5, 4, 1), (0, 0, 9)])
check('held up, and could not be tested', tuple(sum(x['result'] == r for x in _e44) for r in ('Held up', "Can't tell")), (13, 4))
check('chance of that split between the two kinds of form', round(comb(9, 4)/comb(20, 4), 3), 0.026)
# BP5 who is watching
_w44 = _r44('who_is_watching.csv'); _labels44('who_is_watching.csv', [x['finding'] for x in _w44])
check('normal results by who checks', [(sum(x['who_checks'] == g and x['result'] == 'Checked out as normal' for x in _w44), sum(x['who_checks'] == g for x in _w44)) for g in dict.fromkeys(x['who_checks'] for x in _w44)], [(10, 14), (5, 23), (9, 45)])
check('reports named', [x['report'] for x in _w44 if not os.path.exists(os.path.join(HERE, x['report']))], [])
# BP6 do the weak ties add up? Each firm is compared with the 50 firms nearest in size (30 for professional firms only)
_t44 = _r44('tie_test_rows.csv')
def _tie44(rows, pick, n):
    R = sorted(rows, key=lambda r: (float(r['paid_2016_to_2026']), -int(r['firm_no']))); X = {r['firm_no'] for r in R if pick(r)}
    P = []
    for i, r in enumerate(R):
        if r['firm_no'] in X:
            near = [o['gift_tie'] == 'yes' for o in R[max(0, i-n):i+n+1] if o['firm_no'] not in X]; P.append(sum(near)/len(near))
    hit = sum(r['gift_tie'] == 'yes' for r in R if r['firm_no'] in X); D = [1.0]
    for p in P: D = [(D[j] if j < len(D) else 0)*(1-p) + (D[j-1]*p if j else 0) for j in range(len(D)+1)]
    return len(X), hit, round(sum(P), 1), round(sum(D[hit:]), 3)
_is = lambda k: (lambda r: r[k] == 'yes'); _pro = [r for r in _t44 if r['professional_work'] == 'yes']; _con = [r for r in _t44 if r['professional_work'] == 'no']
_any = lambda r: any(r[k] == 'yes' for k in ('emergency', 'voted_late', 'just_under_limit', 'neighboring_orders', 'several_large_orders', 'vendor_not_named', 'confirmed_later'))
_g44 = [(n, v, *_tie44(rows, pick, k)) for n, v, rows, pick, k in (
    ('Emergency award', 'All firms with a vote', _t44, _is('emergency'), 25), ('Contract voted after it began', 'All firms with a vote', _t44, _is('voted_late'), 25),
    ('Contract voted after it began', 'Professional firms only', _pro, _is('voted_late'), 15), ('Change order', 'All firms with a vote', _t44, _is('change_order'), 25),
    ('Change order', 'Professional firms only', _pro, _is('change_order'), 15), ('Change order', 'Other contractors only', _con, _is('change_order'), 15),
    ('Order just under the bid limit', 'All firms with a vote', _t44, _is('just_under_limit'), 25), ('Back-to-back orders past the limit', 'All firms with a vote', _t44, _is('neighboring_orders'), 25),
    ('Large order, vendor never named', 'All firms with a vote', _t44, _is('vendor_not_named'), 25), ('Any of these except change orders', 'All firms with a vote', _t44, _any, 25))]
save('tie_group_test.csv', ['exception', 'compared_with', 'firms', 'with_a_gift_tie', 'expected_by_chance', 'chance_of_this_many_or_more'], _g44)
print('tie test', [(a[:12], b[:5], *r) for a, b, *r in _g44])
check('firms in the tie test', (len(_t44), sum(r['gift_tie'] == 'yes' for r in _t44), len(_pro), sum(r['gift_tie'] == 'yes' for r in _pro)), (286, 15, 76, 10))
# BP7 money with a label, BP8 State aid
for x in _r44('labelled_money.csv'):
    if x['figure_in_report'] not in open(os.path.join(HERE, x['report'])).read(): bad.append(f"labelled money: {x['figure_in_report']} is not in {x['report']}")
_labels44('labelled_money.csv', [x['finding'] for x in _r44('labelled_money.csv')])
check('labelled money by pattern', [(p, sum(x['pattern'] == p for x in _r44('labelled_money.csv'))) for p in ('Sitting', 'Used for something else', 'Drained', 'Not collected')], [('Sitting', 9), ('Used for something else', 5), ('Drained', 1), ('Not collected', 1)])
quote('undated_financial_2026_Adopted_Municipal_Budget_Presentation_with_Certified_Tax_Rate_b0b9f4.pdf', 20, 'it has doubled since 2015')
for f, p, v in (('undated_financial_2015_Adopted_Municipal_Budget_7cea48.pdf', 12, '8,147,630'), ('undated_financial_2026_Adopted_Municipal_Budget_7efcce.pdf', 18, '5,310,204.37')): quote(f, p, v)
check('State aid, 2015 to 2026', (192939 + 2454691, 192939 + 2454691 + 5500000, round(100*(5310204.37/8147630 - 1)), round(5310204.37/2647630, 1), round(100*(5310204.37/(8147630 - 2627340 - 935700) - 1))), (2647630, 8147630, -35, 2.0, 16))
_sh44 = {x['year']: x for x in _r44('shared_aid_by_year.csv')}; _nl44 = {x['year']: x for x in _r44('essex_levy_by_year.csv') if x['town'] == 'Nutley'}
check('share of the 2021 school and county jump that was aid no longer shared', [round(100*(float(_sh44['2020']['passed_to_'+a]) - float(_sh44['2021']['passed_to_'+a]))/(float(_nl44['2021'][b]) - float(_nl44['2020'][b]))) for a, b in (('schools', 'school'), ('county', 'county'))], [34, 34])
# the map of every finding, and the papers that would settle most
_m44 = _r44('finding_map.csv'); check('every finding is on the map once', sorted(x['finding'] for x in _m44) == sorted(_lab44), True)
_HB = ['Not shown', 'Two versions', 'Limit or step skipped', 'Tie not mentioned', 'Moved or parked', 'Out of order', 'Background']
_ha = [(a, sum(x['area'] == a for x in _m44), *[sum(x['area'] == a and h in (x['main_habit'], x['second_habit']) for x in _m44) for h in _HB]) for a in sorted({x['area'] for x in _m44}, key=lambda a: (-sum(x['area'] == a for x in _m44), a))]
save('habit_by_area.csv', ['area', 'findings'] + [h.lower().replace(' ', '_') for h in _HB], _ha)
check('areas where each habit appears', [sum(r[i] > 0 for r in _ha) for i in range(2, 9)], [15, 14, 11, 7, 9, 11, 13])
print('habits', {h: sum(r[i+2] for r in _ha) for i, h in enumerate(_HB)}, 'least not shown', min(r[2] for r in _ha))
_p44 = _r44('papers_that_settle_most.csv'); _pl = [l for x in _p44 for l in x['findings'].split()]; _labels44('papers_that_settle_most.csv', _pl)
check('papers', (len(_p44), len(_pl), len(set(_pl)), [x['paper'] for x in _p44 if int(x['how_many']) != len(x['findings'].split())]), (12, 82, 82, []))
_labels44('unsure_connections.csv', []); check('unsure connections', (len(_r44('unsure_connections.csv')), [x['report'] for x in _r44('unsure_connections.csv') if not os.path.exists(os.path.join(HERE, x['report']))]), (13, []))
check('round payments fit $80 an hour', [(r, all(round(a/r*2, 6) % 1 == 0 for a in (2880, 2400, 2800, 3640, 3840))) for r in range(40, 151, 5) if all(round(a/r*2, 6) % 1 == 0 for a in (2880, 2400, 2800, 3640, 3840))], [(40, True), (80, True)])
# the departments side by side
_ac44 = collections.Counter(x['introduced_by'] for x in _r44('award_certifications.csv')); _nc44 = collections.Counter(x['introduced_by'] for x in _r44('award_certifications.csv') if x['says_finance_chief_certified_or_will'] != 'yes')
_lt44 = collections.Counter(x['introduced_by'] for x in _r44('late_start_contracts.csv')); _em44 = collections.Counter(x['introduced_by'].title() for x in _r44('emergency_contracts.csv'))
_dp44 = [(c, _ac44[c], _nc44[c], _lt44[c], _em44[c]) for c in ('Tucci', 'Scarpelli', 'Evans', 'Petracco', 'Kelly')]
save('commissioners_side_by_side.csv', ['commissioner', 'new_contracts_read', 'with_no_money_certificate', 'voted_a_month_or_more_late', 'emergency_awards'], _dp44)
check('commissioners side by side', _dp44, [('Tucci', 74, 7, 16, 4), ('Scarpelli', 36, 0, 13, 0), ('Evans', 15, 0, 10, 4), ('Petracco', 10, 0, 12, 3), ('Kelly', 9, 0, 2, 0)])
_nn44 = collections.Counter(); _na44 = collections.Counter()
for x in _r44('large_orders_vendor_not_named.csv'): _nn44[x['department']] += 1; _na44[x['department']] += float(x['total'])
check('large orders with no vendor named, by department', (sum(_nn44.values()), _nn44['Public Safety'], _nn44['Parks and Public Property'], _nn44['Public Works']), (56, 22, 21, 10))
# every finding cited in the report exists, and its tables are filled with the figures above
_bp44 = open(os.path.join(HERE, 'THE_BIG_PICTURE.md')).read()
_labels44('THE_BIG_PICTURE.md', re.findall(r'\[([A-Z]{1,9}|[A-Z]{2}\d+[a-z]?)\]\(', _bp44))
for w in ('27.6%', '7th', '59%', '$2,811,679', '$4,783,213', '$1,674,679', '$5,243,724', '35%', '$8,147,630', '279 findings', '26.1%', '9th'): check(f'big picture says {w}', w in _bp44, True)

# ---------- forty-fifth review: WASHINGTON_AVENUE_WAREHOUSE.md, THE_TOWNS_OWN_PLAN.md, NUTLEY_BESIDE_ITS_NEIGHBORS.md and the new rates ----------
# The Master Plan, State files, court rulings, neighbors' minutes and the newsletter are outside pages, so they can't be rechecked here.
# Every row that cites a Township file is looked up on its page.
_F45 = set(FILES)
def _look45(name, src, pg, words):
    n = 0
    for x in _r44(name):
        if x[src] in _F45 and x[pg].isdigit() and x[words]: quote(x[src], int(x[pg]), x[words]); n += 1
    return n
check('rows looked up on a Township page', [_look45(*a) for a in (('warehouse_rule_timeline.csv', 'source', 'page', 'words_there'), ('master_plan_vs_actions.csv', 'source', 'page', 'words_there'), ('resident_survey_2019.csv', 'where_it_is', 'page', 'exact_words'), ('ordinance_start_dates.csv', 'file', 'page', 'exact_words'))], [26, 6, 8, 10])
# WH1 to WH5 the warehouse
_APP = '2026-09-16_planning_board_Planning_Board_attachment_536-544_Washington_Avenue_f85a76.pdf'
_letters = lambda t: re.sub(r'[^a-z0-9]', '', re.sub(r' X\*?(?= |$)', '', t).lower())   # the applicant's X marks sit inside the lines
for x in _r44('warehouse_missing_items.csv'):
    for col, pp in (('may_6_letter_says', (1, 2)), ('township_checklist_says', (11, 12, 13))):
        if not any(_letters(x[col])[:60] in _letters(page(_APP, p)) for p in pp): bad.append(f"missing items {x['checklist_line']}: {col} is not on the application's pages {pp}")
# the "APR 07 2026" stamp on page 3 was read by eye
for p, w in ((8, '18 Preliminary & Final Major Site Plan Sets'), (11, 'Date certified as complete'), (13, 'See attached Waiver Memorandum'), (14, 'not fronting along a county road')): quote(_APP, p, w)
_d45 = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
check('plan to ban, court ruling to ban, Planning Board vote to ban, 20 days after the vote', (_d45('2012-12-19', '2026-04-07'), _d45('2025-02-04', '2026-04-07'), _d45('2025-03-05', '2026-04-07'), dt.date(2026, 4, 7) + dt.timedelta(20)), (4857, 427, 398, dt.date(2026, 4, 27)))
for c, w in (('N.J.S.A. 40:74-4', '20 days from the time of its final passage'), ('N.J.S.A. 40:74-5', '15%'), ('N.J.S.A. 40A:31-10', 'prescribe and, from time to time, alter rates'), ('N.J.S.A. 40:55D-10.5', 'date of submission of an application for development'), ('N.J.S.A. 40:55D-3', 'the application form and all accompanying documents required by ordinance'), ('N.J.S.A. 40:55D-10', 'the right of cross-examination shall be permitted to all interested parties'), ('N.J.S.A. 40:55D-89', 'every 10 years')):
    if w.lower() not in law(c).lower(): bad.append(f'law {c} no longer says {w!r}')
if 'immediate preservation of the public peace, health or safety' not in law('N.J.S.A. 40:74-4'): bad.append('the urgent exception is not in 40:74-4')
check('urgency claimed in the ban or the December 1 rates', [f for f in FILES if re.search(r'2026-04-07_ordinance_BOC_Ord_3608|2026-12-01_ordinance_BOC_Ord_363[45]', f) and any(re.search('urgen|immediate preservation', page(f, p), re.I) for p in range(1, 6))], [])
# MP1, MP2 and SV1 the plan and the survey
_mp45 = _r44('master_plan_2022_answers.csv'); _all45 = _mp45[-1]
check('2022 answers add up', [sum(int(x[k]) for x in _mp45[:-1]) for k in ('answers', 'still valid', 'partly valid', 'needs more study', 'dropped', 'describes something done')], [int(_all45[k]) for k in ('answers', 'still valid', 'partly valid', 'needs more study', 'dropped', 'describes something done')])
check('2022 answers', (_all45['answers'], _all45['still valid']), ('88', '64'))
check('RES 154-24 votes', sorted(q("select distinct commissioner,vote from votes where measure_id='RES 154-24'")), [('EVANS', 'AYE'), ('KELLY', 'ABSENT'), ('PETRACCO', 'AYE'), ('SCARPELLI', 'ABSENT'), ('TUCCI', 'AYE')])
check('days from the 2022 review to its endorsement, and to the vote hiring its author', (_d45('2022-12-14', '2024-06-06'), _d45('2022-12-14', '2023-03-07')), (540, 83))
check('planner paid for the 2022 review', paid("po_number='23-01020'"), 8032.5)
check('Topology, October 2019 to October 2020', (paid("upper(vendor) like 'TOPOLOGY%' and meeting_date between '2019-10-01' and '2020-10-31'"), q("select count(*) from payments where upper(vendor) like 'TOPOLOGY%' and meeting_date between '2019-10-01' and '2020-10-31'")[0][0]), (151528.66, 11))
_oc45 = ' '.join(flat(t) for t, in q("select text from pages where source_file='2020-10-06_minutes_Minutes_bdeaf2.pdf'")).lower()
check('the night the pool club study was ordered', (len(_oc45) > 100000, _oc45.count('survey'), len(re.findall(r'\bpool\b', _oc45))), (True, 0, 0))
packet('2022-08-03_planning_board', 4, 'suggested that if the property became available'); packet('2022-08-03_planning_board', 5, 'as not viable. Mayor Scarpelli agreed')
# NB1 tax plus water and sewer money, every town treated alike
_g45 = {x['town']: {k: float(v) for k, v in x.items() if k != 'town' and v} for x in _r44('neighbor_growth.csv')}
def _grow45(a, b, kept=0):   # growth in percent and Nutley's place: tax alone, tax plus utility, and with the 2021 aid put back, as in BP1
    T = [t for t, v in _g45.items() if all(f'{k}_{y}' in v for k in ('tax', 'utility') for y in (a, b))]; out = []
    for f in (lambda v, y, t: v[f'tax_{y}'], lambda v, y, t: v[f'tax_{y}'] + v[f'utility_{y}'], lambda v, y, t: v[f'tax_{y}'] + v[f'utility_{y}'] + (_KEPT * (y >= 2021) if t == 'Nutley' else 0)):
        g = {t: 100*(f(_g45[t], b, t)/f(_g45[t], a, t) - 1) for t in T}; out.append((round(g['Nutley'], 1), 1 + sum(x > g['Nutley'] for x in g.values())))
    return len(T), out
check('growth, 2018 to 2025', _grow45(2018, 2025), (18, [(11.4, 16), (26.1, 9), (29.8, 5)]))
check('places in other years', [(n, [p for _, p in o]) for n, o in (_grow45(2019, 2025), _grow45(2018, 2024))], [(17, [15, 8, 5]), (17, [15, 11, 8])])
_sh45 = lambda t, y: 100*_g45[t][f'utility_{y}']/(_g45[t][f'utility_{y}'] + _g45[t][f'tax_{y}'])
_sf45 = sorted(((round(_sh45(t, 2025) - _sh45(t, 2018), 1), t) for t, v in _g45.items() if 'utility_2018' in v and 'utility_2025' in v), reverse=True)
check('shift onto the water and sewer bill', (len(_sf45), _sf45[:2], round(_sh45('Nutley', 2018), 1), round(_sh45('Nutley', 2025), 1)), (18, [(10.6, 'Nutley'), (7.3, 'Livingston')], 9.2, 19.8))
check('water and sewer money, 2019 to 2025', [round(100*(_g45[t]['utility_2025']/_g45[t]['utility_2019'] - 1)) for t in ('Nutley', 'Belleville')], [157, 135])
for f, p, v in (('undated_financial_2024_Adopted_Municipal_Budget_c1bd9d.pdf', 85, '7,954,142'), ('undated_financial_2025_Adopted_Municipal_Budget_b4cf49.pdf', 77, '11,299,763')): quote(f, p, v)
# NB2 to NB5 health cover, minutes, votes and notices
_eh45 = _r44('elected_health_by_year.csv')[-1]; quote('undated_financial_2026_Adopted_User_Friendly_Budget_263841.pdf', 10, '135,733.94')
check('towns listing elected officials, 2026', tuple(_eh45[k] for k in ('budget_year', 'towns_with_staff_data', 'towns_listing_elected_officials_on_the_plan', 'essex_towns_with_data', 'essex_towns_listing_any', 'nutley_cost')), ('2026', '525', '66', '14', '1', '135733.94'))
_nm45 = {(x['town'], x['measure'], x['period'][:12]): (int(x['count']), int(x['out_of'])) for x in _r44('neighbor_meetings.csv')}
_mp26 = {x['year']: (int(x['meeting_nights_on_the_Township_list']), int(x['nights_with_minutes_posted'])) for x in _r44('minutes_posted_by_year.csv')}['2026']
check('2026 minutes, without the February 18 joint meeting', (_mp26[1] - 1, _mp26[0] - 1), _nm45[('Nutley', 'Board meetings with minutes online', '2026')]); packet('2026-02-18_minutes_PB', 1, 'Planning Board')
def _votes45(y):
    m = {}
    for d, i, v in q("select meeting_date,measure_id,vote from votes where meeting_date like ?", y + '%'): m.setdefault((d, i), set()).add(v)
    return len(m), len({d for d, _ in m}), sum('NAY' in v for v in m.values()), sum('ABSTAIN' in v for v in m.values())
check("Nutley's votes", [_votes45(y)[:3] for y in ('2024', '2025', '2026')] + [_votes45('2026')[3]], [(354, 22, 0), (501, 24, 0), (282, 20, 1), 4])
check('votes in the table', [_nm45[('Nutley', 'Votes with a "no"', k)] for k in ('2026, 20 meet', '2025, 24 meet', '2024, 22 meet') if ('Nutley', 'Votes with a "no"', k) in _nm45] or [v for (t, m, p), v in _nm45.items() if t == 'Nutley' and m == 'Votes with a "no"'], [(1, 282), (0, 501), (0, 354)])
_cs45 = [(x['night'][:4], x['names_what_it_was_about']) for x in _r44('closed_session_subjects.csv')]
check('closed-session notices that name a subject', (sum(n == 'yes' for _, n in _cs45), len(_cs45), sum(n == 'yes' for y, n in _cs45 if y >= '2023'), sum(y >= '2023' for y, _ in _cs45)), (10, 298, 0, 65))
# EF1 and EF2 when new rates start
for x in _r44('ordinance_start_dates.csv'):
    v, s = re.search(r'\d{4}-\d\d-\d\d$', x['final_vote']), re.fullmatch(r'\d{4}-\d\d-\d\d', x['printed_start'])
    if v and s: check(f"{x['ordinance']} start", (int(x['days_from_the_vote']), x['earliest_start_20_days_after_the_vote'], x['starts_sooner']), (_d45(v[0], s[0]), str(dt.date.fromisoformat(v[0]) + dt.timedelta(20)), 'yes' if _d45(v[0], s[0]) < 20 else 'no'))
_rv45 = _r44('rate_versions.csv'); _vc45 = ('now', 'march_2026_version', 'december_1_2026_version', 'december_31_2026_version_as_reported')
check('smallest bill under each version', [round(sum(float(x[k]) for x in _rv45[:4]), 2) for k in _vc45], [float(_rv45[4][k]) for k in _vc45])
check('rise over a year', [round(4*(float(_rv45[4][k]) - float(_rv45[4]['now'])), 2) for k in _vc45[1:]], [float(_rv45[5][k]) for k in _vc45[1:]])
check('first quarter at the reported rates, 8,448 connections', (round(85.75 - 69.23, 2), round(8448*16.52)), (16.52, 139561))
_OLDW = '2018-12-04_ordinance_Ord_3399_Adopt_73219d.pdf'
for p, w in ((3, 'CONTRACT IMPLIED'), (3, 'part of the contract for water supply made by the Water Department with consumers'), (21, 'to add to or modify its rules and regulations at any time')): quote(_OLDW, p, w)
# the figures each report gives
for f, ws in (('NUTLEY_BESIDE_ITS_NEIGHBORS.md', ('26.1%', '9th', '10.6 points', '66', '$135,733.94', '8 of 27', '22 of 24', '1 of 282', '1 of 296', '25 of 31', 'None of the 65')), ('THE_TOWNS_OWN_PLAN.md', ('58 of 88', '$151,528.66', '$8,032.50', '83 days')),
              ('WASHINGTON_AVENUE_WAREHOUSE.md', ('April 27', 'Dunbar')), ('NOTICES_RATES_AND_PRICES.md', ('$16.52', '$140,000', '8,448', 'February 8'))):
    for w in ws:
        if w not in open(os.path.join(HERE, f)).read(): bad.append(f'{f} no longer says {w}')

# ---------- twenty-sixth review: WEIGHTS_AND_DATA_FIXES.md ----------
# (_BL is worked out before the test table above is saved; see bill_list_totals)
# MMMMM two nights whose payees aren't posted
_j = '2023-01-17_minutes_BOC_Minutes_-_1-17-23'; _j = q('select distinct source_file from pages where source_file like ?', _j + '%')[0][0]
for w in ('6,114,572.73', '910,757.21'): quote(_j, 6, w)
_ap = q("select distinct source_file from pages where source_file like '2025-04-15_minutes_%'")[0][0]
for w in ('6,935,429.38', '1,021,784.22', '4,404,195.99', '623,135.00'): quote(_ap, 5, w)
check('two nights without payees', (round(6114572.73 - 910757.21, 2), round(6935429.38 - 1021784.22, 2)), (5203815.52, 5913645.16))
check('January 2023 list has payroll lines only', (q("select count(*) from payments where meeting_date='2023-01-17'")[0][0], q("select count(*) from main.payments where meeting_date='2023-01-17' and vendor not like 'Department of%' and vendor not like 'Water Op%' and vendor not like '%600 Series%' and vendor not like 'Police Out%' and vendor not like 'Due To%' and vendor not like 'HAZMAT%' and vendor not like 'C.E.H.A%' and vendor not like 'ACC-U%'")[0][0]), (0, 0))
# school payments follow a fixed schedule, so two missing ones can be filled in and tested against the audits
_FILL = {'2023': 2 * 2650986.0, '2025': 2825516.0}
_AID = {2016: 2652458.0, 2017: 1768798.0, 2018: 1982120.09, 2019: 1570850.0, 2020: 1592572.0, 2021: 79705.0}
_TAX = {2016: 52686922.0, 2017: 54640484.0, 2018: 55462637.91, 2019: 57710616.0, 2020: 58544545.0, 2021: 62079564.0, 2022: 63991153.0, 2023: 64219877.0, 2024: 66349584.0, 2025: 68754968.0}
_SCH = "(upper(vendor) like '%SCHOOL%' or upper(vendor) like 'TREASUR%') and upper(vendor) not like '%COUNTY%' and amount>1900000 and meeting_date like ?"
rows = []
for y in range(2016, 2026):
    in_audit(y, 'Local School District Taxes', _TAX[y])
    if y in _AID and y != 2018: in_audit(y, 'State Aid to School to Reduce Taxation', _AID[y])   # 2018 prints "1,982, 120.09" in its first column
    old = round(q('select coalesce(sum(amount),0) from main.payments where ' + _SCH, f'{y}%')[0][0], 2); got = paid(_SCH, f'{y}%'); fill = _FILL.get(str(y), 0)
    want = round(_TAX[y] + _AID.get(y, 0), 2); rows.append((y, f'{old:.2f}', f'{got:.2f}', f'{fill:.2f}', f'{_TAX[y]:.2f}', f'{_AID.get(y, 0):.2f}', f'{got + fill - want:.2f}'))
save('school_payments_vs_audits.csv', ['year', 'in_the_database', 'after_the_fixes', 'filled_in_from_the_schedule', 'audit_school_tax_paid', 'audit_State_aid_passed_on', 'difference'], rows)
check('school payments against ten audits', (max(abs(float(r[6])) for r in rows), round(sum(float(r[2]) + float(r[3]) for r in rows)), sum(float(r[6]) == 0 for r in rows)), (6.0, 614086854, 6))
# how listed resolutions turn out, and what is probably hidden in the years with missing votes
_lst = {(m, d) for m, d in q("select distinct measure_id,meeting_date from agenda_items where measure_id like 'RES %' and meeting_date>='2009'")}
_out = {}
for d, m, n, x in q("select meeting_date,measure_id,sum(vote='AYE'),sum(vote in ('NAY','ABSTAIN')) from votes group by 1,2"): _out[(m, d)] = (n, x)
_mn = {f[:10] for f, in q("select distinct source_file from pages where source_file like '%_minutes_%'") if f[10:19] == '_minutes_'}
_vo = sum(k in _out for k in _lst); _wm = sum(k not in _out and k[1] in _mn for k in _lst); _nm = {}
for k in _lst:
    if k not in _out and k[1] not in _mn: _nm[k[1][:4]] = _nm.get(k[1][:4], 0) + 1
check('listed resolutions', (len(_lst), _vo, _wm, sum(_nm.values())), (5630, 5181, 146, 303))
_split = [x > 0 for (m, d), (n, x) in _out.items() if m.startswith('RES') and '2019' <= d < '2027']; _sr = sum(_split) / len(_split)
_hid = _nm['2024'] + _nm['2025'] + _nm['2026']; _pass = _vo / (_vo + _wm)
check('hidden votes', (_hid, round(_pass, 3), round(100 * _sr, 1), round(_hid * _sr)), (289, .973, .9, 3))
_lt = {}
for d, a in q('select meeting_date,sum(amount) from payments group by source_file'): _lt.setdefault(d[:4], []).append(a)
_med = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else (sorted(v)[len(v) // 2 - 1] + sorted(v)[len(v) // 2]) / 2
_er = sorted(abs(_med(v[:i] + v[i + 1:]) - a) / a for v in _lt.values() for i, a in enumerate(v) if a > 1e5)
check('error of a typical-list estimate', (round(100 * _med(_er)), round(100 * _er[int(.9 * len(_er))])), (16, 56))
_fin = round(4404195.99 - 2825516, 2)
# the sewer commission is paid four times a year; one payment is missing in 2023 and one in 2025
in_audit(2025, 'Passaic Valley Sewer Commission', 4723463.54); in_audit(2023, 'Other Expenses', 3994882.02)
_PV = "upper(vendor) like 'PASSAIC VALLEY SEW%' and amount>50000 and meeting_date like ?"
_sew = {'2023': round(3994882.02 - paid(_PV, '2023%'), 2), '2025': round(4723463.54 - paid(_PV, '2025%'), 2)}
check('sewer payments', (_sew, [r[0] for r in q('select meeting_date from payments where ' + _PV + ' order by 1', '2025%')], q("select count(*) from payments where meeting_date like '2024%' and upper(vendor) like 'PASSAIC VALLEY SEW%' and amount=1049634.68")[0][0]), ({'2023': 998720.49, '2025': 1180865.89}, ['2025-01-21', '2025-07-15', '2025-10-21'], 4))
_room = round(4404195.99 + 623135.00 - 2825516 - _sew['2025'], 2)
_big = "not (" + " or ".join(("upper(vendor) like 'PASSAIC VALLEY SEW%'", "upper(vendor) like '%777%'", "upper(vendor) like 'TREASURER OF SCHOOL%'", "upper(vendor) like 'CEDE%'", "(upper(vendor) like '%COUNTY OF ESSEX%' and amount>4000000)", "upper(vendor) like '%RETIRE%'", "upper(vendor) like '%RET. SYS%'")) + ")"
_usual = sorted(round(x) for _, x in q(f"select meeting_date,sum(coalesce(revenue_finance,0)+coalesce(water_sewer_utility,0)) from payments where meeting_date like '2025%' and {_big} group by 1"))
print('room', _room, _room - 770000, 'usual', _usual)
rows = [('School payment, January 17, 2023', '2650986.00', 'The fixed schedule: two equal payments a month', 'Tested. The year then matches the audit to the dollar'),
        ('School payment, February 21, 2023', '2650986.00', 'The fixed schedule', 'Tested, same year'),
        ('School payment, April 15, 2025', '2825516.00', 'The fixed schedule', 'Tested. The year then matches the audit to the dollar'),
        ('Sewer commission payment, January 17, 2023', f"{_sew['2023']:.2f}", 'Paid four times a year; the audit total, less the three on file', 'High. The audit shows the full year paid'),
        ('Sewer commission payment, April 15, 2025', f"{_sew['2025']:.2f}", 'Paid four times a year; the audit total, less the three on file', 'High. It equals the other payments that year'),
        ('Everything else on the January 17, 2023 list', f"{5203815.52 - 2650986 - _sew['2023']:.2f}", 'Total read aloud, less payroll, school and sewer payments', 'The amount is firm. The payees are unknown'),
        ('Everything else on the April 15, 2025 list', f"{5913645.16 - 2825516 - _sew['2025']:.2f}", 'Total read aloud, less payroll, school and sewer payments', 'The amount is firm. The payees are unknown'),
        ('Revenue and Finance plus Water and Sewer on April 15, 2025, after both payments', f'{_room:.2f}', 'Department totals read aloud, less the school and sewer payments', f'More than on any 2025 list, unless a large item such as the $770,000 in finding YYY was there. The usual range is {_usual[0]} to {_usual[-1]}'),
        ('School payments, September 15 and December 15, 2026', '3159401.00 each', 'The schedule, counting double payments on September 1 and December 1', 'Expected. There is no 2026 audit yet to test it'),
        ('Totals of the February 21, 2023, September 15, 2026 and December 15, 2026 lists', ' / '.join(f'{_med(_lt[y]):.2f}' for y in ('2023', '2026')) + ' (2023 / 2026)', "The year's middle bill list", 'Weak. Tested on known lists, half were off by 16% or more and one in ten by 56% or more'),
        (f'{_hid} agenda resolutions from 2024 to 2026 with no vote or minutes on file', f'about {round(_hid * _pass)} passed', 'All 5,181 listed resolutions with a vote on file passed; about 3% were pulled, renumbered or missed', 'Good for the group. It says nothing about any one item'),
        ('Abstentions or "No" votes hidden among them', f'about {round(_hid * _sr)}', 'About 1 in 100 resolutions since 2019 had one', "Good for the group. I can't say which items or members")]
save('missing_records_estimated.csv', ['what_is_missing', 'estimate', 'how', 'how_far_to_trust_it'], rows)
# weights: measured where I could, judged where I couldn't
_ix = list(csv.DictReader(open(os.path.join(HERE, 'data', 'findings_index.csv'))))
_kinds = {'Printed': 'printed', 'Math': 'math', 'Not found': 'not found', 'Match': 'match', 'Outside': 'outside', 'Law reading': 'law reading', 'Recording': 'recording'}
_has = lambda r, k: k in r['rests_on'].lower()
_cnt = {k: sum(_has(r, k) for r in _ix) for k in _kinds.values()}
# every mistake in HOW_RELIABLE_IS_THIS.md, tagged by what went wrong, so these counts can't fall behind it (another agent's idea)
_TAG = list(csv.DictReader(open(os.path.join(HERE, 'data', 'mistake_evidence.csv'))))
_said = [l.split(' | ')[0][2:] for l in open(os.path.join(HERE, 'HOW_RELIABLE_IS_THIS.md')).read().split('## My mistakes')[1].split(chr(10) + '## ')[0].split(chr(10)) if l.startswith('| ') and not l.startswith('| What I first')]
check('the tagged mistakes match the list, in order', [r['what_I_first_said'] for r in _TAG], _said)
_WRONG = {k: sum(r['what_went_wrong'] == w for r in _TAG) for k, w in (('printed', 'misread'), ('math', 'math'), ('not found', 'not found'), ('match', 'match'))}
_w = lambda k, wrong: round(1 - (wrong + .5) / (_cnt[k] + 1), 2)
WT = {k: _w(k, n) for k, n in _WRONG.items()}; WT.update({'outside': .90, 'law reading': .70, 'recording': .95})
MAT = {'High': 1.0, 'Medium': .6, 'Low': .3}; ORD = {'Weak': .9, 'Possible': .6, 'Likely': .3}
_mm = list(csv.DictReader(open(os.path.join(HERE, 'data', 'vote_sheet_mismatches.csv')))); _cs = q("select count(*) from (select distinct meeting_date,measure_id from votes where vote_basis='certified_grid')")[0][0]
rows = [('Evidence', k, _cnt[v], _WRONG.get(v, ''), WT[v], 'measured' if v in _WRONG else 'judged', how) for k, v, how in (
          ('Printed', 'printed', 'Findings that use it, and how many mistakes I made by misreading what the words meant'), ('Math', 'math', 'Findings that use it, and every mistake of this kind I have logged, caught in time or not'), ('Match', 'match', 'Same as math'),
          ('Not found', 'not found', 'Same as math. It is then multiplied by the share of records on file for those years'), ('Outside', 'outside', "I know of no error, but my script can't recheck these sites"),
          ('Law reading', 'law reading', 'No lawyer or State office has confirmed any of them'), ('Recording', 'recording', 'Township audio, transcribed by my computer. Key quotes were checked with a second, stronger pass'))]
rows += [('Single source', 'A signed vote sheet', _cs, len(_mm), round(1 - len(_mm) / _cs, 3), 'measured', 'Sheets that disagree with what was said aloud'),
         ('Single source', 'A payment line, as printed', _n, _n - _a, round(_a / _n, 3), 'measured', 'Its amount is on the page the table cites'),
         ('Single source', 'A donor who shares only a surname with a paid firm', 45, 19, .58, 'measured', 'Donors who told the State where they work: 26 of 45 worked for that firm'),
         ('Single source', 'An official\'s public statement', '', '', '', 'not scored', 'I chose statements that looked doubtful, so counting them would be unfair')]
rows += [('Records on file', f'{y} votes', a, a - b, round(b / a, 2), 'measured', 'Agenda resolutions with a vote on file') for y, a, b in (('2023', 316, 308), ('2024', 352, 261), ('2025', 363, 319), ('2026', 396, 202))]
_MY = [(r['year'], int(r['meeting_nights_on_the_Township_list']), int(r['nights_with_minutes_posted'])) for r in csv.DictReader(open(os.path.join(HERE, 'data', 'minutes_posted_by_year.csv')))]
check('minutes on file since 2023', [x for x in _MY if x[0] >= '2023'], [('2023', 24, 23), ('2024', 25, 8), ('2025', 26, 21), ('2026', 28, 9)])
rows += [('Records on file', f'{y} minutes', a, a - b, round(b / a, 2), 'measured', 'Nights the Board met, and those with minutes posted') for y, a, b in _MY if y >= '2023']
rows += [('How much it matters', k, '', '', v, 'judged', 'If there is no good explanation') for k, v in MAT.items()]
rows += [('Ordinary explanation', k, '', '', v, 'judged', 'The chance a real question is left after the ordinary explanation') for k, v in ORD.items()]
save('evidence_weights.csv', ['group', 'item', 'tested', 'wrong_or_missing', 'weight', 'basis', 'note'], rows)
CAP = {'High': 1.0, 'Medium': .79, 'Low': .54}   # a doubt I noted by hand can only lower the score
_pre = [(r['label'], [k for k in _kinds.values() if _has(r, k)], float(r['records_posted'] or 1), r['matters'], r['ordinary_explanation'], CAP[r['my_first_grade']]) for r in _ix]   # my own grade before scoring, kept in its own column so a rerun gives the same answer
def _facts(ks, cov, cap, wt):
    x = cov
    for k in ks: x *= wt[k]
    return min(x, cap)
def _rank(wt, mat, ordi):
    top = max(ordi.values()); sc = {l: 100 * _facts(ks, cov, cap, wt) * mat[m] * ordi[o] / top for l, ks, cov, m, o, cap in _pre}
    return sc, sorted(sc, key=lambda k: (-sc[k], k))
_sc, _rk = _rank(WT, MAT, ORD); _rng = random.Random(26); _top = {k: 0 for k in _sc}; _N = 2000
for _ in range(_N):   # vary every weight at random and see who stays in the top 30
    u = _rng.uniform
    wt = {'printed': u(.94, 1), 'math': u(.6, .85), 'not found': u(.75, .94), 'match': u(.5, .8), 'outside': u(.8, .98), 'law reading': u(.5, .9), 'recording': u(.85, .99)}
    lo = u(.15, .45); mi = u(max(lo + .05, .4), .8); l2 = u(.15, .45); m2 = u(max(l2 + .05, .4), .8)
    for k in _rank(wt, {'High': 1.0, 'Medium': mi, 'Low': lo}, {'Weak': u(.82, .98), 'Possible': m2, 'Likely': l2})[1][:30]: _top[k] += 1
_pos = {k: i + 1 for i, k in enumerate(_rk)}; _band = lambda p: 'High' if p >= .8 else 'Medium' if p >= .55 else 'Low'
_moved = []
for r, (l, ks, cov, m, o, cap) in zip(_ix, _pre):
    p = _facts(ks, cov, cap, WT)
    if _band(p) != r['my_first_grade']: _moved.append((l, r['my_first_grade'], _band(p)))
    r['facts_sure'] = _band(p); r['chance_it_holds'] = f'{100 * p:.0f}%'; r['priority'] = f'{_sc[l]:.0f}'; r['rank'] = str(_pos[l]); r['how_steady'] = f'{100 * _top[l] / _N:.0f}%'
save('findings_index.csv', list(_ix[0]), [list(r.values()) for r in _ix])
# backtest: would the weights have flagged the claims I got wrong? Each mistake is left out of its own weight
_k43 = {'misread': 'printed', 'math': 'math', 'not found': 'not found', 'match': 'match'}
_loo = [round(_w(_k43[r['what_went_wrong']], _WRONG[_k43[r['what_went_wrong']]] - 1) * (WT['law reading'] if r['what_I_first_said'].startswith('200 Metro Boulevard paid') else 1), 2) for r in _TAG if r['what_went_wrong'] in _k43]   # that one is TT, which also leaned on my reading of a law
_all = [_facts(ks, cov, cap, WT) for l, ks, cov, m, o, cap in _pre]
_weak = sum(any(k in ks for k in ('math', 'not found', 'match')) for l, ks, *_ in _pre)
print('weights', WT, '| kinds', _cnt, '| middle chance', round(_med(_all), 2), '| mistakes scored below it', sum(x < _med(_all) for x in _loo), 'of', len(_loo), '| findings resting on math, a match or a missing record', _weak)
print('grades lowered', _moved); print('top', [(k, round(_sc[k]), f'{100 * _top[k] / _N:.0f}%') for k in _rk[:36]])
import collections as _c; print(_c.Counter((r['facts_sure'], r['matters']) for r in _ix), [r['label'] for r in _ix if r['facts_sure'] == r['matters'] == 'High'])

# the index must cover every labelled finding, and the guide every table
_F = open(os.path.join(HERE, 'FINDINGS.md')).read()
_lab = {}
for l in _F.split('\n'):
    m = re.match(r'\| ?\**([A-Z]{2}\d+[a-z]?|[A-Z]{1,9}|\d+)\**(?:, ?[A-Z]{1,9})* ?\|', l)
    if m: c = [re.sub(r'\[([^]]*)\]\([^)]*\)', r'\1', x.strip()) for x in l.strip().strip('|').split('|')]; _lab[m[1]] = (c[1], c[2])
_I = list(csv.DictReader(open(os.path.join(HERE, 'data', 'findings_index.csv'))))
# findings B to J carry their letters only in FINDINGS.md
check('findings in the index', {r['label']: (r['finding'], r['amount']) for r in _I}, _lab)
for r in _I:
    if r['ordinary_explanation'] not in ORD or (('not found' in r['rests_on'].lower()) != bool(r['records_posted'])): bad.append(f"index row {r['label']} lacks a weight")
    if not (r['facts_sure'] in ('High', 'Medium', 'Low') and r['matters'] in ('High', 'Medium', 'Low') and r['might_be_fine_because'] and r['what_would_settle_it']): bad.append(f"index row {r['label']} is incomplete")
    if r['label'] not in set('BCDEFGHIJ') and not re.search(rf"\b{r['label']}\b", open(os.path.join(HERE, r['report'])).read()): bad.append(f"{r['label']} isn't in {r['report']}")
_D = {f for f in os.listdir(os.path.join(HERE, 'data')) if f.endswith('.csv')}
_U = {r['file']: r for r in csv.DictReader(open(os.path.join(HERE, 'data', 'table_guide.csv')))}
check('tables in the guide', set(_U), _D)
for f in _D & set(_U):
    n = sum(1 for _ in csv.reader(open(os.path.join(HERE, 'data', f)))) - 1
    if n != int(_U[f]['rows']): bad.append(f"{f} has {n} rows, the guide says {_U[f]['rows']}")

# the counts quoted in the pages must match the ones worked out above
_md = lambda f: open(os.path.join(HERE, f)).read()
def _nw(n):   # 0 to 99 in words
    a = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); t = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()
    return a[n] if n < 20 else t[n // 10 - 2] + ('-' + a[n % 10] if n % 10 else '')
_hh = _nw(sum(r['facts_sure'] == r['matters'] == 'High' for r in _ix)).capitalize(); _floor = min(round(100 * _top[k] / _N) for k in _rk[:20])
_mis = [l for l in _md('HOW_RELIABLE_IS_THIS.md').split('## My mistakes')[1].split('\n## ')[0].split('\n') if l.startswith('| ') and not l.startswith('| What I first')]
_pub = [l for l in _mis if 'caught before publishing' not in l]; _low = _nw(sum(x < _med(_all) for x in _loo))
_guides = {'README.md', 'START_HERE.md', 'HOW_RELIABLE_IS_THIS.md', 'LOOK_UP.md', 'QUESTIONS_TO_ASK.md'}   # these point to the reports, so they aren't counted as reports
_reports = sum(f.endswith('.md') and f not in _guides for f in os.listdir(HERE))
# the pages for newcomers: every finding is in the lookup, and every letter has what the request form asks for
_lk = _md('LOOK_UP.md').split('## Every finding, by topic')[1]
check('findings in the lookup, once each', sorted(re.findall(r'\(([A-Z]{2}\d+[a-z]?|[A-Z]{1,9}|\d+), rank \d+', _lk)), sorted(r['label'] for r in _ix))
check('ranks in the lookup', {(a, b) for a, b in re.findall(r'\(([A-Z]{2}\d+[a-z]?|[A-Z]{1,9}|\d+), rank (\d+)', _lk)}, {(r['label'], str(r['rank'])) for r in _ix})
_let = sorted(f for f in os.listdir(os.path.join(HERE, 'letters')) if f[:2].isdigit()); check('letters 1 to 35, one file each', [int(f[:2]) for f in _let], list(range(1, 36)))
for f in _let:
    _lt = _md(os.path.join('letters', f))
    if not f.startswith('06'): check(f + ' has what the form asks for', [w for w in ('To: ', 'Re: Request under the Open Public Records Act', '[HAVE / HAVE NOT] been convicted of any indictable offense', '[WILL / WILL NOT] use the requested records for a commercial purpose', '[AM / AM NOT] seeking these records', '[Signature]', '[First and last name]', '[Mailing address]', '[E-mail address]', '[Telephone]', '[Date]') if w not in _lt], [])
    if f not in _md('ACTION_PLAN.md') or f not in _md(os.path.join('letters', 'README.md')): bad.append(f + ' is missing from a letter list')
check('twenty questions, each with its letter', len(re.findall(r'(?m)^\| \d+ \| ".*\| \[\d+\]\(letters/', _md('QUESTIONS_TO_ASK.md'))), 20)
for f, said_there in [
        ('START_HERE.md', f'{_reports} reports, {len(_I)} labelled findings and {len(_D)} tables'), ('START_HERE.md', f'each of the {len(_D)} tables'), ('START_HERE.md', f'rank 1 of {len(_I)}'), ('START_HERE.md', f'{_hh} of the {len(_I)} findings'),
        ('HOW_RELIABLE_IS_THIS.md', f'at least {_nw(len(_mis))} mistakes in my own work, {_nw(len(_pub))} of them already published')] + [('WEIGHTS_AND_DATA_FIXES.md', w) for w in (
        f'There are now {len(_I)}.', f'{_hh} of {len(_I)} score "High"', f"my sums now stand at {WT['math']:.2f}", *(f'{WT[k]:.2f} | Measured: {_WRONG[k]} of {_cnt[k]}' for k in ('printed', 'match', 'math')),
        f'{WT["not found"]:.2f}, then cut again for missing records | Measured: {_WRONG["not found"]} of {_cnt["not found"]}', f'flagged only {_low} of the {len(_loo)} past mistakes', f'Only {_low} of the {len(_loo)} fell below', f'All {len(_loo)} came from', f'{_weak} of the {len(_I)} findings rest on', f'at least {_floor}% of the time')]:
    if said_there not in _md(f): bad.append(f'{f} should now say: {said_there}')
# ranks quoted in two pages: the plan's later rows, the starting page's top ten, and how steady the top 14 are
_place = {r['label']: int(r['rank']) for r in _ix}
_nth = lambda n: f'{n}' + ('th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))
_late = [_nth(_place[re.search(r'\[([A-Z]{2}\d+[a-z]?|[A-Z]{1,9}|\d+)\]\(', l).group(1)]) for l in _md('ACTION_PLAN.md').split('\n') if re.match(r'\| (?:1[89]|2\d|3\d) \| ', l) and '](letters/' not in l]
for f, said_there in [('ACTION_PLAN.md', f'Rows 18 to {17 + len(_late)} are at the end only because they were added later. By score they rank {", ".join(_late[:-1])} and {_late[-1]}.'),
                      ('WEIGHTS_AND_DATA_FIXES.md', f'The top 14 stayed in the top 30 at least {min(round(100 * _top[k] / _N) for k in _rk[:14])}% of the time')]:
    if said_there not in _md(f): bad.append(f'{f} should now say: {said_there}')
_ten = [m.group(2) for m in re.finditer(r'(?m)^\| (\d+) \| ([A-Z]{2}\d+[a-z]?|[A-Z]{1,9}|\d+) \| ', _md('START_HERE.md'))]
check("START_HERE.md's top ten are ranks 1 to 10, in order", _ten, _rk[:10])

# ---------- votes and other totals ----------
v = dict(q("select vote,count(*) from votes where meeting_date>='2019-02-20' group by 1"))
check('votes since 2019-02-20', v, {'ABSENT': 1447, 'ABSTAIN': 49, 'AYE': 16468, 'NAY': 1})
check('Koch', paid("po_number in ('23-04105','23-04107','23-04108','23-04109')"), 156579.0)
check('Iacullo and Martino gifts', q("select count(*),sum(amount) from campaign_contributions where member_key='TUCCI' and contribution_date='2024-06-05' and (upper(contributor) like '%IACULLO%' or upper(contributor) like '%MARTINO%')")[0], (2, 2000.0))
check('Iacullo firm paid', paid("upper(vendor) like '%IACULLO%'"), 54152.53)
check('Iacullo firm gift to Petracco', q("select sum(amount) from campaign_contributions where member_key='PETRACCO' and contribution_date='2024-04-04' and upper(contributor) like 'IACULLO%'")[0][0], 200.0)
check('PO 25-00278', paid("po_number='25-00278'"), 182792.04)
check('Gaccione on it', paid("po_number='25-00278' and upper(vendor) like '%GACCIONE%'"), 7396.0)
print('orders from $30,000 to the State maximum, vendor not named', UNDER)
print('large orders', BIG, '| December 2024 safety orders', DEC, '| staff gifts', STAFF, by)
print('Inglesino paid', paid("vendor_key like '%NGLESINO%'"), '2025:', paid("vendor_key like '%NGLESINO%' and meeting_date like '2025%'"))
if bad:
    print('\nFAILED\n' + '\n'.join(bad)); sys.exit(1)
print('all checks passed' + (f', but {SKIPPED[0]} audit figures were NOT rechecked because the audit PDFs are not beside this database' if SKIPPED[0] else ', audit figures included'))
