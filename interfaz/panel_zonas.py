"""Panel para registrar zonas afectadas, población y prioridad asignada."""

import customtkinter as ctk

from logica.zonas import eliminar_zona, registrar_zona
from .panel_administracion import BORDE, PanelAdministracion, leer_numero, opciones_entidades
from .panel_inicio import BLANCO, VERDE


class PanelZonas(PanelAdministracion):
    """Administra zonas, población afectada y prioridad."""
    clave_lista = "zonas"
    titulo_panel = "Zonas afectadas"
    descripcion_panel = (
        "Registra zonas o grupos de población y asígnales una prioridad. "
        "El total suma las poblaciones registradas y supone que no se solapan."
    )
    titulo_tabla = "Zonas registradas"
    nombres_indicadores = ("Registradas", "Población", "Con demanda")
    mensaje_vacio = "Todavía no hay zonas registradas."
    columnas = (
        ("id", "ID", 80), ("nombre", "Nombre", 160), ("poblacion", "Población", 105),
        ("prioridad", "Prioridad", 130), ("peso", "Peso", 74), ("demandas", "Tipos demandados", 164),
    )
    nombre_registro = "zona"
    titulo_nuevo = "Nueva zona"
    texto_registrar = "Registrar zona"
    descripcion_formulario = "Estima la población afectada y elige una prioridad registrada."
    campos = (
        ("id", "Identificador", "Ejemplo: z4"),
        ("nombre", "Nombre de la zona", "Ejemplo: El Mirador"),
        ("poblacion", "Población afectada", "Ejemplo: 120"),
        ("prioridad", "Prioridad asignada", ""),
    )
    eliminar_registro = staticmethod(eliminar_zona)

    def puede_agregar(self):
        return super().puede_agregar() and bool(self.app.escenario["prioridades"])

    def mensaje_sin_registros(self):
        if not self.puede_agregar():
            return "Registra al menos una prioridad en la sección Prioridades antes de crear zonas."
        return self.mensaje_vacio

    def conteos(self, zonas):
        con_demanda = 0
        for zona in zonas:
            cantidades = zona["demanda"].values()
            if any(cantidad > 0 for cantidad in cantidades):
                con_demanda += 1
        return len(zonas), sum(zona["poblacion"] for zona in zonas), con_demanda

    def valores_fila(self, zona):
        for prioridad in self.app.escenario["prioridades"]:
            if prioridad["id"] == zona["prioridad"]:
                tipos = sum(cantidad > 0 for cantidad in zona["demanda"].values())
                return (
                    zona["id"], zona["nombre"], zona["poblacion"],
                    prioridad["nombre"], prioridad["peso"], tipos,
                )

        raise StopIteration

    def opciones_prioridades(self):
        return opciones_entidades(self.app.escenario["prioridades"], con_peso=True)

    def crear_entrada(self, padre, clave, ejemplo, valor):
        if clave != "prioridad":
            return super().crear_entrada(padre, clave, ejemplo, valor)
        opciones = self.opciones_prioridades()
        selector = ctk.CTkComboBox(
            padre, values=list(opciones), state="readonly", height=34,
            border_color=BORDE, fg_color=BLANCO, button_color=VERDE, font=("Segoe UI", 14),
        )
        opcion_seleccionada = "Selecciona una prioridad"
        for texto, prioridad in opciones.items():
            if prioridad["id"] == valor:
                opcion_seleccionada = texto
                break
        selector.set(opcion_seleccionada)
        return selector

    def aplicar_registro(self, valores, _marca, editar):
        prioridad = self.opciones_prioridades().get(valores["prioridad"])
        if prioridad is None:
            raise ValueError("Selecciona una prioridad registrada.")
        poblacion = leer_numero(valores["poblacion"], "la población afectada")
        registrar_zona(self.app.escenario, valores["id"], valores["nombre"], poblacion,
                       prioridad["id"], editar)

    def cambios_aplicados(self):
        super().cambios_aplicados()
        self.app.prioridades.actualizar()
