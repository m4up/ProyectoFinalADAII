"""Reglas comunes para validar textos, números, booleanos, campos y cantidades."""

from sys import float_info


def validar_campos(objeto, permitidos, contexto):
    for campo in objeto:
        if campo not in permitidos:
            raise ValueError(f"{contexto} contiene un campo desconocido: '{campo}'.")


def validar_texto(valor, campo):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{campo} debe contener texto.")
    try:
        valor.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError(f"{campo} contiene un carácter inválido para UTF-8.") from error


def validar_numero(valor, campo, entero=False):
    if entero and type(valor) is not int:
        raise ValueError(f"{campo} debe ser un número entero.")
    if type(valor) not in (int, float) or not -float_info.max <= valor <= float_info.max:
        raise ValueError(f"{campo} debe ser un número finito.")

    if valor < 0:
        raise ValueError(f"{campo} debe ser mayor o igual a cero.")


def validar_booleano(valor, campo):
    if not isinstance(valor, bool):
        raise ValueError(f"{campo} debe ser true o false.")


def validar_elementos(escenario, nombre, campos, permitir_vacio=False):
    """Comprueba la lista y devuelve sus elementos indexados por ID."""
    elementos = escenario.get(nombre)
    if not isinstance(elementos, list):
        raise ValueError(f"'{nombre}' debe ser una lista.")
    if not elementos and not permitir_vacio:
        registro = {
            "tipos_ayuda": "un tipo de ayuda",
            "prioridades": "una prioridad",
            "centros": "un centro de almacenamiento",
            "zonas": "una zona afectada",
        }
        raise ValueError(f"Debes registrar al menos {registro[nombre]}.")

    por_id = {}
    for posicion, elemento in enumerate(elementos, start=1):
        campo = f"{nombre}, elemento {posicion}"
        if not isinstance(elemento, dict):
            raise ValueError(f"{campo} debe ser un objeto JSON.")

        validar_campos(elemento, ("id", *campos), campo)
        identificador = elemento.get("id")
        validar_texto(identificador, f"{campo}.id")
        if identificador in por_id:
            raise ValueError(f"'{nombre}' tiene un ID repetido: {identificador}.")
        por_id[identificador] = elemento
    return por_id


def validar_cantidades(cantidades, ayudas, campo):
    if not isinstance(cantidades, dict):
        raise ValueError(f"{campo} debe indicar cantidades por tipo de ayuda.")

    for ayuda_id, cantidad in cantidades.items():
        if ayuda_id not in ayudas:
            raise ValueError(f"{campo} usa un tipo de ayuda desconocido: {ayuda_id}.")
        validar_numero(cantidad, f"{campo}.{ayuda_id}", entero=ayudas[ayuda_id]["indivisible"])
