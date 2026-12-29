import csv,io,os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p='data/table_guide.csv'; L=open(p).read().split('\n')
if not any(l.startswith('ownership_links.csv,') for l in L):
    n=sum(1 for _ in csv.reader(open('data/ownership_links.csv')))-1
    s=io.StringIO(); csv.writer(s,lineterminator='').writerow(['ownership_links.csv',n,'Owners, managers, lenders, sellers and shared mailing addresses behind the companies in Township deals, each with its public source','tracks/ownership.md','by hand, from Township records, the State parcel layer (MOD-IV) and SEC filings'])
    i=next(k for k,l in enumerate(L) if k>0 and l and l.split(',')[0]>'ownership_links.csv')
    L.insert(i,s.getvalue())
L=[('findings_index.csv,287,'+l.split(',',2)[2]) if l.startswith('findings_index.csv,') else l for l in L]
L=[('table_guide.csv,242,'+l.split(',',2)[2]) if l.startswith('table_guide.csv,') else l for l in L]
open(p,'w').write('\n'.join(L))
