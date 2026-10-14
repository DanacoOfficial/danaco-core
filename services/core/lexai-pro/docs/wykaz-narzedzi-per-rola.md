# Wykaz narzędzi per rola

Dokument wygenerowany z katalogu kontraktów serwera (`serwer/rdzen/uprawnienia_rol.py`). Nazwa narzędzia w kliencie: prefiks `mcp__danaco-core-lexai-pro__` + nazwa domenowa. Reguła dla wątku powołanego jest wyprowadzana z trybu (RO/RW) i rodziny — nie z ręcznej listy — więc pozostaje zgodna z rzeczywistym zbiorem narzędzi.

- **Starszy Referent** (wątek główny): pełny dostęp — **66** narzędzi.
- **Referent Sprawozdawca** (wątek powołany): wyłącznie odczyt (RO) spoza rodzin zastrzeżonych — **44** narzędzi.

Rodziny zastrzeżone dla wątku głównego: kontrola, rejestr, repertorium, dziennik, zloz (generatory).

| Narzędzie | Rodzina | Tryb | Starszy Referent | Referent Sprawozdawca |
|---|---|:--:|:--:|:--:|
| `akta_mapa_stanu` | akta | RO | ✅ | ✅ |
| `akta_odczytaj_ustalenie` | akta | RO | ✅ | ✅ |
| `akta_tor` | akta | RW | ✅ | — |
| `akta_zaloz` | akta | RW | ✅ | — |
| `akta_zapisz_ustalenie` | akta | RW | ✅ | — |
| `dokument_analiza_pdf` | dokument | RO | ✅ | ✅ |
| `dokument_docx_na_pdf` | dokument | RW | ✅ | — |
| `dokument_podzial_wplywu` | dokument | RW | ✅ | — |
| `dokument_roznica` | dokument | RO | ✅ | ✅ |
| `dokument_rozpoznaj_obraz` | dokument | RO | ✅ | ✅ |
| `dokument_rozpoznaj_pdf` | dokument | RO | ✅ | ✅ |
| `dokument_rozpoznaj_rodzaj` | dokument | RO | ✅ | ✅ |
| `dokument_suma_kontrolna` | dokument | RO | ✅ | ✅ |
| `dokument_tabele_pdf` | dokument | RO | ✅ | ✅ |
| `dokument_tekst_pdf` | dokument | RO | ✅ | ✅ |
| `dokument_zdolnosci` | dokument | RO | ✅ | ✅ |
| `dziennik_korespondencji_wpisz` | dziennik | RW | ✅ | — |
| `graf_dodaj_podgraf` | graf | RW | ✅ | — |
| `graf_najsilniejsza_linia` | graf | RO | ✅ | ✅ |
| `graf_najslabszy_skladnik` | graf | RO | ✅ | ✅ |
| `graf_normy_przecinajace` | graf | RO | ✅ | ✅ |
| `graf_sprzecznosci` | graf | RO | ✅ | ✅ |
| `graf_waliduj` | graf | RO | ✅ | ✅ |
| `kontrola_uruchom` | kontrola | RO | ✅ | — |
| `korelacje_niewiarygodnosc` | korelacje | RO | ✅ | ✅ |
| `koszty_dopuszczalnosc_srodka` | koszty | RO | ✅ | ✅ |
| `koszty_grzywna_karna` | koszty | RO | ✅ | ✅ |
| `koszty_odsetki` | koszty | RO | ✅ | ✅ |
| `koszty_oplata_cywilna` | koszty | RO | ✅ | ✅ |
| `koszty_oplata_egzekucyjna` | koszty | RO | ✅ | ✅ |
| `koszty_wartosc_przedmiotu` | koszty | RO | ✅ | ✅ |
| `koszty_wlasciwosc_miejscowa` | koszty | RO | ✅ | ✅ |
| `koszty_wlasciwosc_rzeczowa` | koszty | RO | ✅ | ✅ |
| `koszty_wpis_sadowoadministracyjny` | koszty | RO | ✅ | ✅ |
| `koszty_zwolnienie` | koszty | RO | ✅ | ✅ |
| `lex_aktualnosc` | lex | RO | ✅ | ✅ |
| `lex_artykul` | lex | RO | ✅ | ✅ |
| `lex_komentarz` | lex | RO | ✅ | ✅ |
| `lex_manifest` | lex | RO | ✅ | ✅ |
| `lex_pakiet` | lex | RO | ✅ | ✅ |
| `lex_prowenancja_orzeczenia` | lex | RO | ✅ | ✅ |
| `lex_stan` | lex | RO | ✅ | ✅ |
| `lex_synchronizacja_diff` | lex | RO | ✅ | ✅ |
| `lex_szukaj` | lex | RO | ✅ | ✅ |
| `lex_wiernosc_cytatu` | lex | RO | ✅ | ✅ |
| `lex_orzecznictwo` | lex | RO | ✅ | ✅ |
| `rejestr_sprawy_dopisz` | rejestr | RW | ✅ | — |
| `rejestr_sprawy_przyrost` | rejestr | RO | ✅ | — |
| `rejestr_sprawy_weryfikuj` | rejestr | RO | ✅ | — |
| `repertorium_wpisz` | repertorium | RW | ✅ | — |
| `sprawy_powiazane` | sprawy | RO | ✅ | ✅ |
| `srodowisko` | srodowisko | RO | ✅ | ✅ |
| `terminy_przedawnienie` | terminy | RO | ✅ | ✅ |
| `terminy_rachunek` | terminy | RO | ✅ | ✅ |
| `terminy_rachunek_rozszerzony` | terminy | RO | ✅ | ✅ |
| `terminy_sposoby_doreczenia` | terminy | RO | ✅ | ✅ |
| `zloz_analize_prawna` | zloz | RW | ✅ | — |
| `zloz_konspekt` | zloz | RW | ✅ | — |
| `zloz_memorandum_sprawy` | zloz | RW | ✅ | — |
| `zloz_odpis_karty_sprawy` | zloz | RW | ✅ | — |
| `zloz_odpis_mapy_sprawy` | zloz | RW | ✅ | — |
| `zloz_opracowania_sprawy` | zloz | RW | ✅ | — |
| `zloz_opracowanie` | zloz | RW | ✅ | — |
| `zloz_pismo_procesowe` | zloz | RW | ✅ | — |
| `zloz_pismo_procesowe_pdf` | zloz | RW | ✅ | — |
| `zloz_zarzadzenie` | zloz | RW | ✅ | — |

