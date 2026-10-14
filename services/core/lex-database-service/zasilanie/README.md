# 60-zasilanie-zrodel — pobieranie i import prawa

Stad baza rosnie. Zrodla: ISAP/ELI (akty), SAOS, Sad Najwyzszy, Trybunal Konstytucyjny.
Biegi ida timerami, glownie w nocy.

- `dane-pobierania/` — poczekalnia pobierania: `eli/`, dostawy, `pobieranie.db`
- `poczekalnia-importu/` — punkty wycofania przed wchlonieciem materialu
- `dzienniki/` — raporty aktualizacji i dzienniki biegow

**Kod importerow nadal lezy w `/srv/danaco/lex`** — rozdzielenie odlozone do osobnego
zlecenia, powod opisany w `20-silnik-wyszukiwania/README.md`.

**Nie uruchamiac przenosin ani prac na bazie w trakcie biegu importu.** Sprawdzenie:
`pgrep -af "importuj_|dograj_|aktualizuj_akty"` — ma nic nie zwrocic.
