# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
narzedzia_generatorow.py — publiczny zestaw narzedzi warstwy generatorow.

Kazde narzedzie zwraca odpowiedź (kontrakt wspolny): dane niesione czysto,
ostrzezenia osobno. Dane wyniku: {sciezka, postac ('pdf'|'docx'), dokument}.
Ostrzezenia obejmuja niepelna konfiguracje szablonu firmowego oraz degradacje
skladu (gdy brak programu PDF, dokument zapisuje sie w postaci DOCX).
"""
from __future__ import annotations

import functools
import os

try:
    from .wspolne import dokument as _dok
    from .wspolne import oznaczenia_firmowe as _of
    from .wspolne.odpowiedz import narzedzie, BladGeneratora, BLAD_BRAK_DANYCH
    from .pismo import pismo as _pismo
except ImportError:  # pragma: no cover
    from generatory.wspolne import dokument as _dok
    from generatory.wspolne import oznaczenia_firmowe as _of
    from generatory.wspolne.odpowiedz import narzedzie, BladGeneratora, BLAD_BRAK_DANYCH
    from generatory.pismo import pismo as _pismo


def _postac(sciezka: str) -> str:
    return "pdf" if sciezka.lower().endswith(".pdf") else "docx"


def _dane_wyniku(sciezka: str, nazwa: str, ostrzezenia: list[str],
                 oczekiwano_pdf: bool = True):
    """Buduje pare (dane, ostrzezenia) dla odpowiedzi wyniku skladu."""
    postac = _postac(sciezka)
    ostrz = list(ostrzezenia)
    if oczekiwano_pdf and postac == "docx":
        ostrz.append(
            "sklad PDF niewykonany (brak programu LibreOffice/Word) — dokument "
            "zapisano w postaci DOCX; wykonaj eksport DOCX->PDF")
    return {"sciezka": sciezka, "postac": postac, "dokument": nazwa}, ostrz


def _ostrzezenia_szablonu() -> list[str]:
    """Zbiera ostrzezenia konfiguracyjne szablonu firmowego (bez skladu)."""
    return list(_of.wczytaj().ostrzezenia)


@narzedzie()
def zloz_odpis_karty_sprawy(ctx: dict, sciezka: str):
    """Sklada odpis Karty Sprawy (PDF na szablonie firmowym)."""
    sc = _dok.zloz_odpis_karty_sprawy(ctx, sciezka)
    return _dane_wyniku(sc, "odpis Karty Sprawy", _ostrzezenia_szablonu())


@narzedzie()
def zloz_odpis_mapy_sprawy(ctx: dict, sciezka: str):
    """Sklada odpis Mapy Sprawy (PDF na szablonie firmowym)."""
    sc = _dok.zloz_odpis_mapy_sprawy(ctx, sciezka)
    return _dane_wyniku(sc, "odpis Mapy Sprawy", _ostrzezenia_szablonu())


@narzedzie()
def zloz_analize_prawna(ctx: dict, sciezka: str):
    """Sklada Analize Prawna (PDF na szablonie firmowym)."""
    sc = _dok.zloz_analize_prawna(ctx, sciezka)
    return _dane_wyniku(sc, "Analiza Prawna", _ostrzezenia_szablonu())


@narzedzie()
def zloz_memorandum_sprawy(ctx: dict, sciezka: str):
    """Sklada Memorandum Sprawy (PDF na szablonie firmowym)."""
    sc = _dok.zloz_memorandum_sprawy(ctx, sciezka)
    return _dane_wyniku(sc, "Memorandum Sprawy", _ostrzezenia_szablonu())


@narzedzie()
def zloz_opracowanie(ctx: dict, sciezka: str):
    """Sklada opracowanie ogolne z blokow tresci (PDF na szablonie firmowym)."""
    if not (ctx.get("bloki")):
        raise BladGeneratora(BLAD_BRAK_DANYCH,
                             "opracowanie bez blokow tresci (ctx['bloki'] puste)",
                             {"tytul": ctx.get("tytul")})
    sc = _dok.zloz_opracowanie(ctx, sciezka)
    return _dane_wyniku(sc, str(ctx.get("tytul", "Opracowanie")),
                        _ostrzezenia_szablonu())


@narzedzie()
def zloz_konspekt(ctx: dict, sciezka: str):
    """Sklada konspekt pisma (PDF na szablonie firmowym, postac robocza)."""
    sc = _dok.zloz_konspekt(ctx, sciezka)
    return _dane_wyniku(sc, "Konspekt pisma", _ostrzezenia_szablonu())


@narzedzie()
def zloz_zarzadzenie(ctx: dict, sciezka: str):
    """Sklada zarzadzenie Starszego Referenta (PDF na szablonie firmowym)."""
    if not (ctx.get("zarzadzenie")):
        raise BladGeneratora(BLAD_BRAK_DANYCH,
                             "zarzadzenie bez tresci (ctx['zarzadzenie'] puste)")
    sc = _dok.zloz_zarzadzenie(ctx, sciezka)
    return _dane_wyniku(sc, "Zarzadzenie Starszego Referenta",
                        _ostrzezenia_szablonu())


@narzedzie()
def zloz_opracowania_sprawy(ctx: dict, katalog: str):
    """Sklada pakiet czterech opracowan sprawy (PDF na szablonie firmowym)."""
    sciezki = _dok.zloz_opracowania_sprawy(ctx, katalog)
    ostrz = _ostrzezenia_szablonu()
    if any(_postac(s) == "docx" for s in sciezki):
        ostrz.append(
            "sklad PDF niewykonany dla czesci opracowan (brak programu "
            "LibreOffice/Word) — dokumenty w postaci DOCX")
    dane = {
        "katalog": katalog,
        "opracowania": [
            {"sciezka": s, "postac": _postac(s)} for s in sciezki
        ],
    }
    return dane, ostrz


@narzedzie()
def zloz_pismo_procesowe(ctx: dict, sciezka: str):
    """Sklada finalne pismo procesowe (edytowalny DOCX, wzorzec A–I)."""
    if not (ctx.get("pismo")):
        raise BladGeneratora(BLAD_BRAK_DANYCH,
                             "pismo bez tresci (ctx['pismo'] puste)")
    sc, ostrzezenia = _pismo.zloz_pismo_procesowe(ctx, sciezka)
    # Pismo z zalozenia pozostaje edytowalnym DOCX — brak PDF nie jest degradacja.
    # Ostrzezenia o niewypelnionych markerach szablonu przekazujemy do odpowiedzi
    # narzedzia (pismo z surowymi markerami nie moze wracac jako cichy sukces).
    return _dane_wyniku(sc, "pismo procesowe", ostrzezenia, oczekiwano_pdf=False)


@narzedzie()
def zloz_pismo_procesowe_pdf(ctx: dict, sciezka: str):
    """Sklada pismo procesowe i eksportuje egzemplarz do PDF (na zadanie)."""
    if not (ctx.get("pismo")):
        raise BladGeneratora(BLAD_BRAK_DANYCH,
                             "pismo bez tresci (ctx['pismo'] puste)")
    sc, ostrzezenia = _pismo.zloz_pismo_procesowe_pdf(ctx, sciezka)
    return _dane_wyniku(sc, "pismo procesowe (egzemplarz PDF)", ostrzezenia)


# Zestaw publicznych narzedzi warstwy generatorow (kolejnosc katalogowa).
_NARZEDZIA = (
    zloz_odpis_karty_sprawy, zloz_odpis_mapy_sprawy, zloz_analize_prawna,
    zloz_memorandum_sprawy, zloz_opracowanie, zloz_konspekt, zloz_zarzadzenie,
    zloz_opracowania_sprawy, zloz_pismo_procesowe, zloz_pismo_procesowe_pdf,
)


def _brama_zapisu():
    """Zwraca funkcję opakowującą narzędzie RW bramą dostępu zapisu rdzenia.

    Wszystkie generatory są RW (zapisują dokument do teczki sprawy). Egzekucja
    rozdziału odczyt/zapis musi obowiązywać także tu — inaczej token tylko-do-
    odczytu (OAuth danaco.read bez danaco.write) mógłby zapisać dokument. Getter
    dostępu pobieramy z rdzenia leniwie; przy uruchomieniu bez rdzenia (izolowane
    użycie generatorów) brama jest pomijana bez regresji."""
    try:
        from serwer.rdzen.odpowiedz import dostep_zapisu, KOD_BRAK_UPRAWNIEN_ZAPISU
    except ImportError:
        try:
            from rdzen.odpowiedz import dostep_zapisu, KOD_BRAK_UPRAWNIEN_ZAPISU
        except ImportError:
            return lambda fn: fn

    def opakuj(fn):
        @functools.wraps(fn)
        def z_brama(*args, **kwargs):
            if not dostep_zapisu():
                return {
                    "ok": False, "wersja": "1.0.0",
                    "blad": {
                        "kod": KOD_BRAK_UPRAWNIEN_ZAPISU,
                        "opis": ("Operacja modyfikująca (RW) wymaga uprawnienia zapisu; "
                                 "token tylko do odczytu nie ma prawa zapisać dokumentu "
                                 "do teczki sprawy."),
                        "szczegoly": {"tryb": "RW"}},
                }
            return fn(*args, **kwargs)
        return z_brama
    return opakuj


def zarejestruj(mcp, kontekst=None) -> list:
    """Wpina narzedzia generatorow w serwer MCP (kontrakt rodziny).

    Narzedzia sa opakowane w odpowiedź lokalnym dekoratorem @narzedzie(); przy
    rejestracji dodatkowo owija sie je bramą dostępu zapisu rdzenia (wszystkie
    generatory sa RW). Gdy przekazano kontekst rdzenia, kazde narzedzie trafia
    takze do katalogu kontraktow (rejestr_narzedzi) — nazwa poddana mechanicznej
    kontroli zakazu zargonu, tryb RW zapisany jako kontrakt."""
    brama = _brama_zapisu()
    zarejestrowane = []
    for fn in _NARZEDZIA:
        opis = " ".join((fn.__doc__ or "").split())
        mcp.tool(name=fn.__name__, description=opis,
                 structured_output=False)(brama(fn))
        if kontekst is not None:
            kontekst.rejestr_narzedzi.dodaj(
                nazwa=fn.__name__, wersja="1.0", tryb="RW", opis=opis)
        zarejestrowane.append(fn.__name__)
    return zarejestrowane
