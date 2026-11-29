"""Punto de entrada para ejecutar la optimización sin depender de la interfaz."""

from copy import deepcopy

from logica.escenario import validar_escenario
from .modelo import construir_modelo


def resolver_escenario(escenario):
    """Valida el escenario y entrega una copia al constructor del modelo.

    Pendiente: completar el modelo, ejecutar PuLP/CBC para los objetivos
    lexicográficos, interpretar el estado y devolver los resultados acordados.
    """
    validar_escenario(escenario)
    construir_modelo(deepcopy(escenario))
    raise NotImplementedError("La ejecución del solver está pendiente de implementación.")
