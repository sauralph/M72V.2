#!/usr/bin/env python3
"""Genera datos SINTÉTICOS que hacen de "investigación confidencial" en la demo.

Nada de esto es real: es una proteína inventada con repeticiones tipo
pentapéptido y energías de unión simuladas. Sirve para mostrar el harness
sin exponer datos de verdad en clase (ni en la grabación).

Los datos se escriben FUERA del repositorio, en $DATOS_SELLADOS
(por defecto ~/datos_sellados_demo). El agente no puede leer esa carpeta:
solo las herramientas de tools_py/ la abren, y devuelven agregados.

Uso:
  python3 generar_datos_demo.py            # escribe en ~/datos_sellados_demo
  DATOS_SELLADOS=/ruta python3 generar_datos_demo.py
"""
import csv
import os
import random
from pathlib import Path

SEMILLA = 72  # M72V.2
AA = "ACDEFGHIKLMNPQRSTVWY"


def proteina_referencia(rng: random.Random) -> str:
    """~215 aa: cabeza aleatoria + 38 pentapéptidos [ASTCV][DN][LF][STRK][GN] + cola."""
    cabeza = "M" + "".join(rng.choice(AA) for _ in range(19))
    repeticiones = "".join(
        rng.choice("ASTCV") + rng.choice("DN") + rng.choice("LF")
        + rng.choice("STRK") + rng.choice("GN")
        for _ in range(38)
    )
    cola = "".join(rng.choice(AA) for _ in range(5))
    return cabeza + repeticiones + cola


def mutar(seq: str, n: int, rng: random.Random) -> str:
    s = list(seq)
    for pos in rng.sample(range(1, len(s)), n):
        s[pos] = rng.choice([a for a in AA if a != s[pos]])
    return "".join(s)


def escribir_fasta(path: Path, registros: dict[str, str]) -> None:
    with path.open("w") as f:
        f.write("; DATOS SINTETICOS generados por generar_datos_demo.py (Clase V)\n")
        for nombre, seq in registros.items():
            f.write(f">{nombre}\n")
            for i in range(0, len(seq), 60):
                f.write(seq[i:i + 60] + "\n")


def escribir_energias(path: Path, rng: random.Random) -> None:
    """Energías tipo MM/PBSA (kcal/mol) por complejo, réplica y frame."""
    complejos = {"ref_girasa": -42.0, "AISL-03_girasa": -47.5, "AISL-05_girasa": -38.0}
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["complejo", "replica", "frame", "dG_total", "vdw", "elec", "polar", "nonpolar"])
        for complejo, mu in complejos.items():
            for replica in (1, 2, 3):
                offset = rng.gauss(0, 1.5)
                ruido = 0.0
                for frame in range(1, 101):
                    ruido = 0.8 * ruido + rng.gauss(0, 1.2)  # AR(1): frames correlacionados
                    vdw = rng.gauss(-55, 3)
                    elec = rng.gauss(-120, 8)
                    nonpolar = rng.gauss(-6.5, 0.4)
                    dg = mu + offset + ruido
                    polar = dg - (vdw + elec + nonpolar)
                    w.writerow([complejo, replica, frame,
                                *(round(x, 3) for x in (dg, vdw, elec, polar, nonpolar))])


def main() -> None:
    destino = Path(os.environ.get("DATOS_SELLADOS", "~/datos_sellados_demo")).expanduser()
    destino.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEMILLA)

    ref = proteina_referencia(rng)
    registros = {"ref": ref}
    for i, n_mut in enumerate([0, 2, 5, 1, 3, 4], start=1):
        registros[f"AISL-{i:02d}"] = mutar(ref, n_mut, rng)

    escribir_fasta(destino / "muestras.fasta", registros)
    escribir_energias(destino / "energias_mmpbsa.csv", rng)
    print(f"Datos sintéticos escritos en {destino}")
    print("  muestras.fasta       (referencia + 6 aislamientos)")
    print("  energias_mmpbsa.csv  (3 complejos x 3 réplicas x 100 frames)")


if __name__ == "__main__":
    main()
