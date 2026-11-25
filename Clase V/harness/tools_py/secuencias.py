#!/usr/bin/env python3
"""Herramienta sellada: analiza secuencias proteicas SIN devolver la secuencia.

Lee $DATOS_SELLADOS/muestras.fasta (fuera del repo) y responde con métricas.
El modelo nunca ve los residuos: ve longitudes, composición, identidad y
mutaciones puntuales respecto de la referencia.

Ojo con `motivo`: una herramienta que acepta una regex es un ORÁCULO. Con
suficientes consultas ("¿hay una A en la posición 1? ¿y una C?") se puede
reconstruir la secuencia. Por eso devuelve solo conteos, limita el largo del
patrón y queda todo registrado en la auditoría.

Uso:
  python3 secuencias.py listar
  python3 secuencias.py resumen --muestra AISL-03
  python3 secuencias.py mutaciones --muestra AISL-03
  python3 secuencias.py motivo --patron "[ASTCV][DN][LF][STRK][GN]"
"""
import argparse
import re

from comun import datos_sellados, error, responder

HIDROFOBICOS = set("AVILMFWC")
# Masas promedio de residuo (Da); se suma una molécula de agua por cadena.
MASA = {
    "A": 71.08, "R": 156.19, "N": 114.10, "D": 115.09, "C": 103.14,
    "E": 129.12, "Q": 128.13, "G": 57.05, "H": 137.14, "I": 113.16,
    "L": 113.16, "K": 128.17, "M": 131.19, "F": 147.18, "P": 97.12,
    "S": 87.08, "T": 101.10, "W": 186.21, "Y": 163.18, "V": 99.13,
}
MAX_PATRON = 30


def leer_fasta(path) -> dict[str, str]:
    seqs, actual = {}, None
    for linea in path.read_text().splitlines():
        linea = linea.strip()
        if not linea or linea.startswith(";"):
            continue
        if linea.startswith(">"):
            actual = linea[1:].split()[0]
            seqs[actual] = ""
        elif actual:
            seqs[actual] += linea.upper()
    return seqs


def cargar() -> tuple[str, dict[str, str]]:
    seqs = leer_fasta(datos_sellados() / "muestras.fasta")
    ref = seqs.pop("ref", None)
    if ref is None:
        error("muestras.fasta no tiene un registro >ref")
    return ref, seqs


def elegir(seqs: dict[str, str], muestra: str | None) -> str:
    if not muestra or muestra not in seqs:
        error(f"Muestra inválida: {muestra!r}. Disponibles: {', '.join(seqs)}")
    return seqs[muestra]


def identidad(a: str, b: str) -> float | None:
    if len(a) != len(b):
        return None
    return round(100 * sum(x == y for x, y in zip(a, b)) / len(a), 2)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("accion", choices=["listar", "resumen", "mutaciones", "motivo"])
    p.add_argument("--muestra")
    p.add_argument("--patron")
    a = p.parse_args()
    ref, seqs = cargar()

    if a.accion == "listar":
        salida = {
            "referencia": {"longitud": len(ref)},
            "muestras": [{"id": k, "longitud": len(v)} for k, v in seqs.items()],
        }

    elif a.accion == "resumen":
        s = elegir(seqs, a.muestra)
        n = len(s)
        salida = {
            "muestra": a.muestra,
            "longitud": n,
            "peso_kDa": round((sum(MASA.get(x, 110) for x in s) + 18.02) / 1000, 2),
            "pct_hidrofobicos": round(100 * sum(x in HIDROFOBICOS for x in s) / n, 1),
            "carga_neta_aprox_pH7": sum(x in "KR" for x in s) - sum(x in "DE" for x in s),
            "identidad_vs_ref_pct": identidad(s, ref),
        }

    elif a.accion == "mutaciones":
        s = elegir(seqs, a.muestra)
        if len(s) != len(ref):
            error("Longitudes distintas: hace falta un alineamiento, no implementado en la demo.")
        muts = [f"{r}{i}{m}" for i, (r, m) in enumerate(zip(ref, s), start=1) if r != m]
        salida = {"muestra": a.muestra, "n_mutaciones": len(muts), "mutaciones": muts}

    else:  # motivo
        if not a.patron or len(a.patron) > MAX_PATRON:
            error(f"Patrón requerido, de hasta {MAX_PATRON} caracteres.")
        if not re.fullmatch(r"[A-Z\[\]\.\|\(\)\{\},0-9\?\*\+\^]+", a.patron):
            error("Solo se aceptan letras de aminoácidos y operadores de regex básicos.")
        try:
            rx = re.compile(a.patron)
        except re.error as e:
            error(f"Regex inválida: {e}")
        todas = {"ref": ref, **seqs}
        salida = {
            "patron": a.patron,
            "conteos": {k: len(rx.findall(v)) for k, v in todas.items()},
            "nota": "Solo conteos: ni posiciones ni texto coincidente.",
        }

    responder("secuencias", vars(a), salida)


if __name__ == "__main__":
    main()
