"""Operaciones para registrar, consultar, editar y eliminar prioridades."""

from .validaciones import validar_numero, validar_texto


PRIORIDADES_SUGERIDAS = {
    "Crítica": ("critica", "Crítica", 4),
    "Alta": ("alta", "Alta", 3),
    "Media": ("media", "Media", 2),
    "Baja": ("baja", "Baja", 1),
}


def prioridades_de_referencia_disponibles(escenario):
    ids_registrados = {prioridad["id"] for prioridad in escenario["prioridades"]}
    disponibles = {}
    for opcion, datos in PRIORIDADES_SUGERIDAS.items():
        identificador = datos[0]
        if identificador not in ids_registrados:
            disponibles[opcion] = datos
    return disponibles


def validar_datos_prioridad(nombre, peso, campo):
    validar_texto(nombre, f"{campo}.nombre")
    validar_numero(peso, f"{campo}.peso")
    if peso == 0:
        raise ValueError(f"{campo}.peso debe ser mayor que cero.")


def zonas_con_prioridad(escenario, identificador):
    return [zona for zona in escenario["zonas"] if zona["prioridad"] == identificador]


def buscar_prioridad(escenario, identificador):
    for prioridad in escenario["prioridades"]:
        if prioridad["id"] == identificador:
            return prioridad

    return None


def registrar_prioridad(escenario, identificador, nombre, peso, editar=False):
    validar_texto(identificador, "Identificador")
    validar_datos_prioridad(nombre, peso, f"Prioridad {identificador}")
    existente = buscar_prioridad(escenario, identificador)
    if editar:
        if existente is None:
            raise ValueError("La prioridad seleccionada ya no existe.")
        existente.update(nombre=nombre, peso=peso)
    else:
        if existente is not None:
            raise ValueError(f"Ya existe una prioridad con el identificador '{identificador}'. "
                             "Selecciona el registro existente y usa Editar.")
        escenario["prioridades"].append({"id": identificador, "nombre": nombre, "peso": peso})


def eliminar_prioridad(escenario, identificador):
    prioridad = buscar_prioridad(escenario, identificador)
    if prioridad is None:
        raise ValueError("Selecciona una prioridad existente.")
    referencias = zonas_con_prioridad(escenario, identificador)
    if referencias:
        zonas = ", ".join(f"{zona['id']} ({zona['nombre']})" for zona in referencias)
        raise ValueError(f"Asigna otra prioridad primero en las zonas: {zonas}.")
    escenario["prioridades"].remove(prioridad)
