<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Plan do pierwszego uruchomienia analizy

Plan wykonawczy prowadzony automatycznie aż do bramy „można odpalać".
Legenda: ✅ zrobione · ⏳ w toku · ⬜ do zrobienia · 👤 krok Prowadzącego.

## Brama akceptacji
Powiem „można odpalać", gdy łącznie: (1) plugin łączy się z serwerem i widzi
wszystkie narzędzia; (2) serwer ma LEX + `Repozytorium-akt` z kontraktem folderów;
(3) generator pisma zgodny z szablonem Prowadzącego; (4) łańcuch narzędzi przechodzi
end-to-end na sprawie próbnej: znajdź sprawę → czytaj 5 folderów → LEX → wygeneruj
opracowanie i pismo → zapisz do rejestru.

## Faza 0 — silniki
- ✅ Kontrakt folderów w silniku (akta/pisma/opracowania/lex/rejestr), 68 narzędzi, wdrożony na VPS.
- ⏳ Generator pisma — kolejna runda poprawek redakcyjnych (czcionki wg szablonu:
  Heading 1 Garamond, Heading 2 i proza Cambria; strona przeciwna WIELKIE+bold;
  wcięcie treści w petitum i uzasadnieniu; wydział mniejszy).
- ✅ Generatory opracowań (8 narzędzi zloz_*) — gotowe, składają z logo; do wizualnego sprawdzenia w Fazie 3.

## Faza 1 — scalenie i weryfikacja (automatycznie)
- ✅ Kontrakt folderów: commit + wdrożenie na VPS (usługa active, 68 narzędzi, health 200).
- ⏳ Pismo: po każdej rundzie agenta — render PDF + kontrola wzrokowa każdego punktu, potem commit + wdrożenie.

## Faza 2 — spięcie end-to-end (automatycznie, po zamknięciu pisma)
- ⬜ `.mcp.json` HTTP do VPS aktywny, plik uporządkowany.
- ⬜ Realny łańcuch przez HTTPS: initialize + tools/list + realne lex_szukaj + akta_zaloz.
- ⬜ Test robustności: jasny błąd, gdy magazyn/sprawa niedostępne.

## Faza 3 — test akceptacyjny na sprawie PRÓBNEJ (automatycznie, dane fikcyjne)
- ⬜ Fikcyjna sprawa w `Repozytorium-akt` (5 folderów) + fikcyjny dokument w akta/.
- ⬜ Łańcuch: akta_zaloz → akta_inwentarz (5 folderów) → lex_szukaj → zloz_opracowanie→opracowania/ (sprawdzenie logo) → zloz_pismo→pisma/ → rejestr_sprawy_dopisz→rejestr/.
- ⬜ Potwierdzenie: czyta wszystkie foldery, zapisuje wg ról, rejestr aktualny, LEX odpowiada.

## Faza 4 — BRAMA (krok Prowadzącego)
- 👤 Ustawić `DANACO_MCP_TOKEN` (wartość i komenda zostaną podane). Wtedy: Claude / Danaco Hub widzi narzędzia i odpala analizę realnej sprawy.

## Faza 5 — później, z Prowadzącym: zapełnienie 41 spraw
- 👤 Decyzje: strona przeciwna (wyciąg z metadanych), co ze starymi artefaktami.
- ⬜ Kopiowanie 41 spraw do `Repozytorium-akt` w układzie 5 folderów. Nie blokuje uruchomienia (wystarczy jedna sprawa z dokumentami w akta/).

## Co przygotowuje Prowadzący (równolegle, nie blokuje uruchomienia)
- Kompletność prozy w `SKILL.md` (najcieńszy: danaco-ugoda). Materiały dodatkowe: patrz `docs/jak-uzupelniac-skille.md`.
- Wartości brandingu w `szablony/firmowe/oznaczenia.json` (tekst nagłówka/stopki, kolory). Logo już jest.
- Potwierdzenie, że `docs/architektura/danaco-architektura-merytoryczna.md` to obowiązująca wersja kanonu.
