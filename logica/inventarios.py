"""Operaciones para registrar, editar y eliminar inventarios y reservas mínimas."""

from .ayudas import buscar_ayuda
from .centros import buscar_centro
from .validaciones import validar_numero


def ayudas_sin_inventario(escenario, centro):
    return [ayuda for ayuda in escenario["tipos_ayuda"] if ayuda["id"] not in centro["inventario"]]


def buscar_centro_y_ayuda(escenario, centro_id, ayuda_id):
    centro = buscar_centro(escenario, centro_id)
    if centro is None:
        raise ValueError("Selecciona un centro de almacenamiento registrado.")
    ayuda = buscar_ayuda(escenario, ayuda_id)
    if ayuda is None:
        raise ValueError("Selecciona un tipo de ayuda registrado.")
    return centro, ayuda


def validar_reserva(inventario, reserva, campo):
    if reserva > inventario:
        raise ValueError(f"{campo}: la reserva mínima no puede superar el inventario.")


def registrar_inventario(escenario, centro_id, ayuda_id, inventario, reserva, editar=False):
    centro, ayuda = buscar_centro_y_ayuda(escenario, centro_id, ayuda_id)
    cantidades = centro["inventario"]
    reservas = centro.get("reservas", {})
    if not editar and ayuda_id in cantidades:
        raise ValueError("Ya existe un inventario para este centro y tipo de ayuda. Usa Editar.")
    if editar and ayuda_id not in cantidades and ayuda_id not in reservas:
        raise ValueError("El registro de inventario seleccionado ya no existe.")

    validar_numero(inventario, "Inventario", entero=ayuda["indivisible"])
    validar_numero(reserva, "Reserva mínima", entero=ayuda["indivisible"])
    validar_reserva(inventario, reserva, f"Centro {centro_id}, ayuda {ayuda_id}")

    cantidades[ayuda_id] = inventario
    if reserva or ayuda_id in reservas:
        centro.setdefault("reservas", {})[ayuda_id] = reserva


def eliminar_inventario(escenario, centro_id, ayuda_id):
    centro, _ = buscar_centro_y_ayuda(escenario, centro_id, ayuda_id)
    cantidades = centro["inventario"]
    reservas = centro.get("reservas", {})
    if ayuda_id not in cantidades and ayuda_id not in reservas:
        raise ValueError("El registro de inventario seleccionado ya no existe.")
    cantidades.pop(ayuda_id, None)
    reservas.pop(ayuda_id, None)
