<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# Danaco — Przewodnik Marki i Systemu Projektowego

Wersja 1.0.0 · jedna warstwa wizualna dla **Danaco Hub**, **Danaco Mail**
oraz przyszłej aplikacji mobilnej.

Charakter marki: **granat + złoto**, elegancja „kancelaryjno-nowoczesna" —
powaga kancelarii prawnej połączona z klarownością współczesnego oprogramowania.

Pliki systemu:

| Plik | Rola |
|------|------|
| `tokens.css` | Zmienne CSS (`--dn-*`) — motyw jasny i ciemny. Źródło prawdy dla webu. |
| `tokens.json` | Te same wartości maszynowo — dla JS oraz aplikacji mobilnej. |
| `components.css` | Biblioteka komponentów (prefiks klas `.dn-`). Wymaga `tokens.css`. |
| `demo.html` | Żywa prezentacja wszystkich komponentów z przełącznikiem motywu. |
| `ikony/` | Ujednolicony zestaw ikon SVG + `indeks.html` (galeria z wyszukiwarką). |

---

## 1. Kolory

### 1.1 Kolory marki

**Granat** to kolor dominujący (paski, wypełnienia główne, tła trybu ciemnego).
**Złoto** to akcent sygnaturowy — używany oszczędnie: CTA, aktywne stany,
podkreślenia, godło. Złoto nigdy nie wypełnia dużych powierzchni.

| Rola | Token | Jasny | Ciemny |
|------|-------|-------|--------|
| Granat marka | `--dn-granat-marka` | `#1A2A4A` | — |
| Granat (akcent/powierzchnia) | `--dn-granat-500` / `-700` | `#26395C` | `#16223C` |
| Złoto bazowe | `--dn-zloto-500` | `#C9A24B` | `#C9A24B` |
| Złoto na ciemnym | `--dn-zloto-400` | — | `#D9B968` |
| Złoto jako tekst | `--dn-zloto-700` / `-300` | `#8A6D2E` | `#E6C67A` |

Pełne skale: granat `900→100` + `marka`, złoto `700→100` + `ghost`,
szarości `0→900`. Zob. `tokens.css` / `tokens.json`.

### 1.2 Kolory semantyczne

Każdy status ma trzy warianty: **-txt** (tekst na jasnym tle),
**baza** (wypełnienie/kropka), **-dk** (na ciemnym tle).

| Status | tekst (jasny) | baza | ciemny |
|--------|---------------|------|--------|
| Sukces | `#1F7A50` | `#2E9E6A` | `#4CAF7D` |
| Ostrzeżenie | `#8A6212` | `#C68A1E` | `#E0A63C` |
| Błąd | `#B23A34` | `#C0453F` | `#E06A66` |
| Informacja | `#2E5C94` | `#3B6FB0` | `#5B9BD8` |

W komponentach używaj tokenów semantycznych (`--dn-sukces-fg/bg/br` itd.),
nie wartości surowych — dzięki temu motyw ciemny przełącza się automatycznie.

### 1.3 Zasada użycia

- **Tło → tekst** zawsze przez pary semantyczne (`--dn-tlo` + `--dn-tekst`).
- **Nie** koduj kolorów na sztywno w komponentach — wyłącznie tokeny.
- Złoto jako **tekst** na jasnym tle: używaj `--dn-akcent-txt` (`#8A6D2E`),
  nie `--dn-zloto-500` — bazowe złoto ma na bieli za niski kontrast dla drobnego tekstu.

---

## 2. Typografia

| Rola | Rodzina | Token |
|------|---------|-------|
| Nagłówki (akcent kancelaryjny) | Cormorant Garamond (serif) | `--dn-ff-naglowek` |
| Interfejs / treść | Inter (fallback Segoe UI, system-ui) | `--dn-ff-bazowa` |
| Dane techniczne / kod | JetBrains Mono | `--dn-ff-mono` |

Skala rozmiarów (px): `11 · 12 · 14(base) · 15 · 17 · 21 · 26 · 34 · 44`.
Grubości: `400 / 500 / 600 / 700 / 800`. Interlinie: `1.25 / 1.5 / 1.65`.

Zasady:
- Serif **wyłącznie** dla nagłówków, tytułów kart/modali, godła. Nigdy dla treści ciągłej.
- Etykiety wersalikowe: `font-size: 11px`, `letter-spacing: 0.12em`, `text-transform: uppercase`.
- Tekst podstawowy interfejsu: 14 px, interlinia 1.5.

---

## 3. Odstępy, promienie, cienie, ruch

- **Odstępy** — skala 4 px: `4 · 8 · 12 · 16 · 20 · 24 · 32 · 40 · 48 · 64` (`--dn-od-1…16`).
  Stosuj wielokrotności; nie wprowadzaj wartości spoza skali.
