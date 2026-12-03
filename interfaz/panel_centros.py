"""Panel para crear, editar, consultar y eliminar centros de almacenamiento."""

from logica.centros import eliminar_centro, registrar_centro
from .panel_administracion import PanelAdministracion, leer_numero


class PanelCentros(PanelAdministracion):
    """Administra los centros de almacenamiento desde la interfaz."""
    clave_lista = "centros"
    titulo_panel = "Centros de almacenamiento"
    descripcion_panel = "Administra el estado y la capacidad de despacho de cada centro."
    titulo_tabla = "Centros registrados"
    nombres_indicadores = ("Registrados", "Activos", "Inactivos")
    mensaje_vacio = "Todavía no hay centros registrados."
    columnas = (
        ("id", "ID", 75), ("nombre", "Nombre", 145),
        ("capacidad_despacho", "Capacidad de despacho", 180), ("activo", "Estado", 91),
    )
    nombre_registro = "centro"
    titulo_nuevo = "Nuevo centro"
    texto_registrar = "Registrar centro"
    descripcion_formulario = "Completa los datos del centro. La capacidad se expresa en unidades comunes de carga."
    campos = (
        ("id", "Identificador", "Ejemplo: c3"),
        ("nombre", "Nombre del centro", "Ejemplo: Centro Oriente"),
        ("capacidad_despacho", "Capacidad máxima de despacho", "Ejemplo: 250"),
    )
    clave_marca = "activo"
    marca_inicial = True
    texto_marca = "Centro activo"
    ayuda_marca = "Disponible para el modelo de distribución."
    eliminar_registro = staticmethod(eliminar_centro)

    def conteos(self, centros):
        activos = sum(centro["activo"] for centro in centros)
        return len(centros), activos, len(centros) - activos

    def valores_fila(self, centro):
        return (centro["id"], centro["nombre"], centro["capacidad_despacho"],
                "Activo" if centro["activo"] else "Inactivo")

    def aplicar_registro(self, valores, activo, editar):
        capacidad = leer_numero(valores["capacidad_despacho"], "la capacidad de despacho")
        registrar_centro(self.app.escenario, valores["id"], valores["nombre"], capacidad, activo, editar)
