"""Construcción dinámica del modelo de distribución humanitaria.

Se utiliza programación lineal entera mixta (MILP):
- variables continuas para ayudas divisibles;
- variables enteras para ayudas indivisibles.
Las capacidades y los costos se calculan en unidades comunes de carga (UC).
"""

from collections import defaultdict


def construir_modelo(escenario):
    """Prepara variables, coeficientes y restricciones a partir del escenario.

    Cada variable representa la cantidad de una ayuda enviada por una ruta.
    No se fijan cantidades de centros, zonas, ayudas ni rutas en el código.
    """
    centros = {centro["id"]: centro for centro in escenario["centros"]}
    zonas = {zona["id"]: zona for zona in escenario["zonas"]}
    ayudas = {ayuda["id"]: ayuda for ayuda in escenario["tipos_ayuda"]}
    prioridades = {prioridad["id"]: prioridad for prioridad in escenario["prioridades"]}

    # Solo se consideran necesidades positivas para calcular cobertura.
    ayudas_por_zona = {
        zona_id: [ayuda_id for ayuda_id, cantidad in zona["demanda"].items() if cantidad > 0]
        for zona_id, zona in zonas.items()
    }
    zonas_con_demanda = [
        zona_id for zona_id, lista in ayudas_por_zona.items() if lista
    ]
    suma_pesos = sum(prioridades[zonas[z]["prioridad"]]["peso"] for z in zonas_con_demanda)

    # Cada elemento de variables describe una cantidad enviada por ruta y ayuda.
    variables = []
    for ruta in escenario["rutas"]:
        centro = centros[ruta["origen"]]
        zona = zonas[ruta["destino"]]

        # Una ruta bloqueada o un centro inactivo nunca puede generar envíos.
        if ruta["bloqueada"] or not centro["activo"]:
            continue

        incompatibles = set(ruta.get("ayudas_incompatibles", []))
        for ayuda_id in ayudas_por_zona[zona["id"]]:
            if ayuda_id in incompatibles:
                continue

            ayuda = ayudas[ayuda_id]
            inventario = centro["inventario"].get(ayuda_id, 0)
            reserva = centro.get("reservas", {}).get(ayuda_id, 0)
            disponible = max(0, inventario - reserva)
            demanda = zona["demanda"].get(ayuda_id, 0)

            # No se crea una variable si no existe inventario, demanda o capacidad.
            if disponible <= 0 or demanda <= 0 or ruta["capacidad"] <= 0:
                continue

            # La cota superior evita que una sola ruta envíe más que la demanda
            # o que todo el inventario disponible en el centro.
            variables.append({
                "id_ruta": ruta["id"],
                "id_centro": centro["id"],
                "id_zona": zona["id"],
                "id_ayuda": ayuda_id,
                "demanda": demanda,
                "factor_carga": ayuda["factor_carga"],
                "indivisible": ayuda["indivisible"],
                "limite": min(demanda, disponible),
                "costo_unitario": ruta["costo_unitario"],
            })

    # Coeficientes de la primera etapa: cobertura ponderada por prioridad.
    # Cada zona promedia sus tipos de ayuda con demanda positiva.
    objetivo_cobertura = []
    objetivo_costo = []
    for variable in variables:
        zona_id = variable["id_zona"]
        zona = zonas[zona_id]
        numero_tipos = len(ayudas_por_zona[zona_id])
        peso = prioridades[zona["prioridad"]]["peso"]
        coeficiente = (peso / suma_pesos) / numero_tipos / variable["demanda"]
        objetivo_cobertura.append(coeficiente)
        objetivo_costo.append(variable["costo_unitario"] * variable["factor_carga"])

    # Las restricciones se expresan como sumas de variables con límites.
    restricciones = []

    def agregar_restriccion(indices, coeficientes, limite, nombre):
        if indices:
            restricciones.append({
                "indices": indices,
                "coeficientes": coeficientes,
                "inferior": float("-inf"),
                "superior": limite,
                "nombre": nombre,
            })

    # Inventario: no se puede enviar más de lo disponible después de reservas.
    for centro_id, centro in centros.items():
        for ayuda_id, inventario in centro["inventario"].items():
            disponible = inventario - centro.get("reservas", {}).get(ayuda_id, 0)
            indices = [i for i, v in enumerate(variables)
                       if v["id_centro"] == centro_id and v["id_ayuda"] == ayuda_id]
            agregar_restriccion(indices, [1] * len(indices), disponible,
                                 f"inventario_{centro_id}_{ayuda_id}")

    # Capacidad de despacho del centro, medida en unidades comunes de carga.
    for centro_id, centro in centros.items():
        indices = [i for i, v in enumerate(variables) if v["id_centro"] == centro_id]
        coeficientes = [variables[i]["factor_carga"] for i in indices]
        agregar_restriccion(indices, coeficientes, centro["capacidad_despacho"],
                             f"despacho_{centro_id}")

    # Capacidad compartida de cada ruta.
    rutas = {ruta["id"]: ruta for ruta in escenario["rutas"]}
    for ruta_id, ruta in rutas.items():
        indices = [i for i, v in enumerate(variables) if v["id_ruta"] == ruta_id]
        coeficientes = [variables[i]["factor_carga"] for i in indices]
        agregar_restriccion(indices, coeficientes, ruta["capacidad"], f"ruta_{ruta_id}")

    # Demanda: el total recibido por zona y ayuda no supera lo solicitado.
    for zona_id, zona in zonas.items():
        for ayuda_id, demanda in zona["demanda"].items():
            indices = [i for i, v in enumerate(variables)
                       if v["id_zona"] == zona_id and v["id_ayuda"] == ayuda_id]
            agregar_restriccion(indices, [1] * len(indices), demanda,
                                 f"demanda_{zona_id}_{ayuda_id}")

    return {
        "variables": variables,
        "objetivo_cobertura": objetivo_cobertura,
        "objetivo_costo": objetivo_costo,
        "restricciones": restricciones,
        "ayudas_por_zona": ayudas_por_zona,
        "zonas_con_demanda": zonas_con_demanda,
        "suma_pesos": suma_pesos,
        "centros": centros,
        "zonas": zonas,
        "ayudas": ayudas,
        "prioridades": prioridades,
        "numero_variables": len(variables),
        "numero_restricciones": len(restricciones),
    }
