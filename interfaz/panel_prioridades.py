"""Panel para administrar las prioridades y sus pesos de importancia."""

import customtkinter as ctk

from logica.prioridades import (
    eliminar_prioridad, prioridades_de_referencia_disponibles, registrar_prioridad, zonas_con_prioridad,
)
from .panel_administracion import BORDE, PanelAdministracion, leer_numero
from .panel_inicio import BLANCO, VERDE, etiqueta


class PanelPrioridades(PanelAdministracion):
    """Administra los pesos que representan la importancia de cada prioridad."""
    clave_lista = "prioridades"
    titulo_panel = "Prioridades"
    descripcion_panel = "Define los pesos que se asignan a las zonas afectadas."
    titulo_tabla = "Prioridades registradas"
    nombres_indicadores = ("Registradas", "En uso", "Sin uso")
    mensaje_vacio = "Todavía no hay prioridades registradas."
    columnas = (
        ("id", "ID", 95), ("nombre", "Nombre", 160),
        ("peso", "Peso de prioridad", 155), ("zonas", "Zonas asociadas", 150),
    )
    nombre_registro = "prioridad"
    titulo_nuevo = "Nueva prioridad"
    texto_registrar = "Registrar prioridad"
    descripcion_formulario = (
        "Un peso mayor da más importancia a la zona en el futuro modelo. "
        "La atención también depende de las existencias, demandas, capacidades y restricciones."
    )
    campos = (
        ("id", "Identificador", "Ejemplo: critica"),
        ("nombre", "Nombre de la prioridad", "Ejemplo: Crítica"),
        ("peso", "Peso de prioridad", "Ejemplo: 4 o 2,5"),
    )
    eliminar_registro = staticmethod(eliminar_prioridad)

    def opciones_de_alta(self, ficha, entradas):
        etiqueta(ficha, "Prioridad de referencia", 14, True).grid(row=2, sticky="w", padx=12)
        referencias = prioridades_de_referencia_disponibles(self.app.escenario)

        def completar(opcion):
            datos = referencias.get(opcion)
            for clave, valor in zip(("id", "nombre", "peso"), datos or ("", "", "")):
                entrada = entradas[clave]
                entrada.configure(state="normal")
                entrada.delete(0, "end")
                if datos:
                    entrada.insert(0, str(valor))
                    if clave != "peso":
                        entrada.configure(state="disabled")

        selector = ctk.CTkComboBox(
            ficha, values=[*referencias, "Otra prioridad"], state="readonly",
            command=completar, height=34, border_color=BORDE, fg_color=BLANCO, button_color=VERDE,
            font=("Segoe UI", 14),
        )
        selector.set("Otra prioridad")
        selector.grid(row=3, sticky="ew", padx=12)

    def conteos(self, prioridades):
        en_uso = sum(bool(zonas_con_prioridad(self.app.escenario, p["id"])) for p in prioridades)
        return len(prioridades), en_uso, len(prioridades) - en_uso

    def valores_fila(self, prioridad):
        zonas = zonas_con_prioridad(self.app.escenario, prioridad["id"])
        return prioridad["id"], prioridad["nombre"], prioridad["peso"], len(zonas)

    def aplicar_registro(self, valores, _marca, editar):
        peso = leer_numero(valores["peso"], "el peso de prioridad")
        registrar_prioridad(self.app.escenario, valores["id"], valores["nombre"], peso, editar)
