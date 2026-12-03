"""Funciones para cargar y guardar escenarios JSON con validación y protección ante archivos incompletos."""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from .escenario import validar_escenario


def objeto_sin_claves_repetidas(pares):
    objeto = {}
    for clave, valor in pares:
        if clave in objeto:
            raise ValueError(f"El JSON contiene una clave repetida: '{clave}'.")
        objeto[clave] = valor
    return objeto


def cargar_escenario(ruta_archivo):
    """Lee el archivo y devuelve un diccionario con los datos validados."""
    try:
        with open(ruta_archivo, encoding="utf-8-sig") as archivo:
            escenario = json.load(archivo, object_pairs_hook=objeto_sin_claves_repetidas)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"El JSON tiene un error de sintaxis en la línea {error.lineno}, "
            f"columna {error.colno}."
        ) from error
    except UnicodeError as error:
        raise ValueError("El archivo debe estar guardado en UTF-8.") from error

    validar_escenario(escenario)
    return escenario


def guardar_escenario(escenario, ruta_archivo):
    """Valida y guarda el escenario en UTF-8 sin dejar un archivo a medias."""
    validar_escenario(escenario)
    destino = Path(ruta_archivo)
    temporal = None
    try:
        # El archivo de destino solo se reemplaza después de completar la escritura.
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destino.parent, suffix=".tmp", delete=False
        ) as archivo:
            temporal = Path(archivo.name)
            json.dump(escenario, archivo, ensure_ascii=False, indent=2, allow_nan=False)
            archivo.write("\n")
        temporal.replace(destino)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)
