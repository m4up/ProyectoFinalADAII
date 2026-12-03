"""Panel para registrar las cantidades solicitadas por zona y tipo de ayuda."""

import json
from tkinter import messagebox

from logica.demandas import ayudas_sin_demanda, eliminar_demanda, registrar_demanda
from .panel_administracion import (
    PanelAdministracion, SelectorEntidades, botones_dialogo, crear_dialogo,
    entrada_formulario, habilitar_accion_de_pareja, leer_numero,
)
from .panel_inicio import TEXTO_SECUNDARIO, etiqueta


class PanelDemandas(PanelAdministracion):
    """Administra cantidades demandadas por zona y tipo de ayuda."""
    titulo_panel = "Demandas"
    descripcion_panel = (
        "Registra las necesidades de cada zona. Los indicadores de zonas y tipos "
        "solo cuentan demandas con cantidades positivas."
    )
    titulo_tabla = "Demandas por zona"
    nombres_indicadores = ("Registros", "Zonas con demanda", "Tipos demandados")
    mensaje_vacio = "Todavía no hay demandas registradas."
    texto_busqueda = "Buscar zona o tipo de ayuda"
    mensaje_alta_bloqueada = "Todas las demandas posibles están registradas. Usa Editar para modificarlas."
    columnas = (
        ("zona", "Zona afectada", 160), ("prioridad", "Prioridad", 115),
        ("ayuda", "Tipo de ayuda", 155), ("unidad", "Unidad", 95),
        ("cantidad", "Cantidad demandada", 168),
    )

    def puede_agregar(self):
        escenario = self.app.escenario
        if escenario is None:
            return False

        for zona in escenario["zonas"]:
            ayudas_disponibles = ayudas_sin_demanda(escenario, zona)
            if ayudas_disponibles:
                return True

        return False

    def mensaje_sin_registros(self):
        escenario = self.app.escenario
        if not escenario["zonas"] and not escenario["tipos_ayuda"]:
            return "Registra una zona afectada y un tipo de ayuda antes de agregar demandas."
        if not escenario["zonas"]:
            return "Registra una zona en Zonas afectadas antes de agregar demandas."
        if not escenario["tipos_ayuda"]:
            return "Registra un tipo de ayuda antes de agregar demandas."
        return self.mensaje_vacio

    def registros(self):
        escenario = self.app.escenario
        if escenario is None:
            return []
        ayudas_por_id = {ayuda["id"]: ayuda for ayuda in escenario["tipos_ayuda"]}
        prioridades_por_id = {prioridad["id"]: prioridad for prioridad in escenario["prioridades"]}
        filas = []
        for zona in escenario["zonas"]:
            for ayuda_id, cantidad in zona["demanda"].items():
                id_fila = json.dumps([zona["id"], ayuda_id])
                ayuda = ayudas_por_id[ayuda_id]
                prioridad = prioridades_por_id[zona["prioridad"]]
                filas.append({
                    "id": id_fila, "zona": zona, "ayuda": ayuda,
                    "prioridad": prioridad["nombre"], "cantidad": cantidad,
                })
        return filas

    def conteos(self, registros):
        zonas = set()
        tipos = set()
        for registro in registros:
            if registro["cantidad"] > 0:
                zonas.add(registro["zona"]["id"])
                tipos.add(registro["ayuda"]["id"])
        return len(registros), len(zonas), len(tipos)

    def coincide_busqueda(self, registro, consulta):
        for clave in ("zona", "ayuda"):
            entidad = registro[clave]
            if consulta in entidad["id"].casefold() or consulta in entidad["nombre"].casefold():
                return True
        return False

    def valores_fila(self, registro):
        return (registro["zona"]["nombre"], registro["prioridad"], registro["ayuda"]["nombre"],
                registro["ayuda"]["unidad"], registro["cantidad"])

    def formulario(self, editar=False):
        registro = self.seleccionado() if editar else None
        if (editar and registro is None) or (not editar and not self.puede_agregar()):
            return
        escenario = self.app.escenario
        ventana, ficha = crear_dialogo(
            self.app, "Editar demanda" if editar else "Nueva demanda",
            "Elige una zona y un tipo de ayuda. Escribe la cantidad solicitada en la unidad indicada.",
        )
        etiqueta(ficha, "Zona afectada", 14, True).grid(row=2, sticky="w", padx=12, pady=(5, 0))
        selector_zona = SelectorEntidades(ficha, escenario["zonas"], "Selecciona una zona")
        selector_zona.grid(row=3, sticky="ew", padx=12)
        etiqueta(ficha, "Tipo de ayuda", 14, True).grid(row=4, sticky="w", padx=12, pady=(5, 0))
        selector_ayuda = SelectorEntidades(ficha, escenario["tipos_ayuda"] if editar else [],
                                          "Selecciona un tipo de ayuda")
        selector_ayuda.grid(row=5, sticky="ew", padx=12)
        informacion = etiqueta(ficha, "", 13, color=TEXTO_SECUNDARIO, wraplength=350)
        informacion.grid(row=6, sticky="w", padx=12, pady=5)

        def mostrar_unidad(_=None):
            habilitar_accion_de_pareja(principal, selector_zona, selector_ayuda)
            ayuda = selector_ayuda.entidad()
            if ayuda is None:
                informacion.configure(text="Selecciona un tipo de ayuda para ver su unidad.")
                return
            condicion = "Indivisible (requiere enteros)" if ayuda["indivisible"] else "Divisible (admite decimales)"
            informacion.configure(text=f"Unidad: {ayuda['unidad']} · {condicion}")

        def cambiar_zona(_=None):
            zona = selector_zona.entidad()
            disponibles = ayudas_sin_demanda(escenario, zona) if zona is not None else []
            aviso = "Selecciona primero una zona" if zona is None else "Zona con demandas completas"
            selector_ayuda.cargar_opciones(disponibles, aviso)
            mostrar_unidad()
            if zona is not None and not disponibles:
                informacion.configure(text="Esta zona ya tiene todas sus demandas. Usa Editar en la tabla.")

        etiqueta(ficha, "Cantidad demandada", 14, True).grid(row=7, sticky="w", padx=12, pady=(5, 0))
        cantidad = entrada_formulario(ficha, "Ejemplo: 10")
        cantidad.grid(row=8, sticky="ew", padx=12)
        if editar:
            cantidad.insert(0, str(registro["cantidad"]))
        etiqueta(ficha, "Aplica los cambios en memoria. Guarda el JSON desde Inicio.",
                 12, color=TEXTO_SECUNDARIO, wraplength=350).grid(row=9, sticky="w", padx=12, pady=5)

        def aplicar():
            zona = selector_zona.entidad()
            ayuda = selector_ayuda.entidad()
            if zona is None or ayuda is None:
                messagebox.showerror("Revisa los datos", "Selecciona una zona y un tipo de ayuda.", parent=ventana)
                return
            try:
                valor = leer_numero(cantidad.get(), "la cantidad demandada")
                registrar_demanda(escenario, zona["id"], ayuda["id"], valor, editar)
            except ValueError as error:
                messagebox.showerror("Revisa los datos", str(error), parent=ventana)
                return
            ventana.destroy()
            self.cambios_aplicados()

        botones, principal = botones_dialogo(ventana, "Guardar cambios" if editar else "Registrar demanda", aplicar)
        selector_ayuda.configure(command=mostrar_unidad)
        if editar:
            selector_zona.fijar(registro["zona"]["id"])
            selector_ayuda.fijar(registro["ayuda"]["id"])
            mostrar_unidad()
        else:
            selector_zona.configure(command=cambiar_zona)
            cambiar_zona()
        self.app.mostrar_dialogo(ventana, cantidad, ficha, botones)

    def eliminar(self):
        registro = self.seleccionado()
        if registro is None:
            return
        zona, ayuda = registro["zona"], registro["ayuda"]
        if not messagebox.askyesno(
            "Eliminar demanda", f"¿Eliminar la demanda de «{ayuda['nombre']}» en «{zona['nombre']}»?",
            parent=self.app,
        ):
            return
        try:
            eliminar_demanda(self.app.escenario, zona["id"], ayuda["id"])
        except ValueError as error:
            messagebox.showerror("No se pudo eliminar la demanda", str(error), parent=self.app)
            return
        self.cambios_aplicados()

    def cambios_aplicados(self):
        super().cambios_aplicados()
        self.app.zonas.actualizar()
