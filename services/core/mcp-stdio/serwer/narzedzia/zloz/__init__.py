# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rodzina zloz (10 narzędzi) — skład dokumentów sprawy.

Narzędzia składają dokumenty na warstwie generatorów (serwer/generatory):
opracowania sprawy, konspekt i zarządzenie na szablonie firmowym (docelowo
PDF, z łagodną degradacją do DOCX przy braku programu składu) oraz finalne
pismo procesowe na dedykowanym szablonie (edytowalny DOCX; egzemplarz PDF na
żądanie).

Treść dokumentów pochodzi z plików rejestrowych teczki sprawy (karta.json ·
mapa.json · rejestr.json); wywołujący może ją uzupełnić parametrem treści.
Dokumenty zapisują się do teczki sprawy: opracowania/ (opracowania, konspekt,
zarządzenie) oraz pisma/ (pismo procesowe). Zapis jest wersjonowany:
{rodzaj}_v{N}.docx/.pdf — kolejna wersja dostaje wyższy numer, poprzednie
wersje pozostają nietknięte.
"""
from __future__ import annotations

import datetime as _dt
import re
import unicodedata
from pathlib import Path

from serwer.generatory.pismo import pismo as _pismo
from serwer.generatory.wspolne import dokument as _dok
from serwer.generatory.wspolne import oznaczenia_firmowe as _of
from serwer.modul_glowny.kontrakt_odpowiedzi import (BladNarzedzia, narzedzie,
                                                     wykonane)
from serwer.modul_glowny.otoczenie_sprawy import (odczytaj_json,
                                                  plik_rejestrowy,
                                                  teczka_sprawy)

# Przyczyna łagodnej degradacji składu PDF (brak programu składu).
_PRZYCZYNA_DEGRADACJI = (
    "skład PDF niewykonany — brak programu składu (LibreOffice w trybie "
    "bezokiennym albo eksport przez MS Word); dokument zapisany w postaci "
    "DOCX, eksport DOCX→PDF do wykonania osobno")


def _dzis() -> str:
    return _dt.date.today().isoformat()


def _slug(tekst: str, zastepczy: str = "dokument") -> str:
    """Normalizuje człon nazwy pliku: małe litery, bez znaków diakrytycznych,
    separatory wewnętrzne — podkreślnik."""
    tekst = unicodedata.normalize("NFKD", str(tekst))
    tekst = "".join(z for z in tekst if not unicodedata.combining(z))
    tekst = re.sub(r"[^A-Za-z0-9]+", "_", tekst).strip("_").lower()
    return tekst or zastepczy


def _kolejna_wersja(katalog: Path, rodzaj: str) -> int:
    """Wyznacza kolejny numer wersji dokumentu {rodzaj}_v{N} w katalogu.
    Poprzednie wersje pozostają zachowane — nowy zapis dostaje wyższy numer."""
    najwyzsza = 0
    wzor = re.compile(re.escape(rodzaj) + r"_v(\d+)(\.|$)")
    if katalog.exists():
        for pozycja in katalog.iterdir():
            trafienie = wzor.match(pozycja.name)
            if trafienie:
                najwyzsza = max(najwyzsza, int(trafienie.group(1)))
    return najwyzsza + 1


def _pliki_rejestrowe(sprawa: str) -> tuple[Path, dict, dict, dict]:
    """Ustala teczkę sprawy i wczytuje komplet plików rejestrowych."""
    teczka = teczka_sprawy(sprawa)
    karta = odczytaj_json(plik_rejestrowy(teczka, "karta.json"))
    mapa = odczytaj_json(plik_rejestrowy(teczka, "mapa.json"))
    rejestr = odczytaj_json(plik_rejestrowy(teczka, "rejestr.json"))
    return teczka, karta, mapa, rejestr


def _meta(karta: dict) -> dict:
    return {"sygnatura": karta.get("sygnatura") or "—", "data_gen": _dzis()}


def _polacz(podstawa: dict, uzupelnienie: dict | None) -> dict:
    """Łączy treść z plików rejestrowych z uzupełnieniem wywołującego
    (uzupełnienie ma pierwszeństwo przy tych samych polach)."""
    wynik = dict(podstawa)
    if isinstance(uzupelnienie, dict):
        wynik.update(uzupelnienie)
    return wynik


def _ostrzezenia_szablonu() -> list[str]:
    """Ostrzeżenia konfiguracyjne szablonu firmowego (np. brak oznaczeń)."""
    return list(_of.wczytaj().ostrzezenia)


def _wynik_skladu(nazwa_dokumentu: str, sciezka: str, wersja: int,
                  teczka: Path, ostrzezenia: list[str],
                  oczekiwano_pdf: bool = True) -> dict:
    """Buduje treść wyniku składu: ścieżki DOCX/PDF, postać, wersja.

    Przy oczekiwanym PDF i zapisie w postaci DOCX (łagodna degradacja)
    wynik niesie pole "pdf": None oraz "przyczyna_degradacji".
    """
    postac = "pdf" if sciezka.lower().endswith(".pdf") else "docx"
    wynik = {
        "dokument": nazwa_dokumentu,
        "teczka": teczka.name,
        "sciezka": sciezka,
        "postac": postac,
        "wersja": wersja,
        "docx": sciezka if postac == "docx" else None,
        "pdf": sciezka if postac == "pdf" else None,
        "przyczyna_degradacji": None,
        "ostrzezenia": list(ostrzezenia),
    }
    if oczekiwano_pdf and postac == "docx":
        wynik["przyczyna_degradacji"] = _PRZYCZYNA_DEGRADACJI
    return wynik


# ── Budowa treści z plików rejestrowych ──────────────────────────────────────

def _tresc_karty(karta: dict, mapa: dict) -> dict:
    """Treść odpisu Karty Sprawy z karta.json i wykazu dokumentów Mapy."""
    return {
        "strony": karta.get("strona") or "—",
        "organ": karta.get("organ") or "—",
        "etap": karta.get("status") or "—",
        "terminy": karta.get("termin_reakcji") or "—",
        "wykaz": mapa.get("dokumenty") or [],
    }


def _tresc_mapy(karta: dict, mapa: dict) -> dict:
    """Treść odpisu Mapy Sprawy z mapa.json (ustalenia sprawy)."""
    linia = mapa.get("zasadnicza_linia") or {}
    return {
        "dane_ewidencyjne": {
            "sygnatura": karta.get("sygnatura"),
            "strony": karta.get("strona"),
            "etap": karta.get("status"),
            "terminy": karta.get("termin_reakcji"),
        },
        "aktualny_stan": linia.get("opis"),
        "rekonstrukcja_warstwy": {
            "W1_chronologia": mapa.get("chronologia") or [],
            "W2_mapa_faktow": mapa.get("twierdzenia") or [],
        },
        "wykaz_dowodow": {
            "ciezar": mapa.get("rozkład_ciężaru"),
            "wnioski_dow": mapa.get("wnioski_dowodowe") or [],
        },
        "hipotezy_niewiarygodnosci": mapa.get("hipotezy_niewiaryg") or [],
        "rejestr_szans": mapa.get("szanse_procesowe") or [],
        "zasob_argumentow": linia.get("zasób_argumentów") or [],
        "wektory_ryzyka": mapa.get("czynniki_ryzyka") or [],
    }


def _tresc_analizy(mapa: dict) -> dict:
    """Treść Analizy Prawnej z mapa.json (podstawy, subsumpcja, linia)."""
    subsumpcja = mapa.get("wynik_subsumpcji")
    if isinstance(subsumpcja, dict):
        subsumpcja = [subsumpcja]
    elif not isinstance(subsumpcja, list):
        subsumpcja = []
    linia = mapa.get("zasadnicza_linia") or {}
    zasadnicza = {}
    if linia.get("opis"):
        zasadnicza = {"opis": linia.get("opis"),
                      "ocena": linia.get("prognoza_wyniku"),
                      "skladowe": linia.get("zasób_argumentów") or []}
    return {
        "podstawy_prawne": mapa.get("podstawy_prawne") or [],
        "subsumpcja": subsumpcja,
        "zasadnicza_linia": zasadnicza,
    }


def _rodzaj_pisma(pismo: dict, rodzaj: str) -> str:
    """Człon nazwy pliku pisma: jawny parametr, potem profil/tytuł pisma."""
    if rodzaj:
        return _slug(rodzaj, "pismo_procesowe")
    return _slug(pismo.get("profil") or pismo.get("tytul")
                 or "pismo_procesowe", "pismo_procesowe")


def zarejestruj(mcp) -> None:

    # ── Opracowania sprawy (teczka/opracowania) ──────────────────────────────

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład odpisu Karty Sprawy (szablon firmowy, docelowo "
                    "PDF) z karta.json i wykazu dokumentów Mapy Sprawy; "
                    "zapis wersjonowany do teczka/opracowania/.")
    def zloz_odpis_karty_sprawy(sprawa: str, tresc: dict | None = None) -> dict:
        teczka, karta, mapa, _ = _pliki_rejestrowe(sprawa)
        katalog = teczka / "opracowania"
        katalog.mkdir(parents=True, exist_ok=True)
        wersja = _kolejna_wersja(katalog, "odpis_karty_sprawy")
        cel = katalog / f"odpis_karty_sprawy_v{wersja}.pdf"
        ctx = {"meta": _meta(karta),
               "karta": _polacz(_tresc_karty(karta, mapa), tresc)}
        sciezka = _dok.zloz_odpis_karty_sprawy(ctx, str(cel))
        return wykonane("zloz_odpis_karty_sprawy", _wynik_skladu(
            "odpis Karty Sprawy", sciezka, wersja, teczka,
            _ostrzezenia_szablonu()))

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład odpisu Mapy Sprawy (szablon firmowy, docelowo "
                    "PDF) z ustaleń mapa.json; zapis wersjonowany do "
                    "teczka/opracowania/.")
    def zloz_odpis_mapy_sprawy(sprawa: str, tresc: dict | None = None) -> dict:
        teczka, karta, mapa, _ = _pliki_rejestrowe(sprawa)
        katalog = teczka / "opracowania"
        katalog.mkdir(parents=True, exist_ok=True)
        wersja = _kolejna_wersja(katalog, "odpis_mapy_sprawy")
        cel = katalog / f"odpis_mapy_sprawy_v{wersja}.pdf"
        ctx = {"meta": _meta(karta),
               "akta": _polacz(_tresc_mapy(karta, mapa), tresc)}
        sciezka = _dok.zloz_odpis_mapy_sprawy(ctx, str(cel))
        return wykonane("zloz_odpis_mapy_sprawy", _wynik_skladu(
            "odpis Mapy Sprawy", sciezka, wersja, teczka,
            _ostrzezenia_szablonu()))

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład Analizy Prawnej (szablon firmowy, docelowo PDF) "
                    "z podstaw prawnych i subsumpcji Mapy Sprawy, z "
                    "uzupełnieniem treści; zapis wersjonowany do "
                    "teczka/opracowania/.")
    def zloz_analize_prawna(sprawa: str, tresc: dict | None = None) -> dict:
        teczka, karta, mapa, _ = _pliki_rejestrowe(sprawa)
        katalog = teczka / "opracowania"
        katalog.mkdir(parents=True, exist_ok=True)
        wersja = _kolejna_wersja(katalog, "analiza_prawna")
        cel = katalog / f"analiza_prawna_v{wersja}.pdf"
        ctx = {"meta": _meta(karta),
               "ratio": _polacz(_tresc_analizy(mapa), tresc)}
        sciezka = _dok.zloz_analize_prawna(ctx, str(cel))
        return wykonane("zloz_analize_prawna", _wynik_skladu(
            "Analiza Prawna", sciezka, wersja, teczka,
            _ostrzezenia_szablonu()))

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład Memorandum Sprawy — przygotowania do rozprawy "
                    "(szablon firmowy, docelowo PDF); treść memorandum "
                    "przekazuje wywołujący, dane ewidencyjne z karta.json; "
                    "zapis wersjonowany do teczka/opracowania/.")
    def zloz_memorandum_sprawy(sprawa: str, tresc: dict | None = None) -> dict:
        teczka, karta, mapa, _ = _pliki_rejestrowe(sprawa)
        katalog = teczka / "opracowania"
        katalog.mkdir(parents=True, exist_ok=True)
        wersja = _kolejna_wersja(katalog, "memorandum_sprawy")
        cel = katalog / f"memorandum_sprawy_v{wersja}.pdf"
        podstawa = {"strony": karta.get("strona") or "—",
                    "etap": karta.get("status") or "—",
                    "termin_rozprawy": karta.get("termin_reakcji") or "—"}
        plan = mapa.get("plan_posiedzeń")
        if isinstance(plan, dict) and plan:
            podstawa.update(plan)
        ctx = {"meta": _meta(karta),
               "memorandum": _polacz(podstawa, tresc)}
        sciezka = _dok.zloz_memorandum_sprawy(ctx, str(cel))
        return wykonane("zloz_memorandum_sprawy", _wynik_skladu(
            "Memorandum Sprawy", sciezka, wersja, teczka,
            _ostrzezenia_szablonu()))

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład opracowania ogólnego z bloków treści (szablon "
                    "firmowy, docelowo PDF); wymagane bloki treści; zapis "
                    "wersjonowany do teczka/opracowania/.")
    def zloz_opracowanie(sprawa: str, tytul: str, bloki: list,
                         oznaczenie_robocze: str = "") -> dict:
        if not bloki:
            raise BladNarzedzia(
                "opracowanie bez bloków treści — przekaż parametr bloki "
                "(lista bloków: naglowek/podtytul/akapit/teza/lista/tabela)")
        teczka, karta, _, _ = _pliki_rejestrowe(sprawa)
        katalog = teczka / "opracowania"
        katalog.mkdir(parents=True, exist_ok=True)
        rodzaj = f"opracowanie_{_slug(tytul, 'ogolne')}"
        wersja = _kolejna_wersja(katalog, rodzaj)
        cel = katalog / f"{rodzaj}_v{wersja}.pdf"
        ctx = {"meta": _meta(karta), "tytul": tytul, "bloki": bloki}
        if oznaczenie_robocze:
            ctx["oznaczenie_robocze"] = oznaczenie_robocze
        sciezka = _dok.zloz_opracowanie(ctx, str(cel))
        return wykonane("zloz_opracowanie", _wynik_skladu(
            str(tytul), sciezka, wersja, teczka, _ostrzezenia_szablonu()))

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład konspektu pisma — postać robocza do zatwierdzenia "
                    "przez Operatora (szablon firmowy, docelowo PDF); zapis "
                    "wersjonowany do teczka/opracowania/.")
    def zloz_konspekt(sprawa: str, konspekt: dict | None = None) -> dict:
        teczka, karta, _, _ = _pliki_rejestrowe(sprawa)
        katalog = teczka / "opracowania"
        katalog.mkdir(parents=True, exist_ok=True)
        wersja = _kolejna_wersja(katalog, "konspekt")
        cel = katalog / f"konspekt_v{wersja}.pdf"
        podstawa = {"strony": karta.get("strona") or "—"}
        ctx = {"meta": _meta(karta),
               "konspekt": _polacz(podstawa, konspekt)}
        sciezka = _dok.zloz_konspekt(ctx, str(cel))
        return wykonane("zloz_konspekt", _wynik_skladu(
            "Konspekt pisma", sciezka, wersja, teczka,
            _ostrzezenia_szablonu()))

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład zarządzenia Prowadzącego sprawę (szablon firmowy, "
                    "docelowo PDF); wymagana treść zarządzenia; zapis "
                    "wersjonowany do teczka/opracowania/.")
    def zloz_zarzadzenie(sprawa: str, zarzadzenie: dict) -> dict:
        if not zarzadzenie:
            raise BladNarzedzia(
                "zarządzenie bez treści — przekaż parametr zarzadzenie "
                "(oznaczenie sprawy, wykaz dokumentów, kwalifikacja biegu, "
                "termin reakcji, polecenia)")
        teczka, karta, _, _ = _pliki_rejestrowe(sprawa)
        katalog = teczka / "opracowania"
        katalog.mkdir(parents=True, exist_ok=True)
        wersja = _kolejna_wersja(katalog, "zarzadzenie")
        cel = katalog / f"zarzadzenie_v{wersja}.pdf"
        ctx = {"meta": _meta(karta), "zarzadzenie": zarzadzenie}
        sciezka = _dok.zloz_zarzadzenie(ctx, str(cel))
        return wykonane("zloz_zarzadzenie", _wynik_skladu(
            "Zarządzenie Prowadzącego sprawę", sciezka, wersja, teczka,
            _ostrzezenia_szablonu()))

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład pakietu czterech opracowań sprawy (odpis Karty, "
                    "odpis Mapy, Analiza Prawna, Memorandum) do wersjonowanego "
                    "podkatalogu teczka/opracowania/opracowania_sprawy_v{N}/.")
    def zloz_opracowania_sprawy(sprawa: str, tresc: dict | None = None) -> dict:
        teczka, karta, mapa, _ = _pliki_rejestrowe(sprawa)
        katalog_opracowan = teczka / "opracowania"
        katalog_opracowan.mkdir(parents=True, exist_ok=True)
        wersja = _kolejna_wersja(katalog_opracowan, "opracowania_sprawy")
        katalog = katalog_opracowan / f"opracowania_sprawy_v{wersja}"
        uzup = tresc if isinstance(tresc, dict) else {}
        ctx = {
            "meta": _meta(karta),
            "karta": _polacz(_tresc_karty(karta, mapa), uzup.get("karta")),
            "akta": _polacz(_tresc_mapy(karta, mapa), uzup.get("akta")),
            "ratio": _polacz(_tresc_analizy(mapa), uzup.get("ratio")),
            "memorandum": _polacz(
                {"strony": karta.get("strona") or "—",
                 "etap": karta.get("status") or "—",
                 "termin_rozprawy": karta.get("termin_reakcji") or "—"},
                uzup.get("memorandum")),
        }
        sciezki = _dok.zloz_opracowania_sprawy(ctx, str(katalog))
        ostrzezenia = _ostrzezenia_szablonu()
        degradacja = any(s.lower().endswith(".docx") for s in sciezki)
        return wykonane("zloz_opracowania_sprawy", {
            "teczka": teczka.name,
            "katalog": str(katalog),
            "wersja": wersja,
            "opracowania": [
                {"sciezka": s,
                 "postac": "pdf" if s.lower().endswith(".pdf") else "docx"}
                for s in sciezki],
            "przyczyna_degradacji": (_PRZYCZYNA_DEGRADACJI if degradacja
                                     else None),
            "ostrzezenia": ostrzezenia,
        })

    # ── Pismo procesowe (teczka/pisma) ───────────────────────────────────────

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład finalnego pisma procesowego (edytowalny DOCX na "
                    "dedykowanym szablonie, wzorzec A–I); wymagana treść "
                    "pisma; zapis wersjonowany {rodzaj}_v{N}.docx do "
                    "teczka/pisma/.")
    def zloz_pismo_procesowe(sprawa: str, pismo: dict,
                             rodzaj: str = "") -> dict:
        if not pismo:
            raise BladNarzedzia(
                "pismo bez treści — przekaż parametr pismo (tytuł, odbiorca, "
                "petitum, uzasadnienie; patrz model danych generatora pisma)")
        teczka, karta, _, _ = _pliki_rejestrowe(sprawa)
        katalog = teczka / "pisma"
        katalog.mkdir(parents=True, exist_ok=True)
        czlon = _rodzaj_pisma(pismo, rodzaj)
        wersja = _kolejna_wersja(katalog, czlon)
        cel = katalog / f"{czlon}_v{wersja}.docx"
        pm = dict(pismo)
        pm.setdefault("sygnatura", karta.get("sygnatura"))
        ctx = {"meta": _meta(karta), "pismo": pm}
        sciezka, ostrzezenia = _pismo.zloz_pismo_procesowe(ctx, str(cel))
        # Pismo z założenia pozostaje edytowalnym DOCX — brak PDF nie jest
        # degradacją; egzemplarz PDF składa zloz_pismo_procesowe_pdf.
        return wykonane("zloz_pismo_procesowe", _wynik_skladu(
            "pismo procesowe", sciezka, wersja, teczka, ostrzezenia,
            oczekiwano_pdf=False))

    @narzedzie(mcp, rodzina="zloz", tryb="zapis",
               opis="Skład pisma procesowego z egzemplarzem PDF (na żądanie); "
                    "wymagana treść pisma; zapis wersjonowany "
                    "{rodzaj}_v{N}.pdf (przy łagodnej degradacji .docx) do "
                    "teczka/pisma/.")
    def zloz_pismo_procesowe_pdf(sprawa: str, pismo: dict,
                                 rodzaj: str = "") -> dict:
        if not pismo:
            raise BladNarzedzia(
                "pismo bez treści — przekaż parametr pismo (tytuł, odbiorca, "
                "petitum, uzasadnienie; patrz model danych generatora pisma)")
        teczka, karta, _, _ = _pliki_rejestrowe(sprawa)
        katalog = teczka / "pisma"
        katalog.mkdir(parents=True, exist_ok=True)
        czlon = _rodzaj_pisma(pismo, rodzaj)
        wersja = _kolejna_wersja(katalog, czlon)
        cel = katalog / f"{czlon}_v{wersja}.pdf"
        pm = dict(pismo)
        pm.setdefault("sygnatura", karta.get("sygnatura"))
        ctx = {"meta": _meta(karta), "pismo": pm}
        sciezka, ostrzezenia = _pismo.zloz_pismo_procesowe_pdf(ctx, str(cel))
        return wykonane("zloz_pismo_procesowe_pdf", _wynik_skladu(
            "pismo procesowe (egzemplarz PDF)", sciezka, wersja, teczka,
            ostrzezenia))
