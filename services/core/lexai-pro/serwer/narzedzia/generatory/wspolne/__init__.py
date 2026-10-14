"""
Wspolna warstwa generatorow — sklad PDF na szablonie firmowym.

Skupia:
  odpowiedz            — wspolny kontrakt wyjscia narzedzi (odpowiedz) i wyjatki domenowe,
  oznaczenia_firmowe — wczytanie tresci firmowych naglowka/stopki z szablonow,
  podstawy_docx      — niskopoziomowe prymitywy skladu docx (ramki, cieniowanie, pola),
  sklad_pdf          — sklad DOCX->PDF z lagodna degradacja,
  dokument           — budowa dokumentu na szablonie firmowym i wysokopoziomowe
                       generatory (zarzadzenie, odpis Karty Sprawy, odpis Mapy
                       Sprawy, Analiza Prawna, Memorandum Sprawy, opracowanie,
                       konspekt) oraz sklad pakietu opracowan sprawy.
"""
from __future__ import annotations
