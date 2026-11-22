# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import json, re, sys, urllib.request, urllib.error, concurrent.futures as cf, gzip, io

UA = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
urls = [l.strip() for l in open(sys.argv[1]) if l.strip()]

def get(url, redirect=False):
    class NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl): return None
    op = urllib.request.build_opener() if redirect else urllib.request.build_opener(NoRedir)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    try:
        r = op.open(req, timeout=45)
        body, hdr, code, final = r.read(), dict(r.headers), r.getcode(), r.geturl()
    except urllib.error.HTTPError as e:
        body, hdr, code, final = e.read(), dict(e.headers), e.code, url
    except Exception as e:
        return {"url": url, "kod": "ERR", "blad": str(e)[:120]}
    if hdr.get("Content-Encoding") == "gzip":
        try: body = gzip.decompress(body)
        except Exception: pass
    html = body.decode("utf-8", "replace")
    def one(pat, g=1):
        m = re.search(pat, html, re.I | re.S)
        return m.group(g).strip() if m else None
    return {
        "url": url, "kod": code, "lokalizacja": hdr.get("Location"),
        "typ": hdr.get("Content-Type", "").split(";")[0],
        "xrobots": hdr.get("X-Robots-Tag"),
        "rozmiar": len(body),
        "tytul": one(r"<title[^>]*>(.*?)</title>"),
        "opis": one(r'<meta[^>]+name="description"[^>]+content="([^"]*)"') or one(r'<meta[^>]+content="([^"]*)"[^>]+name="description"'),
        "kanoniczny": one(r'<link[^>]+rel="canonical"[^>]+href="([^"]*)"') or one(r'<link[^>]+href="([^"]*)"[^>]+rel="canonical"'),
        "robots": one(r'<meta[^>]+name="robots"[^>]+content="([^"]*)"') or one(r'<meta[^>]+content="([^"]*)"[^>]+name="robots"'),
        "h1": [re.sub(r"<[^>]+>", "", x).strip()[:120] for x in re.findall(r"<h1[^>]*>(.*?)</h1>", html, re.I | re.S)],
        "og": one(r'<meta[^>]+property="og:url"[^>]+content="([^"]*)"'),
        "ld": len(re.findall(r'application/ld\+json', html, re.I)),
        "tekst_znakow": len(re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", html, flags=re.I|re.S))),
    }

with cf.ThreadPoolExecutor(max_workers=8) as ex:
    res = list(ex.map(get, urls))
json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
print("pobrano:", len(res))
