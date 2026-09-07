# 50-mosty-dla-klientow — wejscia dla programow zewnetrznych

Kazdy podkatalog to osobne wejscie do bazy prawa dla innego odbiorcy.
Zaden z nich nie czyta bazy sam — wszystkie pytaja `30-api-wyszukiwania`.

- `most-pan-paragraf/` — 127.0.0.1:8012, asystent prawny
- `most-ekancelaria/` — 10.66.0.2:8013, silnik e-kancelarii (baza prawa, **bez akt klientow**)
- `most-witryna-lex/` — 10.66.0.2:8014, wyszukiwarka danaco-lex.pl
- `serwer-repozytorium-prawa/` — 10.66.0.2:8015, odpowiedzi JSON dla witryny
- `serwer-lexai-pro/` — 10.66.0.2:8765, dzis bez ruchu, kandydat do wygaszenia
- `wspolne/` — tresc polecenia systemowego, umiejetnosci, token dostepu
