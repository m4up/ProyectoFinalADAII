"""Operaciones para registrar, consultar, editar y eliminar zonas afectadas."""

from .validaciones import validar_numero, validar_texto


def buscar_zona(escenario, identificador):
    for zona in escenario["zonas"]:
        if zona["id"] == identificador:
            return zona

    return None


def validar_datos_zona(nombre, poblacion, prioridad_id, prioridades, campo):
    validar_texto(nombre, f"{campo}.nombre")
    validar_numero(poblacion, f"{campo}.poblacion", entero=True)
    validar_texto(prioridad_id, f"{campo}.prioridad")
    if prioridad_id not in prioridades:
        raise ValueError(f"{campo} usa una prioridad desconocida: {prioridad_id}.")


def registrar_zona(escenario, identificador, nombre, poblacion, prioridad_id, editar=False):
    validar_texto(identificador, "Identificador")
    ids_prioridades = {prioridad["id"] for prioridad in escenario["prioridades"]}
    validar_datos_zona(nombre, poblacion, prioridad_id, ids_prioridades, f"Zona {identificador}")
    zonas = escenario["zonas"]
    zona = buscar_zona(escenario, identificador)
    if editar:
        if zona is None:
            raise ValueError("La zona seleccionada ya no existe.")
        zona.update(nombre=nombre, poblacion=poblacion, prioridad=prioridad_id)
    else:
        if zona is not None:
            raise ValueError(f"Ya existe una zona con el identificador '{identificador}'.")
        zonas.append({
            "id": identificador, "nombre": nombre, "poblacion": poblacion,
            "prioridad": prioridad_id, "demanda": {},
        })


def eliminar_zona(escenario, identificador):
    zonas = escenario["zonas"]
    zona = buscar_zona(escenario, identificador)
    if zona is None:
        raise ValueError("Selecciona una zona existente.")
    dependencias = []
    if zona["demanda"]:
        dependencias.append("demandas registradas")
    ids_rutas_asociadas = [ruta["id"] for ruta in escenario["rutas"] if ruta["destino"] == identificador]
    if ids_rutas_asociadas:
        dependencias.append(f"rutas asociadas ({', '.join(ids_rutas_asociadas)})")
    if dependencias:
        raise ValueError("Para eliminar esta zona, retira primero: " + ", ".join(dependencias) + ".")
    zonas.remove(zona)
