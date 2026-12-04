# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import json, re, urllib.request, gzip, itertools, concurrent.futures as cf
UA={"User-Agent":"Mozilla/5.0 (compatible; Googlebot/2.1)","Accept-Encoding":"gzip"}
def tekst(u):
    r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=45); b=r.read()
    if r.headers.get("Content-Encoding")=="gzip": b=gzip.decompress(b)
    h=b.decode("utf-8","replace")
    h=re.sub(r"<script.*?</script>|<style.*?</style>","",h,flags=re.I|re.S)
    t=re.sub(r"<[^>]+>"," ",h); t=re.sub(r"\s+"," ",t).strip().lower()
    return u,t
urls=[l.strip() for l in open("urls.txt")]
kat=[u for u in urls if re.search(r"/(rozwod|alimenty|windykacja|spadki|prawo-pracy|nakaz-zaplaty|pisma-procesowe)/",u)]
miasta=[u for u in urls if "/miasta/" in u]
por=[u for u in urls if "/porady/" in u and u.count("/")>4]
grupy={"miasto x kategoria":kat,"miasta":miasta,"porady":por}
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    dane=dict(ex.map(tekst, kat+miasta+por))
def sh(t,n=8):
    w=t.split(); return set(" ".join(w[i:i+n]) for i in range(max(0,len(w)-n)))
S={u:sh(t) for u,t in dane.items()}
for nazwa,lst in grupy.items():
    print(f"\n== {nazwa}: {len(lst)} stron ==")
    pary=[]
    for a,b in itertools.combinations(lst,2):
        A,B=S[a],S[b]
        if not A or not B: continue
        j=len(A&B)/len(A|B)
        pary.append((j,a,b))
    if not pary: continue
    pary.sort(reverse=True)
    sr=sum(p[0] for p in pary)/len(pary)
    print(f"  srednie podobienstwo (Jaccard, 8-gramy): {sr:.1%}")
    print(f"  par >= 90%: {sum(1 for p in pary if p[0]>=.9)} / {len(pary)}")
    print(f"  par >= 70%: {sum(1 for p in pary if p[0]>=.7)} / {len(pary)}")
    print("  najbardziej zblizone:")
    for j,a,b in pary[:3]: print(f"    {j:.1%}  {a.replace('https://e-kancelaria.app','')}  vs  {b.replace('https://e-kancelaria.app','')}")
    dl=[len(dane[u].split()) for u in lst]
    print(f"  slow na stronie: min={min(dl)} mediana={sorted(dl)[len(dl)//2]} max={max(dl)}")
