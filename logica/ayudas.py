"""Operaciones de registro, búsqueda, validación y eliminación de tipos de ayuda."""

from .validaciones import validar_booleano, validar_numero, validar_texto


def validar_datos_ayuda(nombre, unidad, factor, indivisible, campo):
    validar_texto(nombre, f"{campo}.nombre")
    validar_texto(unidad, f"{campo}.unidad")
    validar_booleano(indivisible, f"{campo}.indivisible")
    validar_numero(factor, f"{campo}.factor_carga")
    if factor == 0:
        raise ValueError(f"{campo}.factor_carga debe ser mayor que cero.")


def cantidades_de_ayuda(escenario, identificador):
    """Devuelve las cantidades registradas y el lugar donde se usan, incluidos los ceros."""
    for centro in escenario["centros"]:
        for campo in ("inventario", "reservas"):
            cantidades = centro.get(campo, {})
            if identificador in cantidades:
                yield campo, f"centro {centro['id']}", cantidades[identificador]
    for zona in escenario["zonas"]:
        if identificador in zona["demanda"]:
            yield "demanda", f"zona {zona['id']}", zona["demanda"][identificador]


def registrar_ayuda(escenario, identificador, nombre, unidad, factor, indivisible, editar=False):
    validar_texto(identificador, "Identificador")
    validar_datos_ayuda(nombre, unidad, factor, indivisible, f"Ayuda {identificador}")
    ayudas = escenario["tipos_ayuda"]
    existente = buscar_ayuda(escenario, identificador)
    if editar and existente is None:
        raise ValueError("El tipo de ayuda seleccionado ya no existe.")
    if not editar and existente is not None:
        raise ValueError(f"Ya existe un tipo de ayuda con el identificador '{identificador}'.")

    datos = {"nombre": nombre, "unidad": unidad, "factor_carga": factor, "indivisible": indivisible}
    if editar:
        for campo, registro, cantidad in cantidades_de_ayuda(escenario, identificador):
            lugar = f"{campo} ({registro})"
            if unidad != existente["unidad"] and cantidad > 0:
                raise ValueError(f"No puedes cambiar la unidad mientras haya cantidades positivas en {lugar}.")
            if indivisible and not existente["indivisible"] and type(cantidad) is not int:
                raise ValueError(
                    f"Para marcar esta ayuda como indivisible, registra la cantidad en {lugar} "
                    "como un número entero, sin decimales."
                )
        existente.update(datos)
    else:
        ayudas.append({"id": identificador, **datos})


def eliminar_ayuda(escenario, identificador):
    ayuda = buscar_ayuda(escenario, identificador)
    if ayuda is None:
        raise ValueError("Selecciona un tipo de ayuda existente.")
    dependencias = set()
    for campo, _registro, _cantidad in cantidades_de_ayuda(escenario, identificador):
        dependencias.add(campo)
    for ruta in escenario["rutas"]:
        incompatibles = ruta.get("ayudas_incompatibles", [])
        if identificador in incompatibles:
            dependencias.add("incompatibilidades de rutas")
            break
    if dependencias:
        raise ValueError("Para eliminar este tipo de ayuda, retira primero sus referencias en: "
                         + ", ".join(sorted(dependencias)) + ".")
    escenario["tipos_ayuda"].remove(ayuda)


def buscar_ayuda(escenario, identificador):
    for ayuda in escenario["tipos_ayuda"]:
        if ayuda["id"] == identificador:
            return ayuda

    return None
