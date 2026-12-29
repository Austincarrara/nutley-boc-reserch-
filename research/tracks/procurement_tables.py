#!/usr/bin/env python3
"""Procurement track tables: research/data/vendor_spend_by_year.csv and research/data/professional_orders_vs_awards.csv.

Usage: python3 research/tracks/procurement_tables.py [path/to/boc.sqlite3]
Reads the same database as build_research.py and applies data/payment_fixes.csv the same way.
Award methods are read from the agenda lines that name each firm (agenda_items); they are a guide, not a ruling.
"""
import sqlite3, csv, re, os, sys, json, collections
REPO=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
DB=sys.argv[1] if len(sys.argv)>1 else f'{REPO}/data/boc.sqlite3'
con=sqlite3.connect(f'file:{os.path.abspath(DB)}?mode=ro', uri=True)
q=lambda s,*a: con.execute(s,a).fetchall()
# --- corrected payments, as research/build_research.py does ---
DEPTS=['public_affairs','revenue_finance','public_safety','public_works','parks_property','water_sewer_utility']
con.execute('create temp table payments as select * from main.payments')
for x in csv.DictReader(open(f'{REPO}/research/data/payment_fixes.csv')):
    key=(x['source_file'],int(x['page']),int(x['line_no']))
    split=[float(x[d]) if x[d] else None for d in DEPTS]
    if x['action']=='add':
        vk=re.sub(r'[^A-Z0-9]','',x['payee'].upper()) if x['payee'][:1]!='(' else 'PERSON'+x['order']
        con.execute('insert into temp.payments values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(*key,x['meeting_date'],x['order'] or None,x['payee'],vk,float(x['new_amount']),*split,'added from the page',''))
        continue
    w=' where source_file=? and page_number=? and line_no=?'
    if x['action']=='remove': con.execute('delete from temp.payments'+w,key)
    elif x['action']=='change': con.execute('update temp.payments set amount=?'+w,(float(x['new_amount']),*key))
YEARS=[str(y) for y in range(2016,2027)]
def pats(keys): return [k.replace('*','%') for k in keys.split(';') if k]
def where(keys, setaside=''):
    w='('+' or '.join('vendor_key like ?' for _ in pats(keys))+')'
    a=pats(keys)
    sa=[s for s in setaside.split(';') if s.strip()]
    if sa: w+=' and coalesce(po_number,\'\') not in ('+','.join('?'*len(sa))+')'; a+= [s.strip() for s in sa]
    return w,a
V=q("select vendor,kind,sells,vendor_keys,set_aside,measure_id from vendor_totals")
extra=[('Suburban Essex / Suburban Metro Joint Insurance Fund','seller','Property, liability and workers compensation coverage through a joint insurance fund','SUBESSEX*;SUBURBANESSEX*;SUBURBANMETRO*;SUBESSEXJ*','','')]
NAMES=[r['vendor'] if isinstance(r,dict) else r[0] for r in V]
METH=[('non-fair and open',r'NON[- ]?FAIR|NOT FAIR|NON-FAIR|FAIR AND NON[- ]OPEN|NON FAIR'),('fair and open',r'(?<!NON-)(?<!NON )FAIR (AND|&) OPEN'),
      ('State contract',r'STATE CONTRACT|NJ ?START|T-?\d{4}|M-?\d{4}|A\d{5}'),('cooperative',r'CO-?OP|COOPERATIVE|SOURCEWELL|ESCNJ|EDUCATIONAL SERVICES COMMISSION|HCESC|OMNIA|NATIONAL PURCHASING|COUNTY CONTRACT|ESSEX COUNTY CO'),
      ('emergency',r'EMERGENC'),('bid',r'\bBID|LOWEST RESPONSIBLE|LOWEST RESPONSIVE|PUBLIC BID'),('change order or extension',r'CHANGE ORDER|EXTEN|AMEND'),('professional (process not named)',r'PROFESSIONAL')]
AG=q("select meeting_date,measure_id,description from agenda_items where item_type='resolution'")
AGN=[(d,m,ds,re.sub(r'[^A-Z0-9]','',ds.upper())) for d,m,ds in AG]
rows=[]
for vendor,kind,sells,keys,sa,mid in list(V)+extra:
    if kind!='seller': continue
    w,a=where(keys,sa)
    by=dict(q(f"select substr(meeting_date,1,4),sum(amount) from temp.payments where {w} group by 1",*a))
    tot=sum(by.values())
    tok=[k.replace('*','') for k in keys.split(';') if k.replace('*','')]
    tok=[t for t in tok if len(t)>=5]
    hits=[(d,m,ds) for d,m,ds,n in AGN if any(t in n for t in tok)]
    meth=collections.Counter()
    for d,m,ds in hits:
        u=ds.upper(); got=[nm for nm,p in METH if re.search(p,u)]
        if 'non-fair and open' in got and 'fair and open' in got: got.remove('fair and open')
        for g in got[:1] or ['not stated in the agenda line']: meth[g]+=1
    if 'State contract' in sells or 'State contract' in (sells or ''): meth['State contract (per vendor table)']+=0
    yrs_over=[y for y in YEARS if by.get(y,0)>=17500]
    rows.append(dict(vendor=vendor,what=sells,**{y:round(by.get(y,0),2) for y in YEARS},total=round(tot,2),
        years_paid=sum(1 for y in YEARS if by.get(y,0)>0),years_over_17500=len(yrs_over),
        resolutions_naming_firm=len(hits),award_method_in_agenda_lines='; '.join(f'{k} {v}' for k,v in meth.most_common()) or 'no agenda line names the firm',
        first_resolution=(min(hits)[1]+' ('+min(hits)[0]+')') if hits else '', last_resolution=(max(hits)[1]+' ('+max(hits)[0]+')') if hits else '', vendor_keys=keys))
rows.sort(key=lambda r:-r['total'])
with open(f'{REPO}/research/data/vendor_spend_by_year.csv','w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
print(len(rows),'sellers; total',round(sum(r['total'] for r in rows)))

# ---------- the engineer and the auditor: orders by order year against every award found ----------
# Awards are read by hand from the resolutions and their funds certificates (file and page given).
AW={'Pennoni Associates (Township engineer)':('PENNONI%',[
 ('2016',165000,'RES 35-16','2016-01-19_resolution_Resolutions_0f7d87.pdf',36),
 ('2017',18982,'RES 358-16 (tax map survey, awarded 2016-12-29)','agenda 2016-12-29',None),
 ('2017',165000,'RES 43-17','2017-02-07_resolution_Resolutions_4b6abc.pdf',12),
 ('2018',165000,'RES 29-18','2018-02-06_resolution_Resolutions_58c59d.pdf',5),
 ('2019',165000,'RES 321-18','2018-12-18_resolution_Resolutions_8cf2b0.pdf',22),
 ('2019',24500,'RES 159-19 (traffic study; escrow and current fund)','2019-06-18_resolution_Resolutions_40da95.pdf',8),
 ('2019',92500,'RES 273-19 (water system model; water capital fund)','2019-11-07_resolution_Resolutions_535108.pdf',24),
 ('2020',165000,'RES 311-19','2019-12-03_resolution_Resolutions_ebfb39.pdf',11),
 ('2021',165000,'RES 283-20','2020-12-01_resolution_Resolutions_7bc362.pdf',3),
 ('2021',25000,'condemnation engineering (resolution of 2021-11-04)','2021-11-04_resolution_BOC_Resolutions_-_11-4-21_2c2d16.pdf',41),
 ('2022',165000,'RES 350-21','2021-12-07_resolution_BOC_Resolutions_-_12-7-21_a75a52.pdf',17),
 ('2022',85000,'RES 28-22 (hydraulic and hydrologic study)','agenda 2022-01-18',None),
 ('2023',165000,'RES 341-22','agenda 2022-12-06',None),
 ('2024',165000,'RES 330-23','2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf',19),
 ('2025',165000,'RES 358-24','2024-12-03_resolution_BOC_Resolutions_-_12-3-24_190284.pdf',13),
 ('2026',165000,'RES 374-25 and RES 95-26','2025-12-16_resolution_BOC_Resolutions_-_12-16-25_81f7ef.pdf',44)]),
 'Nisivoccia (Township auditor)':('NISIVOCCIA%',[
 ('2016',152215,'RES 1-16','agenda 2016-01-05',None),
 ('2018',153805,'RES 283-17','agenda 2017-12-19',None),
 ('2019',156881.95,'RES 291-18','2018-12-04_resolution_Resolutions_9a7611.pdf',28),
 ('2020',160019.59,'RES 290-19','2019-11-18_resolution_Resolutions_3558c7.pdf',18),
 ('2021',163219.89,'RES 272-20 (RES 301-20 repeats it)','agenda 2020-11-17',None),
 ('2022',163219.89,'RES 359-21','2021-12-07_resolution_BOC_Resolutions_-_12-7-21_a75a52.pdf',31),
 ('2023',154852,'RES 299-22','2022-11-01_resolution_BOC_Resolutions_-_11-1-22_f3bb15.pdf',26),
 ('2023',12000,'RES 67-23 (water rate study)','2023-03-07_resolution_BOC_Resolutions_-_3-7-23_e97022.pdf',2),
 ('2024',154852,'2024 audit contract (resolution of 2023-10-17)','2023-10-17_resolution_BOC_Resolutions_-_10-17-23_59ad4e.pdf',13),
 ('2024',None,'RES 156-24 (health-withholding fix, hourly, no cap)','2024-06-06_resolution_06.06.24_RESOLUTIONS_cae380.pdf',15),
 ('2025',175000,'RES 289-24','agenda 2024-10-15',None),
 ('2026',178500,'RES 277-25','2025-10-21_resolution_BOC_Resolutions_-_10-21-25_8669e7.pdf',5)])}
money=lambda v: '$'+format(v,',.2f')
out=[]
for firm,(kp,awards) in AW.items():
    for y in [str(x) for x in range(2016,2027)]:
        yy=y[2:]
        po=q("select po_number,round(sum(amount),2) from temp.payments where vendor_key like ? and po_number like ? group by 1 order by 2 desc",kp,yy+'-%')
        tot=round(sum(a for _,a in po),2)
        aw=[a for a in awards if a[0]==y]
        cap=sum(a[1] for a in aw if a[1]); open_=any(a[1] is None for a in aw)
        out.append(dict(firm=firm,order_year=y,orders=len(po),ordered_and_paid=tot,awards_found=round(cap,2) if aw else '',
            over_awards=round(tot-cap,2) if aw and tot>cap else 0,award_has_no_cap='yes' if open_ else '',
            awards='; '.join(a[2]+(' '+money(a[1]) if a[1] else '')+' ('+a[3]+(' p.'+str(a[4]) if a[4] else '')+')' for a in aw) or 'none found',
            largest_orders='; '.join(p+' '+money(a) for p,a in po[:4])))
with open(REPO+'/research/data/professional_orders_vs_awards.csv','w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=list(out[0])); wr.writeheader(); wr.writerows(out)
for r in out: print(r['firm'][:8],r['order_year'],r['ordered_and_paid'],r['awards_found'],r['over_awards'],r['award_has_no_cap'])
