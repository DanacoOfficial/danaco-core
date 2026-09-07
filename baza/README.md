# 10-baza-prawa — dane, nie kod

Tu lezy baza prawa `lex.db` (okolo 102 GB orzeczen, aktow i komentarzy) wraz
z indeksem wektorowym i modelem liczacym wektory. **W tym drzewie nic sie nie uruchamia.**

- `baza/` — `lex.db` oraz pliki towarzyszace `-wal` i `-shm`
- `indeks-wektorowy/` — `orzeczenia.ivfpq.faiss`, `magazyn_maly.npz`
- `modele-osadzen/` — model `e5-small-int8`, ktorym licza sie wektory

**Kto czyta.** Usluga `danaco-lex-api` (port 8761), a przez nia wszystko pozostale:
witryna, mosty dla klientow, e-kancelaria z danaco-web.
**Kto pisze.** Wylacznie zasilanie zrodel (drzewo `60-`) w nocy oraz budowa wektorow.

**Nie ruszac niczego przy dzialajacych uslugach.** Skopiowanie albo przeniesienie `lex.db`
bez ich zatrzymania da kopie uszkodzona. Jedyna kopia bezpieczenstwa lezy na dysku drugim,
w `10-kopia-bazy-lex`.
