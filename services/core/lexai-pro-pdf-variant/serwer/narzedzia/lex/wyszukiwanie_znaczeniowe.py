# -*- coding: utf-8 -*-
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""
DANACO LEX — wymiar znaczeniowy (LSA: TF-IDF + SVD, offline)
============================================================

Zapytania ZNACZENIOWE ponad morfologią: łączy dokumenty o zbliżonym sensie nawet
przy innych słowach (np. „zamiar bezpośredni" ~ „działanie w celu osiągnięcia
korzyści"). W całości OFFLINE i DETERMINISTYCZNE — bez sieci, bez modeli zdalnych:
  - tokenizacja na RDZENIE (morfologia.stem_pl) → łączy formy fleksyjne,
  - TF-IDF (wagi term-dokument),
  - randomized truncated SVD (Halko) na czystym numpy → przestrzeń latentna LSA,
  - wektory dokumentów i model rzutowania zapytań zapisane w lex.db.

To NIE są neuronowe zanurzenia — to klasyczna semantyka latentna. Wektory liczone
RAZ przy budowie kolekcji; zapytanie rzutowane tym samym modelem → cosinus → top-k.
Wynik zawsze rozwiązuje się do realnego źródła (id rekordu), więc ślad zapytań
pozostaje wierny (żadne trafienie nie jest wymyślone).

Użycie:
  python wyszukiwanie_znaczeniowe.py --db lex.db            # zbuduj wektory do lex.db
  python wyszukiwanie_znaczeniowe.py --db lex.db --szukaj "wprowadzenie w błąd kontrahenta"
"""
from __future__ import annotations

import argparse
import io
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
try:                                             # import pakietowy (serwer)
    from .morfologia import stem_pl, _RE_TOKEN
except ImportError:                              # uruchomienie jako skrypt
    from morfologia import stem_pl, _RE_TOKEN    # type: ignore

# ── parametry LSA ──
K_WYMIARY = 200          # wymiarów przestrzeni latentnej
MAX_VOCAB = 30000        # górny limit słownika (najczęstsze rdzenie)
MIN_DF = 2               # rdzeń musi wystąpić w ≥2 dokumentach
SEED = 42                # determinizm randomized SVD
STOPWORDS = {
    "oraz", "albo", "lub", "jako", "przez", "który", "która", "które", "tego",
    "tym", "tej", "tych", "być", "jest", "nie", "się", "dla", "przy", "pod",
    "nad", "ten", "tak", "też", "czy", "gdy", "lecz", "ale", "ani", "art",
}

# typy dokumentów objęte wymiarem znaczeniowym (cel: tekst pojęciowy)
ZRODLA = [
    ("orzeczenie", "SELECT id, teza FROM orzeczenia WHERE teza IS NOT NULL AND teza!=''"),
    ("komentarz", "SELECT id, tresc FROM komentarze WHERE tresc IS NOT NULL AND tresc!=''"),
    ("linia", "SELECT id, tresc FROM linie WHERE tresc IS NOT NULL AND tresc!=''"),
    ("artykul", "SELECT id, tekst FROM artykuly WHERE tekst IS NOT NULL AND tekst!=''"),
]


def tokenizuj(tekst: str) -> list[str]:
    out = []
    for t in _RE_TOKEN.findall(tekst.lower()):
        if len(t) < 3 or t.isdigit() or t in STOPWORDS:
            continue
        out.append(stem_pl(t))
    return out


def _npy_bytes(arr: np.ndarray) -> bytes:
    buf = io.BytesIO()
    np.save(buf, arr, allow_pickle=False)
    return buf.getvalue()


def _bytes_npy(b: bytes) -> np.ndarray:
    return np.load(io.BytesIO(b), allow_pickle=False)


def buduj(db: Path) -> dict:
    con = sqlite3.connect(db)
    try:                                              # połączenie zamknięte także na wyjątku
        return _buduj(con)
    finally:
        con.close()


def _zapisz_pusta_semantyke(cur) -> None:
    """Tworzy puste tabele wymiaru znaczeniowego + minimalny model (pusty słownik),
    aby zapytania znaczeniowe zwracały [] zamiast trafiać na w brak tabeli."""
    cur.executescript("""
        DROP TABLE IF EXISTS semantyka_model;
        DROP TABLE IF EXISTS semantyka_wektory;
        CREATE TABLE semantyka_model (klucz TEXT PRIMARY KEY, dane BLOB);
        CREATE TABLE semantyka_wektory (typ TEXT, ref_id INTEGER, vec BLOB);
        CREATE INDEX idx_sw ON semantyka_wektory(typ, ref_id);
    """)
    cur.execute("INSERT INTO semantyka_model VALUES('vocab',?)",
                (json.dumps({}, ensure_ascii=False).encode("utf-8"),))
    cur.execute("INSERT INTO semantyka_model VALUES('meta',?)",
                (json.dumps({"k": 0, "V": 0, "n_dok": 0,
                             "wymiar_znaczeniowy": "odstapiony"}).encode("utf-8"),))


def _buduj(con: sqlite3.Connection) -> dict:
    cur = con.cursor()

    # 1. wczytaj dokumenty
    typy, idy, tokeny_dok = [], [], []
    for typ, sql in ZRODLA:
        for rid, tekst in cur.execute(sql):
            tok = tokenizuj(tekst)
            if not tok:
                continue
            typy.append(typ); idy.append(rid); tokeny_dok.append(tok)
    n_dok = len(tokeny_dok)

    # Korpus zbyt mały na sensowną przestrzeń latentną (SVD na 0/1 dokumencie daje
    # wektory bez znaczenia) — buduj puste tabele i jawnie odstąp od wymiaru.
    if n_dok < 2:
        _zapisz_pusta_semantyke(cur)
        con.commit()
        return {"dokumentow": n_dok, "slownik": 0, "wymiary": 0,
                "wymiar_znaczeniowy": "odstapiony — korpus zbyt maly"}

    # 2. słownik (df-filtr + limit)
    df = {}
    for tok in tokeny_dok:
        for w in set(tok):
            df[w] = df.get(w, 0) + 1
    kandydaci = [(w, c) for w, c in df.items() if c >= MIN_DF]
    kandydaci.sort(key=lambda x: (-x[1], x[0]))
    kandydaci = kandydaci[:MAX_VOCAB]
    vocab = {w: i for i, (w, _) in enumerate(kandydaci)}
    V = len(vocab)
    idf = np.zeros(V, dtype=np.float64)
    for w, i in vocab.items():
        idf[i] = np.log((1 + n_dok) / (1 + df[w])) + 1.0

    # 3. rzadka macierz TF-IDF jako listy (per dokument: indeksy + wagi, L2-norm)
    dok_idx, dok_wag = [], []
    for tok in tokeny_dok:
        tf = {}
        for w in tok:
            j = vocab.get(w)
            if j is not None:
                tf[j] = tf.get(j, 0) + 1
        if not tf:
            dok_idx.append(np.empty(0, np.int32)); dok_wag.append(np.empty(0, np.float64)); continue
        idxs = np.fromiter(tf.keys(), dtype=np.int32)
        vals = np.fromiter((tf[j] for j in idxs), dtype=np.float64)
        vals = (1.0 + np.log(vals)) * idf[idxs]      # tf-idf (log-tf)
        nrm = np.linalg.norm(vals)
        if nrm > 0:
            vals /= nrm
        dok_idx.append(idxs); dok_wag.append(vals)

    # 4. randomized SVD na A (V × n_dok), mnożenie przez pętlę po dokumentach
    rng = np.random.default_rng(SEED)
    k = min(K_WYMIARY, max(2, min(V, n_dok) - 1))
    p = 16                                            # oversampling
    Omega = rng.standard_normal((n_dok, k + p))

    def A_matmul(M):                                  # A @ M  (V × cols)
        Y = np.zeros((V, M.shape[1]), dtype=np.float64)
        for j in range(n_dok):
            ix = dok_idx[j]
            if ix.size:
                Y[ix] += np.outer(dok_wag[j], M[j])
        return Y

    def AT_matmul(M):                                 # A.T @ M  (n_dok × cols)
        out = np.zeros((n_dok, M.shape[1]), dtype=np.float64)
        for j in range(n_dok):
            ix = dok_idx[j]
            if ix.size:
                out[j] = dok_wag[j] @ M[ix]
        return out

    Y = A_matmul(Omega)                               # V × (k+p)
    for _ in range(2):                                # power iterations (stabilizacja)
        Q, _ = np.linalg.qr(Y)
        Z = AT_matmul(Q)
        Y = A_matmul(Z)
    Q, _ = np.linalg.qr(Y)                            # V × (k+p) ortonormalne
    B = AT_matmul(Q).T                                # (k+p) × n_dok
    Ub, S, Vt = np.linalg.svd(B, full_matrices=False)
    U = Q @ Ub[:, :k]                                 # V × k  — model rzutowania zapytań
    dok_vec = (Vt[:k].T)                              # n_dok × k — wektory dokumentów
    nrm = np.linalg.norm(dok_vec, axis=1, keepdims=True)
    dok_vec = (dok_vec / np.where(nrm == 0, 1, nrm)).astype(np.float32)
    U = U.astype(np.float32)

    # 5. zapis do lex.db
    cur.executescript("""
        DROP TABLE IF EXISTS semantyka_model;
        DROP TABLE IF EXISTS semantyka_wektory;
        CREATE TABLE semantyka_model (klucz TEXT PRIMARY KEY, dane BLOB);
        CREATE TABLE semantyka_wektory (typ TEXT, ref_id INTEGER, vec BLOB);
        CREATE INDEX idx_sw ON semantyka_wektory(typ, ref_id);
    """)
    cur.execute("INSERT INTO semantyka_model VALUES('vocab',?)",
                (json.dumps(vocab, ensure_ascii=False).encode("utf-8"),))
    cur.execute("INSERT INTO semantyka_model VALUES('idf',?)", (_npy_bytes(idf.astype(np.float32)),))
    cur.execute("INSERT INTO semantyka_model VALUES('U',?)", (_npy_bytes(U),))
    cur.execute("INSERT INTO semantyka_model VALUES('meta',?)",
                (json.dumps({"k": int(k), "V": int(V), "n_dok": int(n_dok)}).encode("utf-8"),))
    cur.executemany("INSERT INTO semantyka_wektory VALUES(?,?,?)",
                    [(typy[j], idy[j], dok_vec[j].tobytes()) for j in range(n_dok)])
    con.commit()
    con.execute("VACUUM")
    return {"dokumentow": n_dok, "slownik": V, "wymiary": int(k)}


# ── strona zapytań (używana też przez nawigator) ──
def wektor_zapytania(con: sqlite3.Connection, fraza: str) -> np.ndarray | None:
    vocab = json.loads(con.execute("SELECT dane FROM semantyka_model WHERE klucz='vocab'").fetchone()[0])
    idf = _bytes_npy(con.execute("SELECT dane FROM semantyka_model WHERE klucz='idf'").fetchone()[0])
    U = _bytes_npy(con.execute("SELECT dane FROM semantyka_model WHERE klucz='U'").fetchone()[0])
    tf = {}
    for w in tokenizuj(fraza):
        j = vocab.get(w)
        if j is not None:
            tf[j] = tf.get(j, 0) + 1
    if not tf:
        return None
    q = np.zeros(len(vocab), dtype=np.float32)
    for j, c in tf.items():
        q[j] = (1.0 + np.log(c)) * idf[j]
    qr = q @ U                                        # rzut do przestrzeni latentnej
    nrm = np.linalg.norm(qr)
    return qr / nrm if nrm > 0 else None


def szukaj(con: sqlite3.Connection, fraza: str, limit: int = 10, typ: str | None = None):
    qv = wektor_zapytania(con, fraza)
    if qv is None:
        return []
    sql = "SELECT typ, ref_id, vec FROM semantyka_wektory" + (" WHERE typ=?" if typ else "")
    rows = con.execute(sql, (typ,) if typ else ()).fetchall()
    if not rows:                                       # pusty zbiór wektorów —
        return []                                      # reshape(0, -1) rzuciłby ValueError
    M = np.frombuffer(b"".join(r[2] for r in rows), dtype=np.float32).reshape(len(rows), -1)
    sim = M @ qv
    top = np.argsort(-sim)[:limit]
    return [(rows[i][0], rows[i][1], float(sim[i])) for i in top]


def main() -> None:
    ap = argparse.ArgumentParser(description="DANACO LEX — wymiar znaczeniowy (LSA)")
    ap.add_argument("--db", required=True)
    ap.add_argument("--szukaj", help="zapytanie znaczeniowe (tryb testu)")
    ap.add_argument("--typ", help="ogranicz do typu: orzeczenie/komentarz/linia/artykul")
    a = ap.parse_args()
    if a.szukaj:
        con = sqlite3.connect(a.db)
        try:
            for typ, rid, sim in szukaj(con, a.szukaj, 10, a.typ):
                print(f"  {sim:.3f}  {typ:11s} id={rid}")
        finally:
            con.close()
    else:
        print(f"Budowa wektorow LSA w: {a.db}")
        info = buduj(Path(a.db))
        for kk, vv in info.items():
            print(f"  {kk:16s}: {vv}")


if __name__ == "__main__":
    main()
