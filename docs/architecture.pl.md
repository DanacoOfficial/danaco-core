# Danaco Core: Przegląd architektury

Schemat pokazuje główne części produktu i kierunek żądań. Pomija hosty, adresy i szczegóły realizacji. Opis części zawiera [wersja angielska](architecture.md).

```mermaid
flowchart LR
    U([Użytkownik])
    C0["LexAI Pro"]
    C1["Mosty"]
    C2["Dokumenty"]
    C3["Asystent"]
    U --> C0
    C0 --> C1
    C0 --> C2
    C0 --> C3
```

Części produktu:

- LexAI Pro
- Mosty
- Dokumenty
- Asystent
