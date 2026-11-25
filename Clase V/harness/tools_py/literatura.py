#!/usr/bin/env python3
"""Herramienta pública: búsqueda BM25 sobre literatura publicada (SQLite FTS5).

Es el RAG mínimo de la Clase I convertido en herramienta del agente, con la
misma idea que qnr_rag en el proyecto curie. La literatura publicada SÍ puede
viajar al modelo; por eso vive dentro del repo, en corpus/, y los datos
propios no.

El corpus son archivos .txt o .md en corpus/ (para PDFs: pdftotext primero).
El índice se reconstruye solo si cambió algún archivo.

Uso:
  python3 literatura.py "pentapeptide repeat gyrase protection" [-k 5]
"""
import argparse
import sqlite3
from pathlib import Path

from comun import HARNESS, error, responder

CORPUS = HARNESS / "corpus"
INDICE = CORPUS / ".indice.db"
TAM_CHUNK = 1200


def archivos() -> list[Path]:
    return sorted(p for p in CORPUS.glob("**/*") if p.suffix in {".txt", ".md"}
                  and p.name != "README.md")


def chunks(texto: str):
    actual = ""
    for parrafo in texto.split("\n\n"):
        if len(actual) + len(parrafo) > TAM_CHUNK and actual:
            yield actual.strip()
            actual = ""
        actual += parrafo + "\n\n"
    if actual.strip():
        yield actual.strip()


def indexar(fuentes: list[Path]) -> None:
    INDICE.unlink(missing_ok=True)
    con = sqlite3.connect(INDICE)
    con.execute("CREATE VIRTUAL TABLE chunks USING fts5(archivo UNINDEXED, texto)")
    for f in fuentes:
        for c in chunks(f.read_text(errors="ignore")):
            con.execute("INSERT INTO chunks VALUES (?, ?)", (str(f.relative_to(CORPUS)), c))
    con.commit()
    con.close()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("consulta")
    p.add_argument("-k", type=int, default=5)
    a = p.parse_args()

    fuentes = archivos()
    if not fuentes:
        error("El corpus está vacío: copiá textos publicados (.txt/.md) en corpus/.")
    if not INDICE.exists() or max(f.stat().st_mtime for f in fuentes) > INDICE.stat().st_mtime:
        indexar(fuentes)

    terminos = [t.replace('"', '""') for t in a.consulta.split() if t]
    fts = " OR ".join(f'"{t}"' for t in terminos)
    con = sqlite3.connect(INDICE)
    filas = con.execute(
        "SELECT archivo, texto, bm25(chunks) FROM chunks WHERE chunks MATCH ? "
        "ORDER BY bm25(chunks) LIMIT ?", (fts, min(a.k, 10))).fetchall()
    salida = {
        "consulta": a.consulta,
        "resultados": [{"archivo": f, "score": round(s, 2), "fragmento": t[:800]}
                       for f, t, s in filas],
    }
    responder("literatura", vars(a), salida)


if __name__ == "__main__":
    main()