- **Promienie**: `xs 4 · sm 8 · md 10 · lg 14 · xl 20 · pill 999`.
  Przyciski/pola = `sm`, karty/modale = `md`/`lg`, plakietki = `pill`.
- **Cienie**: `--dn-cien-1…3`, `-lg`, `-zloto`. W trybie ciemnym cienie są głębsze
  (przełączane automatycznie). Cień złoty rezerwuj dla akcentów CTA / hover kart.
- **Ruch**: krzywa `--dn-ease` (`cubic-bezier(0.4,0,0.2,1)`), czasy `0.12 / 0.18 / 0.24 s`.
  System respektuje `prefers-reduced-motion` (wyłączenie animacji).

---

## 4. Stany interakcji

| Stan | Reguła |
|------|--------|
| Hover | subtelna zmiana tła (`--dn-hover`) lub uniesienie `translateY(-1/-2px)`. |
| Active | `translateY(1px)` (wciśnięcie). |
| Focus | **pierścień złoty** `2px` + offset `2px` (`:focus-visible`), obowiązkowy dla klawiatury. |
| Disabled | `opacity: 0.5`, `cursor: not-allowed`, bez efektów hover. |
| Zaznaczenie/aktywne | akcent złoty: podkreślenie zakładki, obrys, tło `--dn-akcent-tlo`. |

Fokus jest zdefiniowany globalnie w `components.css` (`.dn :focus-visible`) —
nie usuwaj obrysu fokusa bez zapewnienia równoważnego wskaźnika.

---

## 5. Dostępność (WCAG 2.1 AA)

Wszystkie kluczowe pary tekst/tło zostały wyliczone (kontrast = (L1+0.05)/(L2+0.05),
gdzie L to względna luminancja sRGB). Próg AA: **≥ 4.5:1** dla tekstu normalnego,
**≥ 3:1** dla tekstu dużego (≥ 18.66 px/700 lub ≥ 24 px) oraz elementów graficznych.

### Motyw JASNY

| Para | Kontrast | Wynik |
|------|----------|-------|
| tekst `#141824` / tło `#F7F8FA` | 16.66 | AA |
| tekst `#141824` / powierzchnia `#FFFFFF` | 17.71 | AA |
| tekst-2 `#4C566B` / tło | 6.93 | AA |
| tekst-3 `#6E7A93` / tło | 4.06 | AA (tylko duży/drugorzędny) |
| złoto-tekst `#8A6D2E` / tło | 4.59 | AA |
| złoto-tekst `#8A6D2E` / powierzchnia | 4.88 | AA |
| link granat `#26395C` / tło | 10.85 | AA |
| sukces `#1F7A50` / tło | 4.99 | AA |
| błąd `#B23A34` / tło | 5.57 | AA |
| ostrzeżenie `#8A6212` / tło | 5.15 | AA |
| info `#2E5C94` / tło | 6.43 | AA |
| biel / przycisk granat `#1A2A4A` | 14.25 | AA |
| granat `#1A2233` / przycisk złoty `#C9A24B` | 6.63 | AA |
| biel / sukces `#1F7A50` | 5.31 | AA |
| biel / błąd `#B23A34` | 5.92 | AA |

### Motyw CIEMNY

| Para | Kontrast | Wynik |
|------|----------|-------|
| tekst `#E8EDF7` / tło `#0B1120` | 16.04 | AA |
| tekst `#E8EDF7` / powierzchnia `#16223C` | 13.47 | AA |
| tekst-2 `#9AA6BF` / tło | 7.69 | AA |
| tekst-3 `#6B7E9C` / tło | 4.56 | AA |
| złoto `#D9B968` / tło | 9.94 | AA |
| złoto `#D9B968` / powierzchnia | 8.35 | AA |
| złoto-jasne `#E6C67A` / powierzchnia | 9.58 | AA |
| sukces `#4CAF7D` / tło | 6.94 | AA |
| błąd `#E06A66` / tło | 5.76 | AA |
| ostrzeżenie `#E0A63C` / tło | 8.69 | AA |
| info `#5B9BD8` / tło | 6.39 | AA |
| granat `#12161F` / przycisk złoty `#C9A24B` | 7.54 | AA |

**Uwaga o `tekst-3`:** na jasnym tle kontrast wynosi 4.06:1 — poniżej progu AA
dla drobnego tekstu. Token przeznaczony jest **wyłącznie** dla tekstu dużego
(≥ 18.66 px/700) albo drugorzędnego, nienoszącego treści (metadane, timestampy).
Do treści czytelnej używaj `--dn-tekst-2` lub `--dn-tekst`.

Dodatkowo:
- fokus klawiaturowy zawsze widoczny (pierścień złoty),
- statusy nigdy nie polegają wyłącznie na kolorze — łączymy je z ikoną/etykietą
  (np. plakietka z kropką i tekstem),
