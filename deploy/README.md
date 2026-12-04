<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# danaco-core/repository/deploy — przepis wydania dla `danaco-managed-deploy --project`

## Cel
Katalog `deploy/` monorepo `danaco-core`: przepis wydania dla `danaco-managed-deploy --project` (`release.conf`, `steps/`, `systemd/`) i konfiguracja wdrożeń.

## Kto korzysta
`danaco-managed-deploy` (silnik `danaco-project-release`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis | Danaco Agent (G3) | tak |
| `release.conf` | ustawienia wydania czytane przez `danaco-managed-deploy --project` | sesje rozwoju | tak |
| `steps/` | kroki wydania (`build`, `activate`, `check`, `preview` i własne) wykonywane przez silnik wydań | sesje rozwoju | tak |
| `systemd/` | źródła jednostek systemd projektu (na serwerze pochodne z nagłówkiem „wygenerowane z …”) | sesje rozwoju | tak |

## Sprzątanie
Zawartość zarządzana przez git; zmiany przez commit w repozytorium projektu. Pozycję spoza wykazu dopisuje ten, kto ją zakłada.
