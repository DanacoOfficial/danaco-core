-- Wycofanie importu poczekalni z 2026-09-05 02:49:37
-- (importer wyłącznie dodaje wiersze — kasujemy to, co powyżej progu)
-- Warunek danaco_id ogranicza kasowanie do wierszy TEGO importera:
-- równolegle mógł pisać stary pobieracz z puli 130–170 mln.
BEGIN;
DELETE FROM fts_orzeczenia_tri WHERE rowid IN (SELECT id FROM orzeczenia WHERE id>3166200 AND danaco_id<100000000);
DELETE FROM fts_orzeczenia WHERE rowid IN (SELECT id FROM orzeczenia WHERE id>3166200 AND danaco_id<100000000);
DELETE FROM kolejka_wektorow WHERE chunk_id>37893215;
DELETE FROM chunki WHERE id>37898875;
DELETE FROM orzeczenia WHERE id>3166200 AND danaco_id<100000000;
COMMIT;
