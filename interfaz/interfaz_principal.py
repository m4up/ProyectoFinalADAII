"""Coordina la ventana principal, la navegación entre paneles, los archivos de escenarios y la ejecución del optimizador."""

from copy import deepcopy
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
from tkinter import Canvas, TclError, filedialog, messagebox

import customtkinter as ctk

from logica.archivos_json import cargar_escenario, guardar_escenario
from logica.escenario import crear_escenario, renombrar_escenario
from optimizacion.solver import resolver_escenario
from .panel_administracion import botones_dialogo, crear_dialogo, entrada_formulario
from .panel_ayudas import PanelAyudas
from .panel_centros import PanelCentros
from .panel_demandas import PanelDemandas
from .panel_inicio import (
    BLANCO, BOSQUE, CREMA, RECURSOS, VERDE, PanelInicio, etiqueta,
    formatear_costo_total, formatear_estado, formatear_porcentaje, formatear_tiempo, icono,
)
from .panel_inventarios import PanelInventarios
from .panel_prioridades import PanelPrioridades
from .panel_rutas import PanelRutas
from .panel_zonas import PanelZonas


SECCIONES = {
    "Inicio": "inicio", "Centros de almacenamiento": "centros",
    "Tipos de ayuda": "tipos_ayuda", "Inventarios": "inventarios",
    "Zonas afectadas": "zonas", "Prioridades": "prioridades",
    "Demandas": "demandas", "Rutas": "rutas",
}


def establecer_icono_windows(ventana, predeterminado=False):
    if sys.platform != "win32":
        return
    archivo = str(RECURSOS / "red_de_ayuda.ico")
    try:
        if predeterminado:
            ventana.iconbitmap(default=archivo)
        ventana.iconbitmap(archivo)
    except (OSError, TclError):
        pass


def marco_windows(ventana):
    obtener_raiz = ctypes.windll.user32.GetAncestor
    obtener_raiz.argtypes = (wintypes.HWND, wintypes.UINT)
    obtener_raiz.restype = wintypes.HWND
    return obtener_raiz(ventana.winfo_id(), 2)  # GA_ROOT


def area_util_dialogo(ventana):
    if sys.platform == "win32":
        class InformacionMonitor(ctypes.Structure):
            _fields_ = [("tamano", wintypes.DWORD), ("monitor", wintypes.RECT),
                        ("area_util", wintypes.RECT), ("indicadores", wintypes.DWORD)]

        try:
            user32 = ctypes.windll.user32
            monitor_de_ventana = user32.MonitorFromWindow
            monitor_de_ventana.argtypes = (wintypes.HWND, wintypes.DWORD)
            monitor_de_ventana.restype = wintypes.HANDLE
            obtener_info = user32.GetMonitorInfoW
            obtener_info.argtypes = (wintypes.HANDLE, ctypes.POINTER(InformacionMonitor))
            obtener_info.restype = wintypes.BOOL
            info = InformacionMonitor()
            info.tamano = ctypes.sizeof(info)
            if obtener_info(monitor_de_ventana(marco_windows(ventana), 2), ctypes.byref(info)):
                area = info.area_util
                return area.left, area.top, area.right, area.bottom
        except (OSError, AttributeError, TclError):
            pass
    return 0, 0, ventana.winfo_screenwidth(), ventana.winfo_screenheight() - 40


def ubicar_dialogo_windows(ventana, x, y):
    try:
        mover = ctypes.windll.user32.SetWindowPos
        mover.argtypes = (wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                          ctypes.c_int, ctypes.c_int, wintypes.UINT)
        mover(marco_windows(ventana), None, x, y, 0, 0, 0x15)  # Sin cambiar tamaño, orden ni foco.
    except (OSError, AttributeError, TclError):
        pass


def personalizar_barra_windows(ventana):
    """Aplica color al marco nativo. Windows ignora los atributos no compatibles."""
    if sys.platform != "win32":
        return
    try:
        hwnd = marco_windows(ventana)
        aplicar = ctypes.windll.dwmapi.DwmSetWindowAttribute
        aplicar.argtypes = (ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint)
        # Modo oscuro, fondo del título y texto, respectivamente.
        for atributo, valor in ((20, 1), (35, 0x181818), (36, 0xFFFFFF)):
            color = ctypes.c_uint32(valor)
            aplicar(hwnd, atributo, ctypes.byref(color), ctypes.sizeof(color))
    except (OSError, AttributeError, TclError):
        pass


