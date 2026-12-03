"""Panel para administrar los tipos de ayuda, sus unidades, factores de carga y divisibilidad."""

import customtkinter as ctk

from logica.ayudas import eliminar_ayuda, registrar_ayuda
from .panel_administracion import BORDE, PanelAdministracion, entrada_formulario, leer_numero
from .panel_inicio import BLANCO, VERDE


UNIDADES = ("unidad", "litro", "kilogramo", "gramo", "caja", "kit",
            "paquete", "botella", "bolsa", "metro")
OTRA_UNIDAD = "Otra unidad"


class SelectorUnidad(ctk.CTkFrame):
    """Selector de unidades estándar o personalizadas."""
    def __init__(self, padre, unidad_original):
        super().__init__(padre, fg_color="transparent")
        self.unidad_original = unidad_original
        self.grid_columnconfigure(0, weight=1)
        self.selector = ctk.CTkComboBox(
            self, values=[*UNIDADES, OTRA_UNIDAD], state="readonly",
            command=self.mostrar_personalizada, height=34, font=("Segoe UI", 14),
            border_color=BORDE, fg_color=BLANCO, button_color=VERDE,
        )
        self.selector.grid(row=0, sticky="ew")
        self.personalizada = entrada_formulario(self, "Escribe la unidad personalizada")
        if unidad_original in UNIDADES:
            opcion = unidad_original
        elif unidad_original:
            opcion = OTRA_UNIDAD
            self.personalizada.insert(0, unidad_original)
        else:
            opcion = "Selecciona una unidad"
        self.selector.set(opcion)
        self.mostrar_personalizada(opcion)

    def mostrar_personalizada(self, opcion):
        if opcion == OTRA_UNIDAD:
            self.personalizada.grid(row=1, sticky="ew", pady=(5, 0))
        else:
            self.personalizada.grid_remove()

    def get(self):
        opcion = self.selector.get()
        if opcion == OTRA_UNIDAD:
            valor = self.personalizada.get()
            # Conserva una unidad antigua intacta al editar otros campos.
            return valor if valor == self.unidad_original else valor.strip()
        return opcion if opcion in UNIDADES else ""


class PanelAyudas(PanelAdministracion):
    """Administra tipos de ayuda y sus propiedades."""
    clave_lista = "tipos_ayuda"
    titulo_panel = "Tipos de ayuda"
    descripcion_panel = "Define la unidad, la divisibilidad y el consumo de capacidad de cada tipo de ayuda."
    titulo_tabla = "Tipos de ayuda registrados"
    nombres_indicadores = ("Registrados", "Divisibles", "Indivisibles")
    mensaje_vacio = "Todavía no hay tipos de ayuda registrados."
    columnas = (
        ("id", "ID", 75), ("nombre", "Nombre", 145), ("unidad", "Unidad", 100),
        ("factor_carga", "Factor de carga", 154), ("indivisible", "Condición", 116),
    )
    nombre_registro = "tipo de ayuda"
    titulo_nuevo = "Nuevo tipo de ayuda"
    texto_registrar = "Registrar ayuda"
    descripcion_formulario = (
        "El factor indica cuántas unidades comunes de capacidad consume una unidad de esta ayuda. "
        "Cambiarlo afecta al futuro modelo de capacidad; las cantidades registradas se conservan."
    )
    campos = (
        ("id", "Identificador", "Ejemplo: mantas"),
        ("nombre", "Nombre de la ayuda", "Ejemplo: Mantas térmicas"),
        ("unidad", "Unidad de medida", "Ejemplo: pieza, caja, litro"),
        ("factor_carga", "Factor de carga", "Ejemplo: 1,5"),
    )
    clave_marca = "indivisible"
    marca_inicial = False
    texto_marca = "Ayuda indivisible"
    ayuda_marca = "Marcada: cantidades enteras. Desmarcada: admite cantidades decimales."
    eliminar_registro = staticmethod(eliminar_ayuda)

    def crear_entrada(self, padre, clave, ejemplo, valor):
        if clave != "unidad":
            return super().crear_entrada(padre, clave, ejemplo, valor)
        return SelectorUnidad(padre, valor)

    def conteos(self, ayudas):
        indivisibles = sum(ayuda["indivisible"] for ayuda in ayudas)
        return len(ayudas), len(ayudas) - indivisibles, indivisibles

    def valores_fila(self, ayuda):
        return (ayuda["id"], ayuda["nombre"], ayuda["unidad"], ayuda["factor_carga"],
                "Indivisible" if ayuda["indivisible"] else "Divisible")

    def aplicar_registro(self, valores, indivisible, editar):
        factor = leer_numero(valores["factor_carga"], "el factor de carga")
        registrar_ayuda(self.app.escenario, valores["id"], valores["nombre"], valores["unidad"],
                        factor, indivisible, editar)
