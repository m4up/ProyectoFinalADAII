"""Operaciones para validar y administrar rutas entre centros y zonas."""

from .validaciones import validar_booleano, validar_numero, validar_texto


def zonas_sin_ruta(escenario, centro_id):
    destinos_ocupados = {ruta["destino"] for ruta in escenario["rutas"] if ruta["origen"] == centro_id}
    return [zona for zona in escenario["zonas"] if zona["id"] not in destinos_ocupados]


def validar_ruta(ruta, centros, zonas, ayudas, rutas_por_trayecto):
    campo = f"Ruta {ruta['id']}"
    origen = ruta.get("origen")
    destino = ruta.get("destino")
    validar_texto(origen, f"{campo}.origen")
    validar_texto(destino, f"{campo}.destino")
    if origen not in centros:
        raise ValueError(f"{campo} usa un centro desconocido: {origen}.")
    if destino not in zonas:
        raise ValueError(f"{campo} usa una zona desconocida: {destino}.")

    trayecto = (origen, destino)
    if trayecto in rutas_por_trayecto:
        id_ruta_anterior = rutas_por_trayecto[trayecto]
        raise ValueError(
            f"{campo} está duplicada: la ruta {id_ruta_anterior} ya conecta "
            f"el centro '{origen}' con la zona '{destino}'."
        )

    validar_booleano(ruta.get("bloqueada"), f"{campo}.bloqueada")
    validar_numero(ruta.get("capacidad"), f"{campo}.capacidad")
    validar_numero(ruta.get("costo_unitario"), f"{campo}.costo_unitario")
    incompatibles = ruta.get("ayudas_incompatibles", [])
    if not isinstance(incompatibles, list):
        raise ValueError(f"{campo}.ayudas_incompatibles debe ser una lista.")
    ayudas_vistas = set()
    for ayuda_id in incompatibles:
        validar_texto(ayuda_id, f"{campo}.ayudas_incompatibles")
        if ayuda_id not in ayudas:
            raise ValueError(f"{campo} usa un tipo de ayuda desconocido: {ayuda_id}.")
        if ayuda_id in ayudas_vistas:
            raise ValueError(f"{campo}: la ayuda '{ayuda_id}' está repetida en incompatibilidades.")
        ayudas_vistas.add(ayuda_id)


def registrar_ruta(escenario, identificador, origen, destino, capacidad, costo_unitario,
                   bloqueada, incompatibles, editar=False):
    validar_texto(identificador, "Identificador")
    rutas = escenario["rutas"]
    existente = buscar_ruta(escenario, identificador)
    if editar:
        if existente is None:
            raise ValueError("La ruta seleccionada ya no existe.")
        if (origen, destino) != (existente["origen"], existente["destino"]):
            raise ValueError("Para cambiar el origen o destino, elimina la ruta y registra otra.")
    elif existente is not None:
        raise ValueError(f"Ya existe una ruta con el identificador '{identificador}'.")

    ruta = {
        "id": identificador, "origen": origen, "destino": destino, "capacidad": capacidad,
        "costo_unitario": costo_unitario, "bloqueada": bloqueada, "ayudas_incompatibles": incompatibles,
    }
    ids_centros = set()
    for centro in escenario["centros"]:
        ids_centros.add(centro["id"])

    ids_zonas = set()
    for zona in escenario["zonas"]:
        ids_zonas.add(zona["id"])

    ids_ayudas = set()
    for ayuda in escenario["tipos_ayuda"]:
        ids_ayudas.add(ayuda["id"])

    # Al editar, excluye la propia ruta de la comprobación de trayectos duplicados.
    rutas_por_trayecto = {}
    for otra_ruta in rutas:
        if otra_ruta is not existente:
            trayecto = (otra_ruta["origen"], otra_ruta["destino"])
            rutas_por_trayecto[trayecto] = otra_ruta["id"]

    validar_ruta(ruta, ids_centros, ids_zonas, ids_ayudas, rutas_por_trayecto)
    if existente is not None and not incompatibles and "ayudas_incompatibles" not in existente:
        del ruta["ayudas_incompatibles"]
    else:
        ruta["ayudas_incompatibles"] = list(incompatibles)
    if editar:
        existente.update(ruta)
    else:
        rutas.append(ruta)


def eliminar_ruta(escenario, identificador):
    ruta = buscar_ruta(escenario, identificador)
    if ruta is None:
        raise ValueError("Selecciona una ruta existente.")
    escenario["rutas"].remove(ruta)


def buscar_ruta(escenario, identificador):
    for ruta in escenario["rutas"]:
        if ruta["id"] == identificador:
            return ruta

    return None
