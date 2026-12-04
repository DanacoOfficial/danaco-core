# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import re,sys,urllib.request,gzip,os
SRC=sys.argv[1]
def prod(u):
    r=urllib.request.urlopen(urllib.request.Request("https://e-kancelaria.app"+u,headers={"User-Agent":"Mozilla/5.0","Accept-Encoding":"gzip"}),timeout=40)
    b=r.read()
    if r.headers.get("Content-Encoding")=="gzip": b=gzip.decompress(b)
    h=b.decode("utf-8","replace")
    h=re.sub(r"<script.*?</script>|<style.*?</style>","",h,flags=re.I|re.S)
    return re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",h))
BRUD=re.compile(r'[<>{}=]|className|http|px-|py-|var\(|rounded|flex|grid|text-|bg-|border')
def frazy_zrodla(p):
    t=open(p,encoding="utf-8",errors="replace").read()
    kand=re.findall(r'"([^"\\\n]{30,140})"',t)+re.findall(r'>([^<>{}\n]{30,140})<',t)
    out=set()
    for x in kand:
        x=x.strip()
        if BRUD.search(x): continue
        if not re.search(r'[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]',x): continue
        if x.count(' ')<4: continue
        out.add(re.sub(r'\s+',' ',x))
    return out
for url,pl in [("/cennik","src/app/cennik/page.tsx"),("/o-nas","src/app/o-nas/page.tsx"),
   ("/jak-to-dziala","src/app/jak-to-dziala/page.tsx"),("/porady/rozwod-krok-po-kroku","src/app/porady/rozwod-krok-po-kroku/page.tsx"),
   ("/precedensy","src/app/precedensy/page.tsx"),("/","src/app/page.tsx")]:
    f=os.path.join(SRC,pl)
    if not os.path.exists(f): print(f"{url}: BRAK PLIKU"); continue
    fr=frazy_zrodla(f)
    if not fr: print(f"{url:<30} brak fraz nadajacych sie do porownania"); continue
    tekst=prod(url); brak=[x for x in fr if x not in tekst]
    print(f"{url:<30} fraz: {len(fr):>3}  brak na produkcji: {len(brak):>3}  zgodnosc: {100*(len(fr)-len(brak))/len(fr):.0f}%")
    for x in list(brak)[:2]: print(f"      BRAK: {x[:95]}")