class InterfazPrincipal(ctk.CTk):
    """Ventana principal que conecta los paneles de administración con el escenario y el solver."""
    def __init__(self):
        ctk.set_appearance_mode("light")
        if sys.platform == "win32":
            try:
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ADAII.RedDeAyuda")
            except (OSError, AttributeError):
                pass
        super().__init__(fg_color=CREMA)
        self.escenario = None
        self.version_inicial = None
        self.es_borrador = False
        self.carpeta_datos = Path(__file__).resolve().parents[1] / "datos"

        self.title("Red de Ayuda — Distribución de ayudas humanitarias")
        if sys.platform == "win32":
            establecer_icono_windows(self, predeterminado=True)
            self.after(350, personalizar_barra_windows, self)
        escala = max(1, self.winfo_fpixels("1i") / 96)
        ancho = min(1200, int(self.winfo_screenwidth() / escala) - 32)
        alto = min(750, int(self.winfo_screenheight() / escala) - 80)
        self.geometry(f"{ancho}x{alto}")
        self.minsize(min(680, ancho), min(480, alto))
        self.protocol("WM_DELETE_WINDOW", self.salir)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.botones_menu = {}
        self.crear_menu()
        contenido = ctk.CTkScrollableFrame(
            self, fg_color=CREMA, corner_radius=0, scrollbar_button_color="#DDE3DA",
            scrollbar_button_hover_color="#A8BAAB",
        )
        contenido.grid(row=0, column=1, sticky="nsew", padx=(18, 6), pady=12)
        contenido.grid_columnconfigure(0, weight=1)

        self.inicio = PanelInicio(
            contenido, self.nuevo_escenario, self.seleccionar_escenario,
            self.guardar_escenario_actual, self.editar_nombre,
            self.ejecutar_optimizacion,
        )
        self.centros = PanelCentros(contenido, self)
        self.ayudas = PanelAyudas(contenido, self)
        self.inventarios = PanelInventarios(contenido, self)
        self.prioridades = PanelPrioridades(contenido, self)
        self.zonas = PanelZonas(contenido, self)
        self.demandas = PanelDemandas(contenido, self)
        self.rutas = PanelRutas(contenido, self)
        self.paneles_administracion = {
            "Centros de almacenamiento": self.centros, "Tipos de ayuda": self.ayudas,
            "Inventarios": self.inventarios, "Prioridades": self.prioridades,
            "Zonas afectadas": self.zonas, "Demandas": self.demandas, "Rutas": self.rutas,
        }
        self.mensaje = etiqueta(contenido, "", 14, True, VERDE)
        self.temporizador = None
        self.provisional = ctk.CTkFrame(contenido, fg_color=CREMA)
        self.titulo_seccion = etiqueta(self.provisional, "", 25, True, wraplength=290)
        self.titulo_seccion.pack(anchor="w")
        etiqueta(
            self.provisional, "Formulario pendiente de implementación.",
            color=VERDE, wraplength=270,
        ).pack(anchor="w", pady=12)
        self.mostrar_seccion("Inicio")
        self.bind("<Configure>", self.adaptar_tablas, add="+")

    def crear_menu(self):
        lateral = ctk.CTkFrame(self, fg_color=BOSQUE, width=252, corner_radius=0)
        lateral.grid(row=0, column=0, sticky="nsew")
        lateral.grid_propagate(False)
        lateral.grid_columnconfigure(0, weight=1)
        lateral.grid_rowconfigure(2, weight=1)

        marca = ctk.CTkFrame(lateral, fg_color="transparent")
        marca.grid(row=0, sticky="w", padx=14, pady=20)
        caja = Canvas(marca, width=38, height=40, bg=BOSQUE, highlightthickness=0)
        caja.pack(side="left", padx=(0, 9))
        caja.create_polygon(3, 11, 19, 3, 35, 11, 19, 19, fill="#DAE9D9")
        caja.create_polygon(3, 14, 17, 21, 17, 37, 3, 30, fill="#B2D2B4")
        caja.create_polygon(21, 21, 35, 14, 35, 30, 21, 37, fill=BLANCO)
        caja.create_line(25, 26, 32, 23, fill=BOSQUE, width=2)
        caja.create_line(28, 21, 28, 29, fill=BOSQUE, width=2)
        etiqueta(marca, "Red de Ayuda", 22, True, BLANCO).pack(side="left")
        for fila in (1, 4):
            ctk.CTkFrame(lateral, height=1, fg_color="#50665B", corner_radius=0).grid(
                row=fila, sticky="ew", padx=16, pady=5
            )

        navegacion = ctk.CTkScrollableFrame(
            lateral, fg_color=BOSQUE, corner_radius=0, scrollbar_button_color=BOSQUE,
            scrollbar_button_hover_color=VERDE,
        )
        navegacion.grid(row=2, sticky="nsew", padx=5)
        for seccion, simbolo in SECCIONES.items():
            boton = ctk.CTkButton(
                navegacion, text=seccion, anchor="w", height=38, corner_radius=5,
                image=icono(simbolo), border_spacing=10,
                font=("Segoe UI", 14), text_color=BLANCO, fg_color=BOSQUE, hover_color=VERDE,
                command=lambda nombre=seccion: self.mostrar_seccion(nombre),
            )
            boton.pack(fill="x", pady=2)
            self.botones_menu[seccion] = boton

        etiqueta(lateral, "ADA II · Proyecto final", 13, color="#BED0C4").grid(
            row=3, sticky="w", padx=18, pady=(10, 0)
        )
        ctk.CTkButton(
            lateral, text="Salir", command=self.salir, anchor="w", font=("Segoe UI", 15),
            image=icono("salir"), border_spacing=10,
            fg_color=BOSQUE, hover_color=VERDE, text_color=BLANCO,
        ).grid(row=5, sticky="ew", padx=12, pady=(2, 14))

    def mostrar_seccion(self, seccion):
        for nombre, boton in self.botones_menu.items():
            boton.configure(fg_color=VERDE if nombre == seccion else BOSQUE)
        self.ocultar_mensaje()
        for panel in (*self.paneles_administracion.values(), self.inicio, self.provisional):
            panel.grid_remove()
        if seccion in self.paneles_administracion:
            panel = self.paneles_administracion[seccion]
            panel.actualizar()
        elif seccion == "Inicio":
            self.inicio.actualizar(self.escenario, self.estado_actual())
            panel = self.inicio
        else:
            self.titulo_seccion.configure(text=seccion)
            panel = self.provisional
        panel.grid(row=1, column=0, sticky="ew", padx=8, pady=10)

    def mostrar_dialogo(self, ventana, entrada_inicial, ficha, botones, alto_maximo=600):
        escala = max(1, self.winfo_fpixels("1i") / 96)
        izquierda, arriba, derecha, abajo = area_util_dialogo(self)
        ancho_disponible = int((derecha - izquierda) / escala) - 24
        ancho = max(1, min(460, ancho_disponible))
        ventana.update_idletasks()
        alto_contenido = int((ficha.winfo_reqheight() + botones.winfo_reqheight()) / escala) + 40
        alto_disponible = int((abajo - arriba) / escala) - 55
        alto_preferido = max(170, alto_contenido)
        alto = max(1, min(alto_maximo, alto_preferido, alto_disponible))

        # Centra el diálogo y limita su posición al área útil del monitor.
        x = self.winfo_rootx() + (self.winfo_width() - round(ancho * escala)) // 2
        y = self.winfo_rooty() + (self.winfo_height() - round(alto * escala)) // 2
        limite_x = derecha - round((ancho + 16) * escala)
        limite_y = abajo - round((alto + 45) * escala)
        x = max(izquierda, min(x, limite_x))
        y = max(arriba, min(y, limite_y))
        ventana.geometry(f"{ancho}x{alto}+{max(0, x)}+{max(0, y)}")
        establecer_icono_windows(ventana)
        ventana.deiconify()
        if not ventana.winfo_viewable():
            ventana.wait_visibility()
        if sys.platform == "win32":
            ubicar_dialogo_windows(ventana, x, y)
            # El tema puede asignar su propio icono al abrir la ventana secundaria.
            self.after(300, lambda: ventana.winfo_exists() and establecer_icono_windows(ventana))
        personalizar_barra_windows(ventana)
        ventana.grab_set()
        entrada_inicial.focus_set()

    def editar_nombre(self):
        if self.escenario is None:
            return
        ventana, ficha = crear_dialogo(
            self, "Editar nombre", "El nombre identifica el escenario dentro de la aplicación.",
        )
        entrada = entrada_formulario(ficha, "Nombre del escenario")
        entrada.insert(0, self.escenario["nombre"])
        entrada.grid(row=2, sticky="ew", padx=12, pady=(4, 8))

        def aplicar():
            try:
                renombrar_escenario(self.escenario, entrada.get())
            except ValueError as error:
                messagebox.showerror("Nombre inválido", str(error), parent=ventana)
                return
            ventana.destroy()
            self.inicio.actualizar(self.escenario, self.estado_actual())

        botones, _ = botones_dialogo(ventana, "Guardar cambios", aplicar)
        self.mostrar_dialogo(ventana, entrada, ficha, botones)

    def ejecutar_optimizacion(self):
        """Ejecuta el solver y presenta el resultado en la misma página de inicio."""
        if self.inicio.optimizando:
            return
        if self.escenario is None:
            messagebox.showwarning(
                "Optimización", "Primero crea o carga un escenario.", parent=self
            )
            return

        self.inicio.optimizando = True
        try:
            self.inicio.actualizar_optimizacion(self.escenario)
            # Se informa al usuario antes de iniciar el cálculo.
            self.informar("Construyendo el modelo y ejecutando el solver…", exito=False)
            self.update_idletasks()
            resultado = resolver_escenario(self.escenario)
        except ValueError as error:
            self.ocultar_mensaje()
            messagebox.showerror("Datos inválidos", str(error), parent=self)
        except Exception as error:
            self.ocultar_mensaje()
            messagebox.showerror(
                "Error de optimización",
                f"No fue posible resolver el escenario.\n\nDetalle: {error}",
                parent=self,
            )
        else:
            self.mostrar_resultado_optimizacion(resultado)
        finally:
            self.inicio.optimizando = False
            self.inicio.actualizar_optimizacion(self.escenario)

    def mostrar_resultado_optimizacion(self, resultado):
        # Si el solver no encontró un plan, se informa sin intentar leer datos inexistentes.
        if resultado.get("envios") is None:
            lineas = [
                f"ESCENARIO: {self.escenario['nombre']}",
                f"Estado de la solución: {formatear_estado(resultado['estado'])}",
                "",
                "No fue posible construir una distribución para este escenario.",
                "Revisa las restricciones, capacidades y datos registrados.",
                f"Variables del modelo: {resultado['numero_variables']}",
                f"Restricciones del modelo: {resultado['numero_restricciones']}",
                f"Tiempo de solución: {formatear_tiempo(resultado['tiempo_solucion'])}",
            ]
            self.inicio.mostrar_resultados(resultado, lineas, self.escenario)
            self.informar("El solver no encontró una solución utilizable", exito=False)
            return

        # Se construye un reporte de texto para que también pueda copiarse.
        lineas = [
            f"ESCENARIO: {self.escenario['nombre']}",
            f"Estado de la solución: {formatear_estado(resultado['estado'])}",
            "",
            "INDICADORES GENERALES",
            f"Cobertura global: {formatear_porcentaje(resultado['cobertura_global'])}",
            f"Cobertura ponderada: {formatear_porcentaje(resultado['cobertura_ponderada'])}",
            f"Costo total estimado: {formatear_costo_total(resultado['costo_total'])}",
            f"Tiempo de solución: {formatear_tiempo(resultado['tiempo_solucion'])}",
            f"Variables del modelo: {resultado['numero_variables']}",
            f"Restricciones del modelo: {resultado['numero_restricciones']}",
            f"Rutas utilizadas: {len(resultado['rutas_utilizadas'])}",
            "",
            "COBERTURA POR ZONA",
        ]
        zonas = {zona["id"]: zona for zona in self.escenario["zonas"]}
        for zona_id, cobertura in resultado["cobertura_por_zona"].items():
            nombre = zonas[zona_id]["nombre"]
            lineas.append(f"- {nombre}: {formatear_porcentaje(cobertura)}")

        ayudas = {ayuda["id"]: ayuda for ayuda in self.escenario["tipos_ayuda"]}
        centros = {centro["id"]: centro for centro in self.escenario["centros"]}

        lineas.extend(["", "COBERTURA POR TIPO DE AYUDA"])
        for ayuda_id, cobertura in resultado["cobertura_por_ayuda"].items():
            lineas.append(f"- {ayudas[ayuda_id]['nombre']}: {formatear_porcentaje(cobertura)}")

        lineas.extend(["", "CANTIDADES RECIBIDAS Y DEMANDA ATENDIDA POR ZONA"])
        for zona_id, zona in zonas.items():
            lineas.append(f"{zona['nombre']}:")
            for ayuda_id, demanda in zona["demanda"].items():
                recibida = resultado["demanda_atendida"][zona_id][ayuda_id]
                lineas.append(
                    f"  - {ayudas[ayuda_id]['nombre']}: {recibida} de {demanda} "
                    f"{ayudas[ayuda_id]['unidad']}"
                )

        lineas.extend(["", "CANTIDADES ENVIADAS POR CENTRO"])
        enviados_centro = {}
        for envio in resultado["envios"]:
            clave = (envio["id_centro"], envio["id_ayuda"])
            enviados_centro[clave] = enviados_centro.get(clave, 0) + envio["cantidad"]
        if enviados_centro:
            for (centro_id, ayuda_id), cantidad in enviados_centro.items():
                lineas.append(
                    f"- {centros[centro_id]['nombre']}: {cantidad} "
                    f"{ayudas[ayuda_id]['unidad']} de {ayudas[ayuda_id]['nombre']}"
                )
        else:
            lineas.append("- No se realizaron envíos.")

        lineas.extend(["", "RUTAS UTILIZADAS"])
        lineas.append(
            ", ".join(resultado["rutas_utilizadas"])
            if resultado["rutas_utilizadas"] else "Ninguna"
        )

        lineas.extend(["", "ENVIOS REALIZADOS POR RUTA"])
        if resultado["envios"]:
            for envio in resultado["envios"]:
                lineas.append(
                    f"- {centros[envio['id_centro']]['nombre']} -> "
                    f"{zonas[envio['id_zona']]['nombre']}: "
                    f"{envio['cantidad']} {ayudas[envio['id_ayuda']]['unidad']} "
                    f"({ayudas[envio['id_ayuda']]['nombre']}) por ruta {envio['id_ruta']}"
                )
        else:
            lineas.append("- No se realizaron envíos.")

        lineas.extend(["", "DEMANDA NO ATENDIDA"])
        hubo_pendientes = False
        ayudas = {ayuda["id"]: ayuda for ayuda in self.escenario["tipos_ayuda"]}
        for zona_id, cantidades in resultado["demanda_no_atendida"].items():
            for ayuda_id, cantidad in cantidades.items():
                if cantidad > 1e-7:
                    hubo_pendientes = True
                    lineas.append(
                        f"- {zonas[zona_id]['nombre']}: {cantidad} "
                        f"{ayudas[ayuda_id]['unidad']} de {ayudas[ayuda_id]['nombre']}"
                    )
        if not hubo_pendientes:
            lineas.append("- Toda la demanda fue atendida.")

        lineas.extend(["", "INVENTARIO RESTANTE"])
        for centro_id, cantidades in resultado["inventario_restante"].items():
            centro = next(c for c in self.escenario["centros"] if c["id"] == centro_id)
            lineas.append(f"{centro['nombre']}:")
            for ayuda_id, cantidad in cantidades.items():
                lineas.append(f"  - {ayudas[ayuda_id]['nombre']}: {cantidad}")

        # Muestra el informe debajo de los controles de inicio, sin abrir otra ventana.
        # El usuario puede desplazarse por la página para revisar todos los detalles.
        self.inicio.mostrar_resultados(resultado, lineas, self.escenario)
        self.inicio.panel_resultados.update_idletasks()
        self.inicio.panel_resultados.focus_set()
        self.informar("Optimización finalizada correctamente")

    def adaptar_tablas(self, evento):
        if evento.widget is self:
            for panel in self.paneles_administracion.values():
                panel.ajustar_altura(evento.height)

    def ocultar_mensaje(self):
        if self.temporizador is not None:
            self.after_cancel(self.temporizador)
            self.temporizador = None
        self.mensaje.grid_remove()

    def informar(self, texto, exito=True):
        self.ocultar_mensaje()
        self.mensaje.configure(text=texto, image=icono("confirmar", VERDE) if exito else None,
                               compound="left")
        self.mensaje.grid(row=0, column=0, sticky="ne", padx=12, pady=8)
        if exito:
            self.temporizador = self.after(3000, self.ocultar_mensaje)

    def estado_actual(self):
        if self.escenario is None:
            return "Sin escenario"
        if self.escenario != self.version_inicial:
            return "Cambios sin guardar"
        return "Borrador nuevo" if self.es_borrador else "Cargado"

    def confirmar_salida_del_escenario(self, cerrar=False):
        if self.escenario is None:
            return True
        if self.es_borrador or self.escenario != self.version_inicial:
            respuesta = messagebox.askyesnocancel(
                "Escenario sin guardar",
                "¿Quieres guardar el escenario antes de continuar?\n\n"
                "Sí: guardar.\nNo: descartar.\nCancelar: seguir trabajando.",
                parent=self, default="cancel",
            )
            if respuesta is None:
                return False
            if respuesta:
                return self.guardar_escenario_actual()
            return True
        return cerrar or messagebox.askyesno(
            "Cambiar escenario", "¿Quieres reemplazar el escenario abierto?", parent=self
        )

    def salir(self):
        if self.confirmar_salida_del_escenario(cerrar=True):
            self.destroy()

    def abrir_en_panel(self, escenario, borrador=False):
        self.escenario = escenario
        # La copia permite detectar cambios en los registros editados en memoria.
        self.version_inicial = deepcopy(escenario)
        self.es_borrador = borrador
        self.mostrar_seccion("Inicio")

    def nuevo_escenario(self):
        if self.confirmar_salida_del_escenario():
            self.abrir_en_panel(crear_escenario(), borrador=True)
            self.informar("Nuevo escenario creado")

    def seleccionar_escenario(self):
        ruta_archivo = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar escenario",
            initialdir=self.carpeta_datos,
            filetypes=[("Escenarios JSON", "*.json")],
        )
        if not ruta_archivo:
            return
        if not self.confirmar_salida_del_escenario():
            return

        self.informar("Leyendo y validando el escenario…", exito=False)
        self.update_idletasks()
        try:
            escenario = cargar_escenario(ruta_archivo)
        except ValueError as error:
            self.ocultar_mensaje()
            messagebox.showerror("Error al cargar", f"No se puede cargar el escenario.\n\n{error}", parent=self)
            return
        except OSError:
            self.ocultar_mensaje()
            messagebox.showerror(
                "Error de lectura", "No se pudo abrir el archivo seleccionado.", parent=self
            )
            return

        self.abrir_en_panel(escenario)
        self.informar("Escenario cargado correctamente")

    def guardar_escenario_actual(self):
        if self.escenario is None:
            messagebox.showinfo(
                "Guardar escenario", "Primero crea o carga un escenario.", parent=self
            )
            return False

        ruta_archivo = filedialog.asksaveasfilename(
            parent=self,
            title="Guardar escenario",
            initialdir=self.carpeta_datos,
            defaultextension=".json",
            filetypes=[("Escenarios JSON", "*.json")],
        )
        if not ruta_archivo:
            return False

        try:
            guardar_escenario(self.escenario, ruta_archivo)
        except ValueError as error:
            messagebox.showerror("Error al guardar", f"No se puede guardar el escenario.\n\n{error}", parent=self)
            return False
        except OSError:
            messagebox.showerror(
                "Error de guardado", "No se pudo guardar en la ubicación seleccionada.", parent=self
            )
            return False

        self.abrir_en_panel(self.escenario)
        self.informar("Escenario guardado correctamente")
        return True
