"""Operaciones para registrar, consultar y eliminar demandas por zona y tipo de ayuda."""

from .ayudas import buscar_ayuda
from .validaciones import validar_numero
from .zonas import buscar_zona


def ayudas_sin_demanda(escenario, zona):
    return [ayuda for ayuda in escenario["tipos_ayuda"] if ayuda["id"] not in zona["demanda"]]


def buscar_zona_y_ayuda(escenario, zona_id, ayuda_id):
    zona = buscar_zona(escenario, zona_id)
    if zona is None:
        raise ValueError("Selecciona una zona afectada registrada.")
    ayuda = buscar_ayuda(escenario, ayuda_id)
    if ayuda is None:
        raise ValueError("Selecciona un tipo de ayuda registrado.")
    return zona, ayuda


def registrar_demanda(escenario, zona_id, ayuda_id, cantidad, editar=False):
    zona, ayuda = buscar_zona_y_ayuda(escenario, zona_id, ayuda_id)
    demandas = zona["demanda"]
    if editar and ayuda_id not in demandas:
        raise ValueError("El registro de demanda seleccionado ya no existe.")
    if not editar and ayuda_id in demandas:
        raise ValueError("Ya existe una demanda para esta zona y tipo de ayuda. Usa Editar.")

    validar_numero(cantidad, "Cantidad demandada", entero=ayuda["indivisible"])
    demandas[ayuda_id] = cantidad


def eliminar_demanda(escenario, zona_id, ayuda_id):
    zona, _ = buscar_zona_y_ayuda(escenario, zona_id, ayuda_id)
    if ayuda_id not in zona["demanda"]:
        raise ValueError("El registro de demanda seleccionado ya no existe.")
    del zona["demanda"][ayuda_id]
