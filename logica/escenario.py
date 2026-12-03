"""Creación y validación general del escenario y de las relaciones entre sus entidades."""

from .ayudas import validar_datos_ayuda
from .centros import validar_datos_centro
from .inventarios import validar_reserva
from .prioridades import validar_datos_prioridad
from .rutas import validar_ruta
from .validaciones import validar_campos, validar_cantidades, validar_elementos, validar_texto
from .zonas import validar_datos_zona


def crear_escenario():
    """Crea un borrador vacío para completar desde la interfaz."""
    return {
        "nombre": "Nuevo escenario",
        "tipos_ayuda": [],
        "prioridades": [],
        "centros": [],
        "zonas": [],
        "rutas": [],
    }


def renombrar_escenario(escenario, nombre):
    if escenario is None:
        raise ValueError("Abre o crea un escenario antes de editar su nombre.")
    validar_texto(nombre, "Nombre del escenario")
    escenario["nombre"] = nombre.strip()


def validar_escenario(escenario):
    """Comprueba los campos, las cantidades y las referencias entre entidades."""
    if not isinstance(escenario, dict):
        raise ValueError("El escenario debe ser un objeto JSON.")
    validar_campos(
        escenario, ("nombre", "tipos_ayuda", "prioridades", "centros", "zonas", "rutas"),
        "El escenario",
    )
    validar_texto(escenario.get("nombre"), "Nombre del escenario")

    ayudas = validar_elementos(
        escenario, "tipos_ayuda", ("nombre", "unidad", "indivisible", "factor_carga")
    )
    prioridades = validar_elementos(escenario, "prioridades", ("nombre", "peso"))
    centros = validar_elementos(
        escenario, "centros", ("nombre", "activo", "capacidad_despacho", "inventario", "reservas")
    )
    zonas = validar_elementos(escenario, "zonas", ("nombre", "poblacion", "prioridad", "demanda"))
    rutas = validar_elementos(
        escenario, "rutas",
        ("origen", "destino", "bloqueada", "capacidad", "costo_unitario", "ayudas_incompatibles"),
        permitir_vacio=True,
    )

    for ayuda_id, ayuda in ayudas.items():
        validar_datos_ayuda(ayuda.get("nombre"), ayuda.get("unidad"), ayuda.get("factor_carga"),
                           ayuda.get("indivisible"), f"Ayuda {ayuda_id}")

    for prioridad_id, prioridad in prioridades.items():
        validar_datos_prioridad(prioridad.get("nombre"), prioridad.get("peso"), f"Prioridad {prioridad_id}")

    for centro_id, centro in centros.items():
        campo = f"Centro {centro_id}"
        validar_datos_centro(centro.get("nombre"), centro.get("capacidad_despacho"),
                            centro.get("activo"), campo)
        inventario = centro.get("inventario")
        reservas = centro.get("reservas", {})
        validar_cantidades(inventario, ayudas, f"{campo}.inventario")
        validar_cantidades(reservas, ayudas, f"{campo}.reservas")
        for ayuda_id, reserva in reservas.items():
            # Una reserva de cero sin inventario se conserva por compatibilidad con archivos anteriores.
            if ayuda_id not in inventario and reserva > 0:
                raise ValueError(f"{campo}: la reserva de {ayuda_id} requiere un inventario registrado.")
            validar_reserva(inventario.get(ayuda_id, 0), reserva, f"{campo}, ayuda {ayuda_id}")

    for zona_id, zona in zonas.items():
        campo = f"Zona {zona_id}"
        validar_datos_zona(zona.get("nombre"), zona.get("poblacion"),
                          zona.get("prioridad"), prioridades, campo)
        validar_cantidades(zona.get("demanda"), ayudas, f"{campo}.demanda")

    rutas_por_trayecto = {}
    for ruta_id, ruta in rutas.items():
        validar_ruta(ruta, centros, zonas, ayudas, rutas_por_trayecto)
        rutas_por_trayecto[(ruta["origen"], ruta["destino"])] = ruta_id
