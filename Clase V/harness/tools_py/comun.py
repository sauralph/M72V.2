"""Piezas compartidas por las herramientas: dónde están los datos y la auditoría.

Toda respuesta que una herramienta le devuelve al modelo pasa por
`responder()`, que la guarda en auditoria/auditoria.jsonl. Ese archivo es,
literalmente, todo lo que salió de la carpeta sellada hacia el proveedor.
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HARNESS = Path(__file__).resolve().parent.parent
AUDITORIA = HARNESS / "auditoria" / "auditoria.jsonl"


def datos_sellados() -> Path:
    p = Path(os.environ.get("DATOS_SELLADOS", "~/datos_sellados_demo")).expanduser()
    if not p.is_dir():
        sys.exit(f"No encuentro los datos sellados en {p}. "
                 "Corré generar_datos_demo.py o definí DATOS_SELLADOS.")
    return p


def responder(herramienta: str, args: dict, salida: dict) -> None:
    texto = json.dumps(salida, ensure_ascii=False, indent=1)
    registro = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "tool": herramienta,
        "args": args,
        "bytes": len(texto.encode()),
        "sha256": hashlib.sha256(texto.encode()).hexdigest()[:16],
        "salida": salida,
    }
    AUDITORIA.parent.mkdir(exist_ok=True)
    with AUDITORIA.open("a") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    print(texto)


def error(mensaje: str) -> None:
    sys.exit(mensaje)
