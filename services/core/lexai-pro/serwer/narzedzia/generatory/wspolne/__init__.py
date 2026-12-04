# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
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
