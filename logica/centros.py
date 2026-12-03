"""Operaciones de registro, búsqueda, validación y eliminación de centros de almacenamiento."""

from .validaciones import validar_booleano, validar_numero, validar_texto


def validar_datos_centro(nombre, capacidad, activo, campo):
    validar_texto(nombre, f"{campo}.nombre")
    validar_numero(capacidad, f"{campo}.capacidad_despacho")
    validar_booleano(activo, f"{campo}.activo")


def registrar_centro(escenario, identificador, nombre, capacidad, activo, editar=False):
    """Actualiza solo los campos editables, después de comprobar todos los datos."""
    validar_texto(identificador, "Identificador")
    validar_datos_centro(nombre, capacidad, activo, f"Centro {identificador}")
    centros = escenario["centros"]
    existente = buscar_centro(escenario, identificador)
    if editar and existente is None:
        raise ValueError("El centro seleccionado ya no existe.")
    if not editar and existente is not None:
        raise ValueError(f"Ya existe un centro con el identificador '{identificador}'.")
    datos = {"nombre": nombre, "capacidad_despacho": capacidad, "activo": activo}
    if editar:
        existente.update(datos)
    else:
        centros.append({"id": identificador, **datos, "inventario": {}, "reservas": {}})


def eliminar_centro(escenario, identificador):
    centro = buscar_centro(escenario, identificador)
    if centro is None:
        raise ValueError("Selecciona un centro existente.")
    dependencias = []
    if any(ruta["origen"] == identificador for ruta in escenario["rutas"]):
        dependencias.append("rutas asociadas")
    if centro["inventario"]:
        dependencias.append("inventario registrado")
    if centro.get("reservas"):
        dependencias.append("reservas registradas")
    if dependencias:
        raise ValueError("Para eliminar este centro, retira primero: " +
                         ", ".join(dependencias) + ". También puedes desactivarlo.")
    escenario["centros"].remove(centro)


def buscar_centro(escenario, identificador):
    for centro in escenario["centros"]:
        if centro["id"] == identificador:
            return centro

    return None
