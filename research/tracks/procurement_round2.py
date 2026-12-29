#!/usr/bin/env python3
"""Procurement track, round 2: ELEC pay-to-play statement check.

Usage: python3 research/tracks/procurement_round2.py [elec_dir] [path/to/boc.sqlite3]
elec_dir holds ELEC's yearly pay-to-play downloads P2P_<year>_{BusinessEntities,Contracts,Contributions}.csv
(2019-2025, downloaded December 29, 2026 from elec.nj.gov). Writes
  research/data/elec_statements_check.csv  (did each firm file, which form, what it reported for Nutley)
  research/data/elec_vs_bill_lists.csv     (ELEC-reported Nutley amounts against bill-list totals)
Bill-list totals come from research/data/vendor_spend_by_year.csv (corrected payments, by payment year).
"""
import csv, re, os, sys
REPO=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
ELEC=sys.argv[1] if len(sys.argv)>1 else '/workspace/elec-p2p'
YEARS=range(2019,2026)
def rd(kind,y): return list(csv.DictReader(open(f'{ELEC}/P2P_{y}_{kind}.csv',encoding='latin-1')))
SPEND={r['vendor']:r for r in csv.DictReader(open(f'{REPO}/research/data/vendor_spend_by_year.csv'))}
FIRMS=[('Turnout Uniforms, Inc.',r'TURN.?OUT UNIFORM'),('Turn-Out Fire & Safety',r'TURN.?OUT FIRE'),
       ('Pennoni Associates, Inc.',r'PENNONI'),('Nisivoccia LLP',r'NISIVOCCIA'),
       ('Inglesino firm (Inglesino, Webster, Wyciskala & Taylor; now Inglesino Taylor, LLC)',r'INGLESINO'),
       ('F. Basso Jr. Rubbish Removal, Inc.',r'BASSO'),('Fire & Safety Services, Ltd.',r'FIRE & SAFETY SERV'),
       ('Philip M. Casciano (PMC Associates)',r'CASCIANO')]
rows=[]; cmp=[]
for y in YEARS:
    be=rd('BusinessEntities',y); ct=rd('Contracts',y); cb=rd('Contributions',y)
    for vendor,p in FIRMS:
        f=[r for r in be if re.search(p,r['Business_Name'],re.I)]
        ids={r['Vendor_ID'] for r in f}
        c=[r for r in ct if r['Vendor_ID'] in ids]
        cn=[r for r in c if re.search('NUTLEY',r['Contracting_Entity'],re.I)]
        twp=[r for r in cn if re.match(r'\s*TOWNSHIP OF NUTLEY',r['Contracting_Entity'],re.I) and not re.search('SMJIF|SEJIF',r['Contract_Description'],re.I)]
        gifts=[r for r in cb if r['Vendor_ID'] in ids and re.search(r'SCARPELLI|PETRACCO|TUCCI|NUTLEY|KELLY III|JOHN V\.? KELLY|THOMAS (J\.? )?EVANS',r['Recipient_Name'],re.I)]
        paid=float(SPEND[vendor][str(y)] or 0)
        form='none found' if not f else ('full statement listing contracts' if c else 'short form: no contracts listed (used when no reportable contributions were made)')
        rows.append(dict(vendor=vendor,year=y,paid_on_nutley_bill_lists=f'{paid:.2f}',elec_statement=' ; '.join(f"{r['Business_Name']} filed {r['Date_Filed']}" for r in f) or 'none',
            form=form,nutley_lines_reported=len(cn),township_amount_reported=f"{sum(float(r['Contract_Amount']) for r in twp):.2f}" if twp else '',
            gifts_to_nutley_members_reported=' ; '.join(f"{r['Contribution_Date']} {float(r['Contribution_Amount']):.2f} to {r['Recipient_Name']}" for r in gifts)))
        if vendor.startswith(('Pennoni','Inglesino')) and twp:
            rep=sum(float(r['Contract_Amount']) for r in twp)
            cmp.append(dict(vendor=vendor.split(' (')[0],year=y,elec_reported_township=f'{rep:.2f}',elec_lines=' ; '.join(f"{r['Contracting_Entity'].strip()} {r['Contract_Date']} {float(r['Contract_Amount']):.2f}" for r in twp),
                 bill_lists=f'{paid:.2f}',difference=f'{rep-paid:.2f}'))
def write(name,data):
    with open(f'{REPO}/research/data/{name}','w',newline='') as fh:
        w=csv.DictWriter(fh,fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
write('elec_statements_check.csv',rows); write('elec_vs_bill_lists.csv',cmp)
for r in cmp: print(r['vendor'],r['year'],r['elec_reported_township'],r['bill_lists'],r['difference'])
for r in rows:
    if r['form']=='none found' and float(r['paid_on_nutley_bill_lists'])>=50000: print('NO STATEMENT',r['vendor'],r['year'],r['paid_on_nutley_bill_lists'])
    if r['gifts_to_nutley_members_reported']: print('GIFT',r['vendor'],r['year'],r['gifts_to_nutley_members_reported'])
