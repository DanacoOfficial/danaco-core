<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Jak uzupełniać skille o własne materiały

Odpowiedź na pytanie: „czy mam do dyspozycji tylko jeden plik SKILL.md, czy mogę
dodać więcej plików, a wykonawca (model) je dostanie?"

**Może Pan dodać dowolnie wiele plików.** Nie jest Pan ograniczony do jednego pliku.

## Budowa jednego skilla

```
skills/<nazwa-skilla>/
   SKILL.md            ← WEJŚCIE. Ta nazwa jest obowiązkowa. Wczytywane zawsze,
                          gdy skill jest aktywny. Zawiera: frontmatter
                          (name, description) + instrukcję metodyczną.
   references/         ← Pański dodatkowy materiał. DOWOLNE nazwy plików.
      wzory-zazalen.md
      checklista-braki-formalne.md
      przepisy-kluczowe.md
      przyklady.md
      ...
   assets/             ← pliki nietekstowe (obrazy, wzorcowe .docx).
   scripts/            ← skrypty (w tym projekcie zwykle puste — skille sterują
                          narzędziami serwera, nie własnymi skryptami).
```

## Jak to działa (progresywne ujawnianie)

1. `SKILL.md` jest **krótki**: opisuje metodę i **odsyła** do plików szczegółowych.
2. Model, realizując skill i potrzebując szczegółu, **otwiera** wskazany plik z `references/`.
3. Dzięki temu kontekst pozostaje lekki, a cała Pańska wiedza jest dostępna na żądanie.

## Przykład

W `SKILL.md` (np. `skills/danaco-skarga/SKILL.md`) wystarczy odesłanie:

```markdown
## Materiały pomocnicze
- Wzory zażaleń i skarg: patrz `references/wzory-zazalen.md`.
- Checklista braków formalnych (art. 120 k.p.k.): `references/checklista-braki-formalne.md`.
- Kluczowe przepisy i linie orzecznicze: `references/przepisy-kluczowe.md`.
```

A w `references/wzory-zazalen.md` umieszcza Pan pełną treść wzorów. Model sięgnie
po nią, gdy będzie sporządzał zażalenie w tym skillu.

## Zasady

- Nazwa `SKILL.md` — sztywna (tylko ona jest „drzwiami").
- Nazwy w `references/` — dowolne, opisowe.
- Im więcej konkretnego materiału w `references/`, tym „mądrzejszy" skill — bez
  puchnięcia głównego pliku.
- Materiał wrażliwy (dane spraw) NIE wchodzi tu — to metodyka i wzory ogólne,
  nie akta konkretnych klientów.
