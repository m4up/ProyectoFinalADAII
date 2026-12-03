"""Panel para registrar y modificar inventarios y reservas mínimas de cada centro."""

import json
from decimal import Decimal
from tkinter import messagebox

from logica.inventarios import ayudas_sin_inventario, eliminar_inventario, registrar_inventario
from .panel_administracion import (
    PanelAdministracion, SelectorEntidades, botones_dialogo, crear_dialogo,
    entrada_formulario, habilitar_accion_de_pareja, leer_numero,
)
from .panel_inicio import TEXTO_SECUNDARIO, etiqueta


class PanelInventarios(PanelAdministracion):
    """Administra existencias y reservas mínimas por centro y ayuda."""
    titulo_panel = "Inventarios"
    descripcion_panel = "Registra las existencias y la reserva mínima por centro y tipo de ayuda."
    titulo_tabla = "Existencias por centro"
    nombres_indicadores = ("Centros con datos", "Inventarios", "Con reserva")
    mensaje_vacio = "Todavía no hay inventarios registrados."
    texto_busqueda = "Buscar por centro o tipo de ayuda"
    mensaje_alta_bloqueada = "Todos los inventarios posibles están registrados. Usa Editar para modificarlos."
    columnas = (
        ("centro", "Centro", 162), ("ayuda", "Tipo de ayuda", 160), ("unidad", "Unidad", 86),
        ("inventario", "Inventario", 100), ("reserva", "Reserva mínima", 142),
        ("disponible", "Tras la reserva", 132),
    )

    def puede_agregar(self):
        escenario = self.app.escenario
        if escenario is None:
            return False

        for centro in escenario["centros"]:
            ayudas_disponibles = ayudas_sin_inventario(escenario, centro)
            if ayudas_disponibles:
                return True

        return False

    def mensaje_sin_registros(self):
        escenario = self.app.escenario
        if not escenario["centros"] and not escenario["tipos_ayuda"]:
            return "Registra un centro y un tipo de ayuda para agregar existencias."
        if not escenario["centros"]:
            return "Registra un centro de almacenamiento para agregar existencias."
        if not escenario["tipos_ayuda"]:
            return "Registra un tipo de ayuda para agregar existencias."
        return self.mensaje_vacio

    def registros(self):
        escenario = self.app.escenario
        if escenario is None:
            return []
        ayudas = {ayuda["id"]: ayuda for ayuda in escenario["tipos_ayuda"]}
        filas = []
        for centro in escenario["centros"]:
            inventario = centro["inventario"]
            reservas = centro.get("reservas", {})
            # Une los IDs sin repetirlos: primero los inventarios y luego las reservas restantes.
            ids_ayudas = dict.fromkeys([*inventario, *reservas])
            for ayuda_id in ids_ayudas:
                filas.append({
                    "id": json.dumps([centro["id"], ayuda_id]),
                    "centro": centro, "ayuda": ayudas[ayuda_id],
                    "inventario": inventario.get(ayuda_id), "reserva": reservas.get(ayuda_id, 0),
                })
        return filas

    def conteos(self, registros):
        inventarios = [fila for fila in registros if fila["inventario"] is not None]
        centros = {fila["centro"]["id"] for fila in inventarios}
        return len(centros), len(inventarios), sum(fila["reserva"] > 0 for fila in inventarios)

    def coincide_busqueda(self, registro, consulta):
        for clave in ("centro", "ayuda"):
            entidad = registro[clave]
            if consulta in entidad["id"].casefold() or consulta in entidad["nombre"].casefold():
                return True
        return False

    def valores_fila(self, registro):
        centro, ayuda = registro["centro"], registro["ayuda"]
        inventario, reserva = registro["inventario"], registro["reserva"]
        if inventario is None:
            inventario_visible = "Sin registro"
            disponible = "—"
        else:
            inventario_visible = inventario
            # Decimal se usa solo para mostrar la resta sin artefactos de coma flotante.
            disponible = Decimal(str(inventario)) - Decimal(str(reserva))
        return centro["nombre"], ayuda["nombre"], ayuda["unidad"], inventario_visible, reserva, disponible

    def formulario(self, editar=False):
        registro = self.seleccionado() if editar else None
        if (editar and registro is None) or (not editar and not self.puede_agregar()):
            return
        escenario = self.app.escenario
        ventana, ficha = crear_dialogo(
            self.app, "Editar inventario" if editar else "Nuevo inventario",
            "Ingresa las cantidades en la unidad del tipo de ayuda. El saldo tras la reserva "
            "no considera las restricciones de despacho ni de transporte.",
        )
        etiqueta(ficha, "Centro de almacenamiento", 14, True).grid(row=2, sticky="w", padx=12, pady=(5, 0))
        selector_centro = SelectorEntidades(ficha, escenario["centros"], "Selecciona un centro")
        selector_centro.grid(row=3, sticky="ew", padx=12)
        etiqueta(ficha, "Tipo de ayuda", 14, True).grid(row=4, sticky="w", padx=12, pady=(5, 0))
        selector_ayuda = SelectorEntidades(ficha, escenario["tipos_ayuda"] if editar else [],
                                          "Selecciona un tipo de ayuda")
        selector_ayuda.grid(row=5, sticky="ew", padx=12)
        informacion = etiqueta(ficha, "", 13, color=TEXTO_SECUNDARIO, wraplength=350)
        informacion.grid(row=6, sticky="w", padx=12, pady=5)

        def mostrar_ayuda(_=None):
            habilitar_accion_de_pareja(principal, selector_centro, selector_ayuda)
            ayuda = selector_ayuda.entidad()
            if ayuda is None:
                informacion.configure(text="Selecciona un tipo de ayuda para ver su unidad.")
                return
            condicion = "Indivisible (enteros)" if ayuda["indivisible"] else "Divisible (admite decimales)"
            informacion.configure(text=f"Unidad: {ayuda['unidad']} · {condicion}\n"
                                       f"Factor de carga: {ayuda['factor_carga']}")

        def cambiar_centro(_=None):
            centro = selector_centro.entidad()
            disponibles = ayudas_sin_inventario(escenario, centro) if centro is not None else []
            aviso = "Selecciona primero un centro" if centro is None else "Centro con inventarios completos"
            selector_ayuda.cargar_opciones(disponibles, aviso)
            mostrar_ayuda()
            if centro is not None and not disponibles:
                informacion.configure(text="Este centro ya tiene todos sus inventarios. Usa Editar en la tabla.")

        entradas = {}
        for fila, clave, nombre in ((7, "inventario", "Cantidad de inventario"), (9, "reserva", "Reserva mínima")):
            etiqueta(ficha, nombre, 14, True).grid(row=fila, sticky="w", padx=12, pady=(5, 0))
            entrada = entrada_formulario(ficha, "Ejemplo: 10")
            if editar and registro[clave] is not None:
                entrada.insert(0, str(registro[clave]))
            elif clave == "reserva":
                entrada.insert(0, "0")
            entrada.grid(row=fila+1, sticky="ew", padx=12)
            entradas[clave] = entrada
        etiqueta(ficha, "Aplica los cambios en memoria. Guarda el JSON desde Inicio.",
                 12, color=TEXTO_SECUNDARIO).grid(row=11, sticky="w", padx=12, pady=5)

        def aplicar():
            centro = selector_centro.entidad()
            ayuda = selector_ayuda.entidad()
            if centro is None or ayuda is None:
                messagebox.showerror("Revisa los datos", "Selecciona un centro y un tipo de ayuda.", parent=ventana)
                return
            try:
                inventario = leer_numero(entradas["inventario"].get(), "el inventario")
                reserva = leer_numero(entradas["reserva"].get(), "la reserva mínima")
                registrar_inventario(escenario, centro["id"], ayuda["id"], inventario, reserva, editar)
            except ValueError as error:
                messagebox.showerror("Revisa los datos", str(error), parent=ventana)
                return
            ventana.destroy()
            self.cambios_aplicados()

        botones, principal = botones_dialogo(
            ventana, "Guardar cambios" if editar else "Registrar inventario", aplicar,
        )
        selector_ayuda.configure(command=mostrar_ayuda)
        if editar:
            selector_centro.fijar(registro["centro"]["id"])
            selector_ayuda.fijar(registro["ayuda"]["id"])
            mostrar_ayuda()
        else:
            selector_centro.configure(command=cambiar_centro)
            cambiar_centro()
        self.app.mostrar_dialogo(ventana, entradas["inventario"], ficha, botones)

    def eliminar(self):
        registro = self.seleccionado()
        if registro is None:
            return
        centro, ayuda = registro["centro"], registro["ayuda"]
        if not messagebox.askyesno(
            "Eliminar inventario", f"¿Eliminar «{ayuda['nombre']}» de «{centro['nombre']}»? "
            "También se eliminará su reserva asociada.", parent=self.app,
        ):
            return
        try:
            eliminar_inventario(self.app.escenario, centro["id"], ayuda["id"])
        except ValueError as error:
            messagebox.showerror("No se pudo eliminar el inventario", str(error), parent=self.app)
            return
        self.cambios_aplicados()