- `color-scheme` ustawiane per motyw (poprawne natywne kontrolki).

Weryfikacja liczb: skrypt luminancji sRGB; przelicz ponownie po każdej zmianie
wartości prymitywnych w `tokens.css`.

---

## 6. Podłączenie do produktów (migracja)

> Instrukcja opisowa — **nie wykonuj jej teraz**. Migracja jest przyrostowa:
> nowe/zmieniane widoki najpierw, istniejące — stopniowo.

### 6.1 Zasada ogólna

1. Dołącz `tokens.css` **przed** arkuszem produktu (globalne `--dn-*`).
2. Zdefiniuj mostek: istniejące zmienne produktu ustaw na tokeny Danaco,
   zamiast podmieniać setki reguł naraz.
3. Nowe komponenty pisz od razu na klasach `.dn-*` z `components.css`.
4. Motyw steruj atrybutem `data-theme="light|dark"` na `<html>`.

### 6.2 Danaco Hub (`eadmin.html`, `DanacoHub.redesign.html`)

Hub jest dziś jasny (taupe-gold + zieleń leśna). Mostek w `:root`:

```css
/* po <link rel="stylesheet" href="tokens.css"> */
:root{
  --gold: var(--dn-zloto-500);      --gold-dark: var(--dn-zloto-700);
  --gold-ghost: var(--dn-akcent-tlo); --gold-light: var(--dn-zloto-300);
  --bg: var(--dn-tlo);   --surface: var(--dn-powierzchnia-2); --card: var(--dn-panel);
  --border: var(--dn-obrys); --text: var(--dn-tekst); --text-2: var(--dn-tekst-2);
  --text-3: var(--dn-tekst-3); --text-4: var(--dn-tekst-3);
  --red: var(--dn-blad-fg); --green: var(--dn-sukces-fg); --amber: var(--dn-ostrz-fg);
  /* zieleń „forest" mapujemy na granat marki — ujednolicenie akcentu */
  --forest: var(--dn-marka); --forest-2: var(--dn-marka-hover);
  --sh-1: var(--dn-cien-1); --sh-2: var(--dn-cien-2); --sh-3: var(--dn-cien-3);
}
```

Efekt: Hub zyskuje spójny granat/złoto bez przepisywania reguł. Docelowo zamień
lokalne przyciski `.ea-btn` na `.dn-btn--zloty`/`--glowny`.

### 6.3 Danaco Mail (`web/src/styles.css`, `dm-shell.css`)

Mail ma dziś dwie rozbieżne palety (forest+gold oraz navy+cyan). Ujednolić na
granat/złoto — **cyjan wycofujemy** jako kolor marki (może zostać co najwyżej
jako `--dn-info`). Mostek w `styles.css`:

```css
:root{
  --navy: var(--dn-marka); --navy-3: var(--dn-granat-400);
  --gold: var(--dn-zloto-500); --gold-d: var(--dn-zloto-700);
  --cyan: var(--dn-info); --cyan-d: var(--dn-info-txt);   /* akcent → wyłącznie „info" */
  --bg: var(--dn-tlo); --surface: var(--dn-powierzchnia); --card: var(--dn-panel);
  --line: var(--dn-obrys); --tx: var(--dn-tekst); --tx2: var(--dn-tekst-2); --tx3: var(--dn-tekst-3);
  --forest: var(--dn-marka); --forest-2: var(--dn-marka-hover);
}
.dm[data-theme=dark]{ /* usuń lokalne nadpisania — dziedzicz z [data-theme=dark] tokenów */ }
```

Tryb ciemny Mail przełączaj tym samym `data-theme="dark"` co reszta systemu.

### 6.4 Aplikacja mobilna

Wczytaj `tokens.json`. Zmapuj:
- kolory `semantyczne.jasny` / `semantyczne.ciemny` → motywy aplikacji,
- `typografia`, `promienie`, `odstepy` → skalę systemu UI,
- ikony z `ikony/` (SVG) → zasób wektorowy (single-color, `currentColor`).

Struktura JSON jest stabilna — traktuj ją jako kontrakt (semver w polu `wersja`).

---

## 7. Ikonografia

Zestaw w `ikony/`: siatka **24×24**, obrys **1,7 px**, `fill="none"`,
`stroke="currentColor"`, zaokrąglone końce/łączenia. Kolor dziedziczony z tekstu —
ikona przyjmuje kolor kontekstu (np. `--dn-akcent-txt`). Rozmiary renderu: 16/18/24 px.

Galeria ikon z wyszukiwarką i przełącznikiem motywu: `ikony/indeks.html`.

Dodając ikonę, zachowaj te same atrybuty i siatkę — spójność kreski jest
elementem tożsamości marki.
