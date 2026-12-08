"""Ejecución del modelo y traducción de la solución a datos comprensibles."""

from time import perf_counter

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix, vstack

from logica.escenario import validar_escenario
from .modelo import construir_modelo


TOLERANCIA_COBERTURA = 1e-9


def _crear_restricciones(modelo, incluir_cobertura=False, cobertura_minima=0):
    """Convierte las restricciones del modelo en matrices para SciPy/HiGHS."""
    variables = modelo["variables"]
    filas, columnas, valores = [], [], []
    inferiores, superiores = [], []

    # Primero se agregan las restricciones de inventario, despacho, ruta y demanda.
    for numero_fila, restriccion in enumerate(modelo["restricciones"]):
        for indice, coeficiente in zip(
            restriccion["indices"], restriccion["coeficientes"]
        ):
            filas.append(numero_fila)
            columnas.append(indice)
            valores.append(coeficiente)
        inferiores.append(restriccion["inferior"])
        superiores.append(restriccion["superior"])

    matriz = coo_matrix(
        (valores, (filas, columnas)),
        shape=(len(modelo["restricciones"]), len(variables)),
    ).tocsr()

    # En la segunda etapa se exige conservar la cobertura óptima de la primera.
    if incluir_cobertura:
        fila_objetivo = coo_matrix(
            np.asarray(modelo["objetivo_cobertura"], dtype=float).reshape(1, -1)
        ).tocsr()
        matriz = vstack([matriz, fila_objetivo], format="csr")
        inferiores.append(cobertura_minima)
        superiores.append(np.inf)

    if matriz.shape[0] == 0:
        return None
    return LinearConstraint(matriz, np.asarray(inferiores), np.asarray(superiores))


def _interpretar_solucion(escenario, modelo, valores, estado, tiempo):
    """Convierte las cantidades calculadas en envíos, coberturas y saldos."""
    ayudas = modelo["ayudas"]
    centros = modelo["centros"]
    zonas = modelo["zonas"]

    # Se inicializan las matrices con cero para que la salida sea fácil de mostrar.
    recibidas = {
        z: {a: 0.0 for a in ayudas} for z in zonas
    }
    atendidas = {
        z: {a: 0.0 for a in ayudas} for z in zonas
    }
    restantes = {
        c: {a: centro["inventario"].get(a, 0) for a in ayudas}
        for c, centro in centros.items()
    }
    envios = []
    rutas_utilizadas = set()
    costo_total = 0.0

    # Se recorren las variables y se conservan solamente los envíos positivos.
    for variable, cantidad in zip(modelo["variables"], valores):
        cantidad = max(0.0, float(cantidad))
        if cantidad <= 1e-7:
            continue

        ayuda_id = variable["id_ayuda"]
        centro_id = variable["id_centro"]
        zona_id = variable["id_zona"]
        factor = variable["factor_carga"]
        recibidas[zona_id][ayuda_id] += cantidad
        atendidas[zona_id][ayuda_id] += cantidad
        restantes[centro_id][ayuda_id] -= cantidad
        rutas_utilizadas.add(variable["id_ruta"])
        costo_total += cantidad * factor * variable["costo_unitario"]

        # Las ayudas indivisibles se muestran como enteros.
        if ayudas[ayuda_id]["indivisible"]:
            cantidad = int(round(cantidad))
        envios.append({
            "id_ruta": variable["id_ruta"], "id_centro": centro_id,
            "id_zona": zona_id, "id_ayuda": ayuda_id, "cantidad": cantidad,
        })

    # Calcula demanda pendiente y cobertura por zona y por tipo de ayuda.
    no_atendida = {}
    cobertura_por_zona = {}
    for zona_id, zona in zonas.items():
        no_atendida[zona_id] = {}
        coberturas = []
        for ayuda_id in ayudas:
            demanda = zona["demanda"].get(ayuda_id, 0)
            recibida = atendidas[zona_id][ayuda_id]
            pendiente = max(0.0, demanda - recibida)
            if ayudas[ayuda_id]["indivisible"]:
                recibidas[zona_id][ayuda_id] = int(round(recibida))
                atendidas[zona_id][ayuda_id] = int(round(recibida))
                pendiente = int(round(pendiente))
            no_atendida[zona_id][ayuda_id] = pendiente
            if demanda > 0:
                coberturas.append(min(1.0, recibida / demanda))
        cobertura_por_zona[zona_id] = (
            sum(coberturas) / len(coberturas) if coberturas else None
        )

    # La cobertura global es el promedio simple de zonas con demanda positiva.
    coberturas_validas = [
        valor for valor in cobertura_por_zona.values() if valor is not None
    ]
    cobertura_global = (
        sum(coberturas_validas) / len(coberturas_validas)
        if coberturas_validas else None
    )

    # La cobertura ponderada usa el peso de prioridad de cada zona.
    suma_pesos = modelo["suma_pesos"]
    if suma_pesos > 0:
        cobertura_ponderada = sum(
            cobertura_por_zona[z] * modelo["prioridades"][zonas[z]["prioridad"]]["peso"]
            for z in modelo["zonas_con_demanda"]
        ) / suma_pesos
    else:
        cobertura_ponderada = None

    cobertura_por_ayuda = {}
    for ayuda_id in ayudas:
        demanda_total = sum(
            zona["demanda"].get(ayuda_id, 0) for zona in zonas.values()
        )
        recibida_total = sum(recibidas[z][ayuda_id] for z in zonas)
        cobertura_por_ayuda[ayuda_id] = (
            min(1.0, recibida_total / demanda_total) if demanda_total > 0 else None
        )

    # Evita residuos numéricos como -0.0000001 en los inventarios restantes.
    for centro in restantes.values():
        for ayuda_id, cantidad in centro.items():
            centro[ayuda_id] = max(0, round(cantidad, 8))

    return {
        "estado": estado, "envios": envios, "recepciones": recibidas,
        "demanda_atendida": atendidas, "demanda_no_atendida": no_atendida,
        "inventario_restante": restantes,
        "rutas_utilizadas": sorted(rutas_utilizadas),
        "cobertura_global": cobertura_global,
        "cobertura_ponderada": cobertura_ponderada,
        "cobertura_por_zona": cobertura_por_zona,
        "cobertura_por_ayuda": cobertura_por_ayuda,
        "costo_total": round(costo_total, 6),
        "tiempo_solucion": tiempo,
        "numero_variables": modelo["numero_variables"],
        "numero_restricciones": modelo["numero_restricciones"],
    }


