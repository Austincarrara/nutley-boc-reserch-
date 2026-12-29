import sqlite3,re,sys,os
c=sqlite3.connect(os.path.join(os.path.dirname(__file__),'..','..','data','boc.sqlite3'))
k=sys.argv[1]; files=sys.argv[2].split('|') if len(sys.argv)>2 and sys.argv[2] else None; w=int(sys.argv[3]) if len(sys.argv)>3 else 300
for f,p,t in c.execute("select source_file,page_number,text from pages where text like ? order by source_file",(f'%{k}%',)):
  if files and not any(x in f for x in files): continue
  for m in list(re.finditer(re.escape(k), t, re.I))[:2]:
    s=re.sub(r'\s+',' ',t[max(0,m.start()-w):m.end()+w]); print(f'[{f} p{p}] ...{s}...\n')
