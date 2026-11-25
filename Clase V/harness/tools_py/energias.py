#!/usr/bin/env python3
"""Herramienta sellada: resume energías de unión (tipo MM/PBSA) sin exportar frames.

Lee $DATOS_SELLADOS/energias_mmpbsa.csv y devuelve estadísticos por complejo.
La comparación usa la MEDIA POR RÉPLICA como unidad (n = réplicas), no los
frames: los frames de una misma dinámica están autocorrelacionados y usarlos
como n infla la significancia.

Uso:
  python3 energias.py resumen
  python3 energias.py comparar --a ref_girasa --b AISL-03_girasa
"""
import argparse
import csv
import math
import statistics as st
from collections import defaultdict

from comun import datos_sellados, error, responder

COMPONENTES = ["dG_total", "vdw", "elec", "polar", "nonpolar"]


def cargar() -> dict[str, dict[int, list[dict[str, float]]]]:
    datos: dict[str, dict[int, list]] = defaultdict(lambda: defaultdict(list))
    with (datos_sellados() / "energias_mmpbsa.csv").open() as f:
        for fila in csv.DictReader(f):
            datos[fila["complejo"]][int(fila["replica"])].append(
                {c: float(fila[c]) for c in COMPONENTES})
    return datos


def medias_por_replica(replicas: dict[int, list[dict]], comp: str) -> list[float]:
    return [st.fmean(fr[comp] for fr in frames) for frames in replicas.values()]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("accion", choices=["resumen", "comparar"])
    p.add_argument("--a")
    p.add_argument("--b")
    a = p.parse_args()
    datos = cargar()

    if a.accion == "resumen":
        salida = {"unidades": "kcal/mol", "complejos": {}}
        for complejo, replicas in datos.items():
            m = medias_por_replica(replicas, "dG_total")
            salida["complejos"][complejo] = {
                "replicas": len(replicas),
                "frames_por_replica": len(next(iter(replicas.values()))),
                "dG_total_media": round(st.fmean(m), 2),
                "dG_total_sd_entre_replicas": round(st.stdev(m), 2) if len(m) > 1 else None,
                **{f"{c}_media": round(st.fmean(medias_por_replica(replicas, c)), 2)
                   for c in COMPONENTES[1:]},
            }

    else:  # comparar
        for nombre in (a.a, a.b):
            if nombre not in datos:
                error(f"Complejo inválido: {nombre!r}. Disponibles: {', '.join(datos)}")
        x = medias_por_replica(datos[a.a], "dG_total")
        y = medias_por_replica(datos[a.b], "dG_total")
        vx, vy = st.variance(x) / len(x), st.variance(y) / len(y)
        t = (st.fmean(x) - st.fmean(y)) / math.sqrt(vx + vy)
        gl = (vx + vy) ** 2 / (vx ** 2 / (len(x) - 1) + vy ** 2 / (len(y) - 1))
        salida = {
            "a": a.a, "b": a.b, "unidades": "kcal/mol",
            "diferencia_media_a_menos_b": round(st.fmean(x) - st.fmean(y), 2),
            "welch_t": round(t, 2),
            "grados_libertad": round(gl, 1),
            "n": {"a": len(x), "b": len(y)},
            "nota": "n = réplicas independientes; con n=3 la potencia es baja.",
        }

    responder("energias", vars(a), salida)


if __name__ == "__main__":
    main()
