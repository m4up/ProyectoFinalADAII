"""Panel para administrar rutas, capacidades, costos, bloqueos e incompatibilidades."""

from decimal import Decimal
from tkinter import messagebox

import customtkinter as ctk

from logica.centros import buscar_centro
from logica.rutas import eliminar_ruta, registrar_ruta, zonas_sin_ruta
from logica.zonas import buscar_zona
from .panel_administracion import (
    PanelAdministracion, SelectorEntidades, botones_dialogo, crear_dialogo,
    entrada_formulario, habilitar_accion_de_pareja, leer_numero, opciones_entidades,
)
from .panel_inicio import BOSQUE, TEXTO_SECUNDARIO, VERDE, etiqueta


def formatear_costo_cop(costo):
    if costo == 0:
        return "$0"

    # Decimal conserva las cifras del costo al convertirlo a texto.
    monto = Decimal(str(costo))
    entero, _, decimales = format(monto, ",f").partition(".")
    pesos = "$" + entero.replace(",", ".")
    decimales = decimales.rstrip("0")
    if decimales:
        return f"{pesos},{decimales.ljust(2, '0')}"
    return pesos


class PanelRutas(PanelAdministracion):
    """Administra las conexiones de transporte entre centros y zonas."""
    clave_lista = "rutas"
    titulo_panel = "Rutas"
    descripcion_panel = (
        "Configura las conexiones entre centros y zonas. Una ruta no bloqueada aún depende "
        "del estado del centro, de la capacidad y de las incompatibilidades."
    )
    titulo_tabla = "Rutas registradas"
    nombres_indicadores = ("Registradas", "No bloqueadas", "Bloqueadas")
    mensaje_vacio = "Todavía no hay rutas registradas."
    texto_busqueda = "Buscar por ID, centro o zona"
    mensaje_alta_bloqueada = "Todas las conexiones están registradas. Usa Editar para modificarlas."
    columnas = (
        ("id", "ID", 80), ("centro", "Centro de origen", 165), ("zona", "Zona de destino", 165),
        ("capacidad", "Capacidad (UC)", 145), ("costo", "Costo unitario (COP/UC)", 207),
        ("estado", "Estado", 130), ("incompatibles", "Incompatibilidades", 164),
    )
    eliminar_registro = staticmethod(eliminar_ruta)

    def puede_agregar(self):
        escenario = self.app.escenario
        if escenario is None:
            return False

        for centro in escenario["centros"]:
            destinos_disponibles = zonas_sin_ruta(escenario, centro["id"])
            if destinos_disponibles:
                return True

        return False

    def mensaje_sin_registros(self):
        escenario = self.app.escenario
        if not escenario["centros"] and not escenario["zonas"]:
            return "Registra un centro y una zona afectada antes de agregar rutas."
        if not escenario["centros"]:
            return "Registra un centro antes de agregar rutas."
        if not escenario["zonas"]:
            return "Registra una zona afectada antes de agregar rutas."
        return self.mensaje_vacio

    def conteos(self, rutas):
        bloqueadas = sum(ruta["bloqueada"] for ruta in rutas)
        return len(rutas), len(rutas) - bloqueadas, bloqueadas

    def entidades_de_ruta(self, ruta):
        return (buscar_centro(self.app.escenario, ruta["origen"]),
                buscar_zona(self.app.escenario, ruta["destino"]))

    def coincide_busqueda(self, ruta, consulta):
        if consulta in ruta["id"].casefold():
            return True
        for entidad in self.entidades_de_ruta(ruta):
            if consulta in entidad["id"].casefold() or consulta in entidad["nombre"].casefold():
                return True
        return False

    def valores_fila(self, ruta):
        centro, zona = self.entidades_de_ruta(ruta)
        estado = "Bloqueada" if ruta["bloqueada"] else "No bloqueada"
        costo = formatear_costo_cop(ruta["costo_unitario"])
        return (ruta["id"], f"{centro['id']} — {centro['nombre']}", f"{zona['id']} — {zona['nombre']}",
                ruta["capacidad"], costo, estado, len(ruta.get("ayudas_incompatibles", [])))

    def actualizar_acciones(self, evento=None):
        super().actualizar_acciones(evento)
        texto = "UC significa unidades comunes de carga. Guarda los cambios desde Inicio."
        ruta = self.seleccionado()
        if ruta is not None:
            nombres = {ayuda["id"]: ayuda["nombre"] for ayuda in self.app.escenario["tipos_ayuda"]}
            incompatibles = [nombres[ayuda_id] for ayuda_id in ruta.get("ayudas_incompatibles", [])]
            texto += f"\n{ruta['id']} · Ayudas incompatibles: {', '.join(incompatibles) or 'Ninguna'}."
        self.nota.configure(text=texto)

    def formulario(self, editar=False):
        ruta = self.seleccionado() if editar else None
        if (editar and ruta is None) or (not editar and not self.puede_agregar()):
            return
        escenario = self.app.escenario
        ventana, ficha = crear_dialogo(
            self.app, "Editar ruta" if editar else "Nueva ruta",
            "Vincula un centro con una zona. UC significa unidades comunes de carga.",
        )

        fila_datos = ctk.CTkFrame(ficha, fg_color="transparent")
        fila_datos.grid(row=2, sticky="ew", padx=12)
        entradas = {}
        for columna, (campo, titulo, ejemplo) in enumerate((
            ("id", "Identificador", "Ej. r6"),
            ("capacidad", "Capacidad (UC)", "Ej. 120"),
            ("costo_unitario", "Costo (COP/UC)", "Ej. 2975,5"),
        )):
            fila_datos.grid_columnconfigure(columna, weight=1, uniform="datos")
            etiqueta(fila_datos, titulo, 13, True, wraplength=116).grid(
                row=0, column=columna, sticky="w", padx=3,
            )
            entrada = entrada_formulario(fila_datos, ejemplo)
            entrada.configure(width=88)
            if editar:
                entrada.insert(0, str(ruta[campo]))
            entrada.grid(row=1, column=columna, sticky="ew", padx=3)
            entradas[campo] = entrada
        identificador = entradas["id"]

        destinos_por_centro = {}
        for centro in escenario["centros"]:
            centro_id = centro["id"]
            destinos_por_centro[centro_id] = zonas_sin_ruta(escenario, centro_id)

        centros = escenario["centros"]
        if not editar:
            centros = [centro for centro in centros if destinos_por_centro[centro["id"]]]
        etiqueta(ficha, "Centro de origen", 14, True).grid(row=3, sticky="w", padx=12, pady=(5, 0))
        selector_centro = SelectorEntidades(ficha, centros, "Selecciona un centro")
        selector_centro.grid(row=4, sticky="ew", padx=12)
        etiqueta(ficha, "Zona de destino", 14, True).grid(row=5, sticky="w", padx=12, pady=(5, 0))
        selector_zona = SelectorEntidades(ficha, escenario["zonas"] if editar else [], "Selecciona una zona")
        selector_zona.grid(row=6, sticky="ew", padx=12)

        if editar:
            identificador.configure(state="disabled")
            selector_centro.fijar(ruta["origen"])
            selector_zona.fijar(ruta["destino"])

        bloqueada = ctk.CTkCheckBox(ficha, text="Ruta bloqueada", text_color=BOSQUE,
                                    fg_color=VERDE, hover_color=BOSQUE, font=("Segoe UI", 14))
        bloqueada.grid(row=7, sticky="w", padx=12, pady=(8, 0))
        if editar and ruta["bloqueada"]:
            bloqueada.select()

        etiqueta(ficha, "Ayudas incompatibles", 14, True).grid(row=8, sticky="w", padx=12, pady=(8, 0))
        etiqueta(ficha, "Cada incompatibilidad impide el envío de la ayuda marcada. "
                 "Bloquear la ruta impide cualquier envío por ella.",
                 13, color=TEXTO_SECUNDARIO, wraplength=350).grid(row=9, sticky="w", padx=12)
        incompatibles = {}
        incompatibles_originales = ruta.get("ayudas_incompatibles", []) if editar else []
        seleccionadas = set(incompatibles_originales)
        for fila, (texto, ayuda) in enumerate(opciones_entidades(escenario["tipos_ayuda"]).items(), start=10):
            casilla = ctk.CTkCheckBox(ficha, text=texto, text_color=BOSQUE,
                                     fg_color=VERDE, hover_color=BOSQUE, font=("Segoe UI", 13))
            casilla.grid(row=fila, sticky="w", padx=12, pady=2)
            if ayuda["id"] in seleccionadas:
                casilla.select()
            incompatibles[ayuda["id"]] = casilla
        if not incompatibles:
            etiqueta(ficha, "Aún no hay tipos de ayuda registrados.", 13, color=TEXTO_SECUNDARIO).grid(
                row=10, sticky="w", padx=12, pady=4
            )

        def aplicar():
            centro, zona = selector_centro.entidad(), selector_zona.entidad()
            if centro is None or zona is None:
                messagebox.showerror("Revisa los datos", "Selecciona un centro y una zona.", parent=ventana)
                return
            try:
                capacidad = leer_numero(entradas["capacidad"].get(), "la capacidad")
                costo = leer_numero(entradas["costo_unitario"].get(), "el costo unitario")
                # Conserva el orden original y agrega al final las nuevas incompatibilidades.
                orden_ayudas = dict.fromkeys([*incompatibles_originales, *incompatibles])
                ruta_id = ruta["id"] if editar else identificador.get().strip()
                centro_id = centro["id"]
                zona_id = zona["id"]
                esta_bloqueada = bool(bloqueada.get())
                ayudas_marcadas = [ayuda_id for ayuda_id in orden_ayudas if incompatibles[ayuda_id].get()]
                registrar_ruta(
                    escenario, ruta_id, centro_id, zona_id, capacidad, costo,
                    esta_bloqueada, ayudas_marcadas, editar,
                )
            except ValueError as error:
                messagebox.showerror("Revisa los datos", str(error), parent=ventana)
                return
            ventana.destroy()
            self.cambios_aplicados()

        # El cuerpo del diálogo se desplaza. Los botones están fuera de ese cuerpo.
        botones, principal = botones_dialogo(ventana, "Guardar cambios" if editar else "Registrar ruta", aplicar)

        def actualizar_boton(_=None):
            habilitar_accion_de_pareja(principal, selector_centro, selector_zona)

        if not editar:
            def cambiar_centro(_=None):
                centro = selector_centro.entidad()
                disponibles = destinos_por_centro[centro["id"]] if centro is not None else []
                selector_zona.cargar_opciones(disponibles, "Selecciona primero un centro", conservar=True)
                actualizar_boton()

            selector_centro.configure(command=cambiar_centro)
            selector_zona.configure(command=actualizar_boton)
            cambiar_centro()
        else:
            actualizar_boton()
        self.app.mostrar_dialogo(ventana, entradas["capacidad"] if editar else identificador,
                                 ficha, botones, alto_maximo=500 if len(incompatibles) <= 4 else 600)