def _resultado_sin_plan(modelo, estado, tiempo):
    """Informa el estado cuando el solver no encontró un plan utilizable."""
    return {
        "estado": estado, "envios": None, "recepciones": None,
        "demanda_atendida": None, "demanda_no_atendida": None,
        "inventario_restante": None, "rutas_utilizadas": None,
        "cobertura_global": None, "cobertura_ponderada": None,
        "cobertura_por_zona": None, "cobertura_por_ayuda": None,
        "costo_total": None, "tiempo_solucion": tiempo,
        "numero_variables": modelo["numero_variables"],
        "numero_restricciones": modelo["numero_restricciones"],
    }


def resolver_escenario(escenario):
    """Valida y resuelve el escenario sin modificar los datos originales.

    Etapa 1: maximiza la cobertura ponderada por prioridades.
    Etapa 2: minimiza el costo sin perder la cobertura óptima de la etapa 1.
    """
    validar_escenario(escenario)
    modelo = construir_modelo(escenario)

    # Si no hay necesidades positivas o no existe ningún envío posible,
    # la solución correcta es conservar todos los inventarios.
    if not modelo["variables"]:
        # Sin variables, no existe ningún envío posible: la cobertura de las
        # demandas positivas es cero y los inventarios permanecen intactos.
        return _interpretar_solucion(escenario, modelo, [], "optima", 0.0)

    numero_variables = modelo["numero_variables"]
    limites = Bounds(
        np.zeros(numero_variables),
        np.asarray([v["limite"] for v in modelo["variables"]], dtype=float),
    )
    # SciPy interpreta 1 como variable entera y 0 como variable continua.
    integridad = np.asarray(
        [1 if v["indivisible"] else 0 for v in modelo["variables"]], dtype=int
    )
    restricciones = _crear_restricciones(modelo)

    inicio = perf_counter()

    # Primera etapa: el solver minimiza, por eso se cambia el signo del objetivo.
    primera = milp(
        c=-np.asarray(modelo["objetivo_cobertura"], dtype=float),
        integrality=integridad, bounds=limites, constraints=restricciones,
    )

    if primera.x is None:
        estados = {2: "infactible", 3: "no_acotada"}
        estado = estados.get(primera.status, "sin_solucion")
        return _resultado_sin_plan(modelo, estado, perf_counter() - inicio)

    # Si se probó optimalidad, se conserva ese valor como mínimo de cobertura.
    cobertura_optima = float(
        np.dot(modelo["objetivo_cobertura"], primera.x)
    )
    primera_es_optima = primera.status == 0
    valores_finales = primera.x
    # Si la segunda etapa no entrega un plan, se conserva el plan factible de la primera.
    estado_final = "factible"

    if primera_es_optima:
        # Segunda etapa: se minimiza el costo manteniendo la cobertura lograda.
        restricciones_costo = _crear_restricciones(
            modelo, incluir_cobertura=True,
            cobertura_minima=max(0.0, cobertura_optima - TOLERANCIA_COBERTURA),
        )
        segunda = milp(
            c=np.asarray(modelo["objetivo_costo"], dtype=float),
            integrality=integridad, bounds=limites,
            constraints=restricciones_costo,
        )
        if segunda.x is not None:
            valores_finales = segunda.x
            # La solución es plenamente óptima solo si ambas etapas lo son.
            estado_final = "optima" if segunda.status == 0 else "factible"

    return _interpretar_solucion(
        escenario, modelo, valores_finales, estado_final, perf_counter() - inicio
    )
