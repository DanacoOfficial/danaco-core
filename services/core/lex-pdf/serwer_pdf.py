#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Generator PDF danaco-lex.pl: dane z uslugi odczytu repozytorium, sklad HTML
wedlug pakietu identyfikacji, WeasyPrint, bufor po kluczu, sklad w tle ponad
prog objetosci. Autoteza oznaczona jako opracowanie maszynowe, nie teza sadu.
Barwy z tokeny.py — w PDF zmienna CSS nie dziala (wyjatek od DL-CSS-01).
"""

import hashlib
import hmac
import html
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

KATALOG = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, KATALOG)
from tokeny import KOLOR  # noqa: E402

ADRES = os.environ.get("LEX_PDF_ADRES", "127.0.0.1")
PORT = int(os.environ.get("LEX_PDF_PORT", "8796"))
SEKRET = os.environ.get("LEX_PDF_SEKRET", "")
REPO = os.environ.get("LEX_REPO_URL", "http://127.0.0.1:8015")
REPO_SEKRET = os.environ.get("LEX_REPO_SEKRET", "")
BUFOR = os.environ.get("LEX_PDF_BUFOR", "/var/lib/danaco-lex-pdf")
WERSJA_SZABLONU = "1"
PROG_TLA = int(os.environ.get("LEX_PDF_PROG_TLA", "150000"))   # znakow tekstu
LIMIT_PAKIETU = int(os.environ.get("LEX_PDF_LIMIT_PAKIETU", "10"))
RETENCJA_DNI = int(os.environ.get("LEX_PDF_RETENCJA_DNI", "30"))
KROJE = os.path.join(KATALOG, "kroje")
PAPETERIE_PLIK = os.environ.get("LEX_PDF_PAPETERIE",
                                os.path.join(KATALOG, "papeterie.json"))

# Papeteria serwisu, z ktorego przyszlo zadanie (§ 7.2). Dwa serwisy, dwie
# papeterie. Brak parametru `serwis` to danaco-lex — tak jak bylo dotad,
# wiec stare wywolania witryny nie zmieniaja wyniku.
PAPETERIA_DOMYSLNA = "danaco-lex"
PAPETERIE = {
    "danaco-lex": {
        "marka": "Danaco LEX",
        "domena": "danaco-lex.pl",
        "zrodlo": "baza Danaco LEX",
        "znak": "logo-poziomy.svg",
        "przedrostek": "danaco-lex",
        "znak_wodny": "Danaco LEX · okres bezpłatny",
        "kolory": {},
    },
    "e-kancelaria": {
        "marka": "e-Kancelaria",
        "domena": "e-kancelaria.app",
        "zrodlo": "baza Danaco LEX",
        "znak": "logo-e-kancelaria.svg",
        "przedrostek": "e-kancelaria",
        "znak_wodny": "e-Kancelaria · okres bezpłatny",
        "kolory": {},
    },
}
try:
    with open(PAPETERIE_PLIK, encoding="utf-8") as _f:
        for _nazwa, _opis in (json.load(_f) or {}).items():
            PAPETERIE.setdefault(_nazwa, dict(PAPETERIE[PAPETERIA_DOMYSLNA]))
            PAPETERIE[_nazwa].update(_opis)
except FileNotFoundError:
    pass


def papeteria(nazwa: str) -> dict:
    """Opis papeterii wraz z barwami. Barwy wlasne serwisu nadpisuja
    wspolne; brak wpisu znaczy identyfikacje Danaco LEX."""
    opis = dict(PAPETERIE.get(nazwa or PAPETERIA_DOMYSLNA)
                or PAPETERIE[PAPETERIA_DOMYSLNA])
    barwy = dict(KOLOR)
    barwy.update(opis.get("kolory") or {})
    opis["barwy"] = barwy
    opis["nazwa"] = nazwa or PAPETERIA_DOMYSLNA
    return opis


def znak_marki(pap: dict) -> str:
    """Znak graficzny papeterii. Gdy pliku nie ma, wychodzi sam wyraz marki
    — nigdy cudzy znak, bo to bylaby zla papeteria na dokumencie."""
    sciezka = os.path.join(KATALOG, pap.get("znak") or "")
    if pap.get("znak") and os.path.isfile(sciezka):
        with open(sciezka, encoding="utf-8") as f:
            return f.read()
    return ('<p style="font-family:\'Cormorant Garamond\',serif;font-size:22pt;'
            'font-weight:700;margin:0;color:%s">%s</p>'
            % (pap["barwy"]["brandPrimary"], esc(pap["marka"])))

_zadania: dict = {}
_zamek = threading.Lock()
_semafor = threading.Semaphore(2)


def repo(sciezka: str) -> dict:
    req = urllib.request.Request(REPO + sciezka, headers={"X-Lex-Sekret": REPO_SEKRET})
    try:
        with urllib.request.urlopen(req, timeout=60) as o:
            return json.loads(o.read())
    except urllib.error.HTTPError as b:
        # Repozytorium odpowiada 404 {"ok": false, "kod": "brak_orzeczenia"};
        # bez odczytu ciała brak orzeczenia wracał jako 500 „blad_odczytu” (07.10.2026).
        if b.code == 404:
            try:
                return json.loads(b.read())
            except ValueError:
                return {"ok": False, "kod": "brak_orzeczenia"}
        raise


def data_pl(iso):
    if not iso:
        return ""
    s = str(iso)[:10].split("-")
    return f"{s[2]}.{s[1]}.{s[0]}" if len(s) == 3 else str(iso)


def esc(s) -> str:
    return html.escape(oczysc(str(s or "")))


_PUA = re.compile("[\ue000-\uf8ff\x00-\x08\x0b\x0c\x0e-\x1f]")


def oczysc(tekst: str) -> str:
    """Znaki z zakresu prywatnego (punktory z Wingdings w orzeczeniach) wywalaja
    sklad PDF; zamiana na zwykly punktor nie zmienia tresci."""
    return _PUA.sub("\u2022", tekst or "")


def akapity(tekst: str) -> str:
    czesci = [x.strip() for x in re.split(r"\r?\n\s*\r?\n|\r?\n(?=\s*[A-ZĄĆĘŁŃÓŚŹŻ])", oczysc(tekst)) if x.strip()]
    return "".join(f"<p>{esc(x)}</p>" for x in czesci)


STYL = """
@font-face {{ font-family: "Cormorant Garamond"; src: url("{k}/cormorant-latin-ext.woff2") format("woff2"), url("{k}/cormorant-latin.woff2") format("woff2"); font-weight: 400 700; }}
@font-face {{ font-family: "Plus Jakarta Sans"; src: url("{k}/jakarta-latin-ext.woff2") format("woff2"), url("{k}/jakarta-latin.woff2") format("woff2"); font-weight: 200 800; }}
@font-face {{ font-family: "IBM Plex Mono"; src: url("{k}/plexmono-400-latin-ext.woff2") format("woff2"), url("{k}/plexmono-400-latin.woff2") format("woff2"); font-weight: 400; }}
@font-face {{ font-family: "IBM Plex Mono"; src: url("{k}/plexmono-600-latin-ext.woff2") format("woff2"), url("{k}/plexmono-600-latin.woff2") format("woff2"); font-weight: 600; }}
@page {{
  size: A4; margin: 22mm 20mm 24mm 20mm;
  @top-left {{ content: "{sygnatura}"; font-family: "IBM Plex Mono", monospace; font-size: 8pt; color: {muted}; }}
  @top-right {{ content: "{marka}"; font-family: "Plus Jakarta Sans", sans-serif; font-size: 8pt; font-weight: 700; color: {gold_dark}; }}
  @bottom-left {{ content: "{marka} · {domena} · pobrano {pobrano}"; font-family: "Plus Jakarta Sans", sans-serif; font-size: 7.5pt; color: {muted}; }}
  @bottom-right {{ content: "strona " counter(page) " z " counter(pages); font-family: "IBM Plex Mono", monospace; font-size: 7.5pt; color: {muted}; }}
}}
@page :first {{ @top-left {{ content: none; }} @top-right {{ content: none; }} }}
body {{ font-family: "Plus Jakarta Sans", sans-serif; color: {text}; font-size: 10pt; line-height: 1.5; }}
h1, h2, h3 {{ font-family: "Cormorant Garamond", serif; font-weight: 700; color: {text}; margin: 0; }}
.okladka {{ page-break-after: always; display: flex; flex-direction: column; min-height: 240mm; }}
.okladka__znak {{ width: 52mm; margin-bottom: 26mm; }}
.okladka__nad {{ font-size: 8pt; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; color: {gold_dark}; margin-bottom: 6mm; }}
.okladka__sygnatura {{ font-family: "IBM Plex Mono", monospace; font-weight: 600; font-size: 30pt; color: {primary}; line-height: 1.05; margin-bottom: 4mm; }}
.okladka__sad {{ font-family: "Cormorant Garamond", serif; font-size: 20pt; font-weight: 600; margin-bottom: 2mm; }}
.okladka__meta {{ font-size: 10pt; color: {secondary}; margin-bottom: 10mm; }}
.ramka {{ border: 1px solid {border}; border-left: 3px solid {gold}; padding: 5mm 6mm; margin: 0 0 6mm; page-break-inside: avoid; }}
.ramka--auto {{ border-left-color: {primary}; background: {surface2}; }}
.ramka__etykieta {{ font-family: "IBM Plex Mono", monospace; font-size: 7.5pt; letter-spacing: .08em; text-transform: uppercase; color: {muted}; margin-bottom: 2mm; }}
.ramka p {{ margin: 0 0 2mm; font-size: 10.5pt; line-height: 1.5; }}
.ramka ol {{ margin: 0; padding-left: 5mm; }}
.ramka li {{ margin-bottom: 2mm; font-size: 9.5pt; }}
.norma {{ font-family: "IBM Plex Mono", monospace; font-size: 8.5pt; color: {primary}; }}
.metryka {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 3mm 6mm; font-size: 9pt; margin-bottom: 8mm; }}
.metryka dt {{ font-size: 7pt; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: {muted}; }}
.metryka dd {{ margin: 0; }}
.okladka__dol {{ margin-top: auto; font-size: 8pt; color: {muted}; border-top: 1px solid {border}; padding-top: 4mm; }}
h2.sekcja {{ font-size: 16pt; margin: 8mm 0 4mm; padding-bottom: 2mm; border-bottom: 1px solid {border}; }}
.tresc p {{ margin: 0 0 3mm; text-align: justify; hyphens: auto; }}
.przepisy {{ columns: 2; column-gap: 8mm; font-size: 9pt; }}
.przepisy li {{ break-inside: avoid; margin-bottom: 1.5mm; }}
.mono {{ font-family: "IBM Plex Mono", monospace; font-size: 8.5pt; }}
.znak-wodny {{ position: fixed; top: 40%; left: 0; right: 0; text-align: center; font-family: "Plus Jakarta Sans", sans-serif; font-size: 36pt; font-weight: 800; color: {gold}; opacity: .13; transform: rotate(-24deg); z-index: -1; }}
.zastrzezenie {{ font-size: 8pt; color: {muted}; margin-top: 8mm; border-top: 1px solid {border}; padding-top: 3mm; }}
.spis {{ font-size: 10pt; }}
.spis li {{ margin-bottom: 2mm; }}
.spis a {{ color: {text}; text-decoration: none; }}
.spis a::after {{ content: leader(". ") target-counter(attr(href), page); }}
"""


def styl(sygnatura: str, pobrano: str, pap: dict) -> str:
    b = pap["barwy"]
    return STYL.format(k=KROJE, sygnatura=esc(sygnatura), pobrano=esc(pobrano), muted=b["textMuted"], gold_dark=b["brandGoldDark"],
                       text=b["textPrimary"], primary=b["brandPrimary"], secondary=b["textSecondary"], border=b["borderSubtle"],
                       gold=b["brandGold"], surface2=b["bgSurface2"],
                       marka=esc(pap["marka"]), domena=esc(pap["domena"]))


def sekcja_orzeczenia(d: dict, pierwsze: bool, znak_wodny: bool, pobrano: str,
                      pap: dict) -> str:
    o = d["orzeczenie"]
    sad = o.get("sad_pelny") or o.get("sad") or ""
    znak = znak_marki(pap)
    autotezy = "".join(
        f"<li>{('<span class=\"norma\">' + esc(a['norma']) + '</span> ') if a.get('norma') else ''}{esc(a['teza'])}</li>"
        for a in d.get("autotezy", []))
    przepisy = "".join(f"<li><span class=\"mono\">{esc(p.get('oznaczenie') or p.get('surowy'))}</span>{(' — ' + esc(p['tytul'])) if p.get('tytul') and p['tytul'] != 'Uchylony' else ''}</li>"
                       for p in d.get("przepisy", []))
    cytuje = ", ".join(esc(c["sygnatura_cel"]) for c in d.get("cytuje", [])[:25])
    ident = f"orz-{o['id']}"
    czesci = [f'<section class="okladka" id="{ident}">']
    if pierwsze:
        czesci.append(f'<div class="okladka__znak">{znak}</div>')
    czesci += [
        f'<p class="okladka__nad">{"Orzeczenie" if not o.get("rodzaj") else esc(o["rodzaj"])} · {esc(pap["zrodlo"])}</p>',
        f'<h1 class="okladka__sygnatura">{esc(o["sygnatura"])}</h1>',
        f'<p class="okladka__sad">{esc(sad)}</p>',
        f'<p class="okladka__meta">{esc(data_pl(o.get("data_wyroku")))}{(" · " + esc(o["dziedzina"])) if o.get("dziedzina") else ""}</p>',
    ]
    if o.get("teza"):
        czesci.append(f'<div class="ramka"><p class="ramka__etykieta">{"Teza pochodna (z uzasadnienia)" if o.get("teza_pochodna") else "Teza"}</p><p>{esc(o["teza"])}</p></div>')
    if autotezy:
        czesci.append(f'<div class="ramka ramka--auto"><p class="ramka__etykieta">Autotezy — opracowanie maszynowe Danaco LEX, nie teza sądu</p><ol>{autotezy}</ol></div>')
    czesci.append('<dl class="metryka">')
    for k, v in (("Sąd", sad), ("Sygnatura", o["sygnatura"]), ("Data orzeczenia", data_pl(o.get("data_wyroku"))), ("Rodzaj", o.get("rodzaj")),
                 ("Nr w źródle", o.get("lex_nr")), ("Objętość", f"{int(o['tekst_znakow']):,}".replace(",", " ") + " znaków" if o.get("tekst_znakow") else None),
                 ("Cytowań w bazie", d.get("ranking") or None), ("Źródło", o.get("zrodlo")), ("Pobrano", pobrano)):
        if v:
            czesci.append(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>")
    czesci.append("</dl>")
    if przepisy:
        czesci.append(f'<h3 style="font-size:11pt;margin-bottom:2mm">Powołane przepisy</h3><ul class="przepisy">{przepisy}</ul>')
    if cytuje:
        czesci.append(f'<p style="font-size:9pt;margin-top:3mm"><strong>Powołane orzeczenia:</strong> <span class="mono">{cytuje}</span></p>')
    czesci.append('<p class="okladka__dol">Dokument sporządzony z bazy Danaco LEX. Treść orzeczenia pochodzi ze źródła publicznego wskazanego w metryce; przed powołaniem w piśmie procesowym sprawdź brzmienie w publikatorze. Serwis udostępnia materiał źródłowy i nie stanowi porady prawnej.</p>')
    czesci.append("</section>")
    tekst = d.get("tekst") or ""
    if tekst.strip():
        czesci.append(f'<section class="tresc"><h2 class="sekcja">Treść orzeczenia — {esc(o["sygnatura"])}</h2>{akapity(tekst)}</section>')
    else:
        czesci.append('<section class="tresc"><p>Baza ma dla tego orzeczenia metrykę i tezę, bez pełnego tekstu uzasadnienia.</p></section>')
    return "".join(czesci)


def html_dokumentu(orzeczenia: list, znak_wodny: bool, pap: dict) -> str:
    pobrano = time.strftime("%d.%m.%Y %H:%M")
    pierwsze = orzeczenia[0]["orzeczenie"]["sygnatura"]
    tytul = pierwsze if len(orzeczenia) == 1 else f"Pakiet {len(orzeczenia)} orzeczeń"
    spis = ""
    if len(orzeczenia) > 1:
        poz = "".join(f'<li><a href="#orz-{d["orzeczenie"]["id"]}">{esc(d["orzeczenie"]["sygnatura"])} — {esc((d["orzeczenie"].get("sad_pelny") or d["orzeczenie"].get("sad") or "")[:60])}</a></li>' for d in orzeczenia)
        znak = znak_marki(pap)
        spis = f'<section class="okladka"><div class="okladka__znak">{znak}</div><p class="okladka__nad">Pakiet orzeczeń · {esc(pap["zrodlo"])}</p><h1 class="okladka__sad" style="font-size:26pt">{tytul}</h1><p class="okladka__meta">Pobrano {pobrano}</p><ol class="spis">{poz}</ol><p class="okladka__dol">Dokument sporządzony z bazy Danaco LEX. Serwis udostępnia materiał źródłowy i nie stanowi porady prawnej.</p></section>'
    tresc = "".join(sekcja_orzeczenia(d, i == 0 and not spis, znak_wodny, pobrano, pap) for i, d in enumerate(orzeczenia))
    zw = f'<div class="znak-wodny">{esc(pap["znak_wodny"])}</div>' if znak_wodny else ""
    return f'<!DOCTYPE html><html lang="pl"><head><meta charset="utf-8"><title>{esc(tytul)} — {esc(pap["marka"])}</title><style>{styl(tytul, pobrano, pap)}</style></head><body>{zw}{spis}{tresc}</body></html>'


def renderuj(orzeczenia: list, znak_wodny: bool, sciezka: str, pap: dict) -> None:
    from weasyprint import HTML
    tmp = sciezka + ".tmp"
    with _semafor:
        HTML(string=html_dokumentu(orzeczenia, znak_wodny, pap), base_url=KATALOG).write_pdf(tmp)
    os.replace(tmp, sciezka)


def klucz_pliku(ids: list, znak_wodny: bool, serwis: str = PAPETERIA_DOMYSLNA) -> str:
    # Papeteria wchodzi do klucza, inaczej drugi serwis dostalby z bufora
    # dokument z cudzym naglowkiem. Domyslna zostaje bez segmentu, zeby
    # dotychczasowy bufor danaco-lex nie unieważnil sie w calosci.
    surowy = f"{WERSJA_SZABLONU}|{'w' if znak_wodny else 'p'}|{','.join(str(i) for i in ids)}"
    if serwis != PAPETERIA_DOMYSLNA:
        surowy = f"{serwis}|{surowy}"
    return hashlib.sha256(surowy.encode()).hexdigest()[:24]


def sciezka_pliku(ids: list, znak_wodny: bool,
                  serwis: str = PAPETERIA_DOMYSLNA) -> str:
    return os.path.join(BUFOR, klucz_pliku(ids, znak_wodny, serwis) + ".pdf")


def przygotuj(ids: list, znak_wodny: bool, synchronicznie: bool | None = None,
              serwis: str = PAPETERIA_DOMYSLNA) -> dict:
    pap = papeteria(serwis)
    plik = sciezka_pliku(ids, znak_wodny, serwis)
    if os.path.isfile(plik):
        return {"ok": True, "gotowy": True, "plik": plik, "z_bufora": True}
    klucz = klucz_pliku(ids, znak_wodny, serwis)
    with _zamek:
        z = _zadania.get(klucz)
        if z and z["stan"] == "w_toku":
            return {"ok": True, "gotowy": False, "stan": "w_przygotowaniu", "od": z["od"]}
        if z and z["stan"] == "blad" and time.time() - z["od"] < 300:
            # Zapamiętany kod (np. brak_orzeczenia → 404), nie zawsze blad_skladu:
            # drugie żądanie o brakujące orzeczenie dawało 500 (07.10.2026, runda 3).
            return {"ok": False, "kod": z.get("kod", "blad_skladu"), "opis": z.get("opis", "")}
        _zadania[klucz] = {"stan": "w_toku", "od": time.time()}
    dane = []
    try:
        for i in ids:
            d = repo(f"/orzeczenia/{int(i)}")
            if d.get("ok") is False:
                raise ValueError(d.get("kod", "brak_orzeczenia"))
            dane.append(d)
    except Exception as b:  # noqa: BLE001
        kod = "brak_orzeczenia" if "brak" in str(b) else "blad_odczytu"
        with _zamek:
            if kod == "brak_orzeczenia":
                _zadania[klucz] = {"stan": "blad", "kod": kod, "od": time.time(), "opis": str(b)[:200]}
            else:
                # Chwilowy błąd odczytu repozytorium nie blokuje ponownej próby przez 5 min.
                _zadania.pop(klucz, None)
        return {"ok": False, "kod": kod, "opis": str(b)[:200]}
    znakow = sum(len(d.get("tekst") or "") for d in dane)
    if synchronicznie is None:
        synchronicznie = znakow <= PROG_TLA

    def praca():
        t0 = time.time()
        try:
            renderuj(dane, znak_wodny, plik, pap)
            with _zamek:
                _zadania[klucz] = {"stan": "gotowy", "od": time.time(), "czas_s": round(time.time() - t0, 1)}
            print(f"pdf gotowy {klucz} serwis={serwis} ids={ids} znakow={znakow} czas={time.time()-t0:.1f}s", flush=True)
        except Exception as b:  # noqa: BLE001
            print(f"pdf blad {klucz} {b!r}", flush=True)
            with _zamek:
                _zadania[klucz] = {"stan": "blad", "od": time.time(), "opis": str(b)[:200]}

    if synchronicznie:
        praca()
        if os.path.isfile(plik):
            return {"ok": True, "gotowy": True, "plik": plik, "z_bufora": False, "znakow": znakow}
        return {"ok": False, "kod": "blad_skladu", "opis": _zadania.get(klucz, {}).get("opis", "")}
    threading.Thread(target=praca, daemon=True, name="pdf-" + klucz).start()
    return {"ok": True, "gotowy": False, "stan": "w_przygotowaniu", "znakow": znakow}


def porzadki() -> None:
    while True:
        try:
            granica = time.time() - RETENCJA_DNI * 86400
            for n in os.listdir(BUFOR):
                p = os.path.join(BUFOR, n)
                if n.endswith(".pdf") and os.path.getmtime(p) < granica:
                    os.remove(p)
            # Rejestr zadan w pamieci nie ma prawa rosnac w nieskonczonosc.
            with _zamek:
                for k in [k for k, z in _zadania.items() if z["stan"] != "w_toku" and time.time() - z["od"] > 86400]:
                    _zadania.pop(k, None)
        except Exception as b:  # noqa: BLE001
            print("porzadki:", b, flush=True)
        time.sleep(6 * 3600)


class Uchwyt(BaseHTTPRequestHandler):
    server_version = "danaco-lex-pdf/1.0"

    def log_message(self, fmt, *args):  # noqa: D102
        pass

    def _json(self, status, dane):
        tresc = json.dumps(dane, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(tresc)))
        self.end_headers()
        self.wfile.write(tresc)

    def _pdf(self, plik, nazwa):
        with open(plik, "rb") as f:
            dane = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Length", str(len(dane)))
        self.send_header("X-Nazwa-Pliku", nazwa)
        self.end_headers()
        self.wfile.write(dane)

    def _sekret(self) -> bool:
        return bool(SEKRET) and hmac.compare_digest(self.headers.get("X-Lex-Sekret", ""), SEKRET)

    def do_GET(self):  # noqa: N802
        u = urlsplit(self.path)
        if u.path == "/stan":
            with _zamek:
                w_toku = sum(1 for z in _zadania.values() if z["stan"] == "w_toku")
            self._json(200, {"ok": True, "usluga": "danaco-lex-pdf", "w_toku": w_toku, "bufor_plikow": len([n for n in os.listdir(BUFOR) if n.endswith(".pdf")]), "papeterie": sorted(PAPETERIE)})
            return
        if not self._sekret():
            self._json(403, {"ok": False, "kod": "obce_zrodlo"})
            return
        p = parse_qs(u.query)
        znak_wodny = p.get("znak_wodny", ["0"])[0] == "1"
        serwis = p.get("serwis", [PAPETERIA_DOMYSLNA])[0] or PAPETERIA_DOMYSLNA
        if serwis not in PAPETERIE:
            # Cicha zamiana dalaby dokument z cudzym naglowkiem — lepiej odmowa.
            self._json(400, {"ok": False, "kod": "nieznany_serwis",
                             "znane": sorted(PAPETERIE)})
            return
        m = re.match(r"^/orzeczenie/(\d+)$", u.path)
        mp = re.match(r"^/pakiet/([\d,]+)$", u.path)
        if not (m or mp):
            self._json(404, {"ok": False, "kod": "brak_trasy"})
            return
        ids = [int(m.group(1))] if m else [int(x) for x in mp.group(1).split(",") if x][:LIMIT_PAKIETU]
        if not ids:
            self._json(400, {"ok": False, "kod": "zle_dane"})
            return
        wynik = przygotuj(ids, znak_wodny, synchronicznie=(p.get("czekaj", ["0"])[0] == "1") or None,
                          serwis=serwis)
        if wynik.get("ok") and wynik.get("gotowy"):
            nazwa = (f"{PAPETERIE[serwis]['przedrostek']}-"
                     f"{'pakiet-' if len(ids) > 1 else ''}"
                     f"{'-'.join(str(i) for i in ids)}.pdf")
            self._pdf(wynik["plik"], nazwa)
            return
        self._json(202 if wynik.get("ok") else (404 if wynik.get("kod") == "brak_orzeczenia" else 500), wynik)


def main():
    if not SEKRET or not REPO_SEKRET:
        raise SystemExit("LEX_PDF_SEKRET i LEX_REPO_SEKRET sa wymagane")
    os.makedirs(BUFOR, exist_ok=True)
    threading.Thread(target=porzadki, daemon=True, name="porzadki").start()
    print(f"danaco-lex-pdf nasluchuje na {ADRES}:{PORT}, bufor {BUFOR}", flush=True)
    # Domyślna kolejka nasłuchu (5) przepełniała się przy kilkunastu równoczesnych
    # żądaniach (TcpExtListenOverflows) — jak w API LEX: 128 (07.10.2026).
    ThreadingHTTPServer.request_queue_size = 128
    ThreadingHTTPServer((ADRES, PORT), Uchwyt).serve_forever()


if __name__ == "__main__":
    main()
