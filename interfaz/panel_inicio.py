"""Construye el panel de inicio con el estado del escenario, acciones principales e indicadores generales."""

from copy import deepcopy
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import customtkinter as ctk
from PIL import Image

from logica.escenario import validar_escenario


BOSQUE = "#20352F"
VERDE = "#38654D"
CREMA = "#F3F4EE"
BLANCO = "#FFFFFF"
AMBAR = "#D8A04F"
TEXTO_SECUNDARIO = "#506258"
TITULO_FORMAL = "Sistema de Optimización para la Distribución de Ayudas Humanitarias"
RECURSOS = Path(__file__).resolve().parents[1] / "recursos"


@lru_cache(maxsize=48)
def icono(nombre, color=BLANCO, tamano=20):
    """Colorea el trazo del PNG. Si falta, el control conserva su texto."""
    try:
        with Image.open(RECURSOS / f"{nombre}.png") as original:
            imagen = Image.new("RGBA", original.size, color)
            imagen.putalpha(original.convert("RGBA").getchannel("A"))
        return ctk.CTkImage(light_image=imagen, size=(tamano, tamano))
    except OSError:
        return None


def etiqueta(padre, texto, tamano=15, negrita=False, color=BOSQUE, **opciones):
    fuente = ctk.CTkFont("Segoe UI", tamano, weight="bold" if negrita else "normal")
    return ctk.CTkLabel(
        padre, text=texto, text_color=color, font=fuente, anchor="w",
        justify="left", **opciones,
    )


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


def formatear_costo_total(costo):
    if costo is None:
        return "No disponible"
    return f"{formatear_costo_cop(round(costo, 2))} COP"


def formatear_porcentaje(valor):
    if valor is None:
        return "No aplica"
    porcentaje = f"{valor * 100:.2f}".replace(".", ",")
    return f"{porcentaje} %"


def formatear_tiempo(tiempo):
    if tiempo is None:
        return "—"
    segundos = f"{tiempo:.3f}".replace(".", ",")
    return f"{segundos} s"


def formatear_estado(estado):
    if estado == "optima":
        return "Óptima"
    if estado == "sin_solucion":
        return "Sin solución"
    return estado.replace("_", " ").capitalize()


def _configurar_boton_accion(boton, simbolo, habilitado, tamano=17):
    boton.configure(
        state="normal" if habilitado else "disabled",
        fg_color=VERDE if habilitado else "#DDE2DB",
        image=icono(simbolo, BLANCO if habilitado else TEXTO_SECUNDARIO, tamano),
    )


class PanelInicio(ctk.CTkFrame):
    """Presenta el estado del escenario y permite crear, cargar, guardar y optimizar."""
    def __init__(self, padre, nuevo, cargar, guardar, editar_nombre, optimizar):
        super().__init__(padre, fg_color=CREMA, corner_radius=0)
        self.grid_columnconfigure(0, weight=1)
        etiqueta(self, "Panel de control", 34, True).grid(row=0, sticky="w")
        self.subtitulo = etiqueta(self, TITULO_FORMAL, color=TEXTO_SECUNDARIO)
        self.subtitulo.grid(row=1, sticky="ew", pady=(2, 20))

        ficha = ctk.CTkFrame(self, fg_color="#E5EBE3", corner_radius=6)
        ficha.grid(row=2, sticky="ew")
        ficha.grid_columnconfigure(0, weight=1)
        self.estado = etiqueta(ficha, "", 13, True, VERDE)
        self.estado.grid(row=0, padx=18, pady=(10, 0), sticky="w")
        self.nombre = etiqueta(ficha, "", 22, True)
        self.nombre.grid(row=1, column=0, padx=(18, 8), pady=(0, 12), sticky="ew")
        self.boton_editar_nombre = ctk.CTkButton(
            ficha, text="Editar nombre", width=112, height=30, command=editar_nombre,
            font=("Segoe UI", 13), fg_color=VERDE, hover_color=BOSQUE, text_color=BLANCO,
            text_color_disabled=TEXTO_SECUNDARIO,
        )
        self.boton_editar_nombre.grid(row=1, column=1, padx=(0, 18), pady=(0, 12), sticky="e")

        acciones = ctk.CTkFrame(self, fg_color="transparent")
        acciones.grid(row=3, sticky="ew", pady=(16, 10))
        self.botones = []
        self.boton_optimizar = None
        self.optimizando = False
        for texto, comando, simbolo in (
            ("Nuevo escenario", nuevo, "nuevo"), ("Cargar archivo JSON", cargar, "cargar"),
            ("Guardar escenario", guardar, "guardar"), ("Ejecutar optimización", optimizar, "optimizar"),
        ):
            boton = ctk.CTkButton(
                acciones, text=texto, command=comando, width=110, height=39,
                image=icono(simbolo, BLANCO if comando else TEXTO_SECUNDARIO, 17),
                font=("Segoe UI", 14), corner_radius=5, fg_color=VERDE,
                text_color=BLANCO, text_color_disabled="#506055", hover_color=BOSQUE,
            )
            self.botones.append(boton)
            if simbolo == "guardar":
                self.boton_guardar = boton
            if simbolo == "optimizar":
                self.boton_optimizar = boton
                _configurar_boton_accion(boton, "optimizar", False)

        self.nota_motor = etiqueta(
            self, "Abre un escenario válido para optimizar",
            13, color=TEXTO_SECUNDARIO,
        )
        self.nota_motor.grid(row=4, sticky="ew", pady=(0, 16))

        indicadores = ctk.CTkFrame(self, fg_color="transparent")
        indicadores.grid(row=5, sticky="ew")
        self.tarjetas = []
        self.valores = {}
        for clave, titulo in (
            ("centros", "Centros"), ("zonas", "Zonas afectadas"),
            ("tipos_ayuda", "Tipos de ayuda"), ("rutas", "Rutas"),
        ):
            tarjeta = ctk.CTkFrame(indicadores, fg_color=BLANCO, corner_radius=6)
            etiqueta(tarjeta, titulo, 14, color=TEXTO_SECUNDARIO,
                     image=icono(clave, VERDE), compound="left", padx=4).pack(
                anchor="w", padx=14, pady=(10, 0)
            )
            valor = etiqueta(tarjeta, "", 30, True)
            valor.pack(anchor="w", padx=14, pady=(0, 9))
            self.tarjetas.append(tarjeta)
            self.valores[clave] = valor

        self.aviso = ctk.CTkFrame(
            self, fg_color="#FBF1DF", border_color=AMBAR, border_width=1, corner_radius=5
        )
        self.aviso.grid(row=6, sticky="ew", pady=(12, 0))
        self.texto_aviso = etiqueta(
            self.aviso, "", 15, True, "#77501E", image=icono("aviso", "#77501E"),
            compound="left", padx=5,
        )
        self.texto_aviso.pack(anchor="w", padx=16, pady=8)
        # Aquí se mostrarán los resultados cuando el usuario ejecute la optimización.
        # El panel permanece oculto hasta que exista una solución.
        self.escenario_resultados = None
        self.panel_resultados = ctk.CTkFrame(self, fg_color=BLANCO, corner_radius=8)
        self.panel_resultados.grid_columnconfigure(0, weight=1)
        self.panel_resultados.grid_remove()
        self.resultado_titulo = etiqueta(self.panel_resultados, "Resultado de la optimización", 22, True)
        self.resultado_titulo.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 3))
        self.resultado_estado = etiqueta(self.panel_resultados, "", 14, True, VERDE)
        self.resultado_estado.grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))

        # Indicadores principales para entender rápidamente cómo quedó la distribución.
        self.tarjetas_resultado = ctk.CTkFrame(self.panel_resultados, fg_color="transparent")
        self.tarjetas_resultado.grid(row=2, column=0, sticky="ew", padx=10)
        self.tarjetas_resultado.grid_columnconfigure((0, 1, 2), weight=1, uniform="resultado")
        self.valores_resultado = {}
        for columna, (clave, titulo) in enumerate((
            ("cobertura", "Cobertura global"),
            ("costo", "Costo de transporte"),
            ("tiempo", "Tiempo de solución"),
        )):
            tarjeta = ctk.CTkFrame(self.tarjetas_resultado, fg_color="#F1F4EF", corner_radius=6)
            tarjeta.grid(row=0, column=columna, sticky="ew", padx=4, pady=4)
            etiqueta(tarjeta, titulo, 12, color=TEXTO_SECUNDARIO).pack(anchor="w", padx=10, pady=(9, 2))
            valor = etiqueta(tarjeta, "—", 20, True)
            valor.pack(anchor="w", padx=10, pady=(0, 9))
            self.valores_resultado[clave] = valor

        etiqueta(self.panel_resultados, "Detalle de la distribución", 17, True).grid(
            row=3, column=0, sticky="w", padx=16, pady=(14, 5)
        )
        self.texto_resultados = ctk.CTkTextbox(
            self.panel_resultados, height=390, wrap="word", font=("Segoe UI", 13),
            fg_color="#F8F9F6", text_color=BOSQUE, border_width=1,
            border_color="#DDE4DA",
        )
        # Los títulos del informe se resaltan para separar visualmente cada sección.
        # CTkTextbox permite cambiar el color de las etiquetas, pero no su fuente.
        # La fuente general ya se define al crear el cuadro de texto.
        self.texto_resultados.tag_config(
            "titulo_seccion", foreground=VERDE
        )
        self.texto_resultados.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 14))
        self.columnas = 0
        self.ancho_anterior = 0
        self.organizar(2)
        self.bind("<Configure>", self.adaptar_ancho)

    def organizar(self, columnas):
        if columnas == self.columnas:
            return
        for grupo in (self.botones, self.tarjetas):
            contenedor = grupo[0].master
            for indice, elemento in enumerate(grupo):
                contenedor.grid_columnconfigure(
                    indice, weight=int(indice < columnas), uniform="celda" if indice < columnas else ""
                )
                fila, columna = divmod(indice, columnas)
                elemento.grid(row=fila, column=columna, sticky="ew", padx=3, pady=3)
        self.columnas = columnas

    def adaptar_ancho(self, evento):
        escala = max(1, self.winfo_fpixels("1i") / 96)
        ancho = int(evento.width / escala)
        if ancho < 60 or ancho == self.ancho_anterior:
            return
        self.ancho_anterior = ancho
        if ancho >= 800:
            columnas = 4
        elif ancho >= 400:
            columnas = 2
        else:
            columnas = 1
        self.organizar(columnas)
        for texto in (self.subtitulo, self.nota_motor, self.texto_aviso):
            texto.configure(wraplength=max(90, ancho - 75))
        self.nombre.configure(wraplength=max(90, ancho - 170))

    def actualizar(self, escenario, estado):
        if self.escenario_resultados is not None and escenario != self.escenario_resultados:
            self.panel_resultados.grid_remove()
            self.escenario_resultados = None

        abierto = escenario is not None
        _configurar_boton_accion(self.boton_guardar, "guardar", abierto)
        _configurar_boton_accion(self.boton_editar_nombre, "editar", abierto, tamano=15)
        self.estado.configure(text=estado)
        self.nombre.configure(text=escenario["nombre"] if escenario else "Ningún escenario abierto")
        for clave, indicador in self.valores.items():
            indicador.configure(text=str(len(escenario[clave])) if escenario else "—")
        bloqueadas = sum(ruta["bloqueada"] for ruta in escenario["rutas"]) if escenario else 0
        if bloqueadas:
            texto = "1 ruta bloqueada" if bloqueadas == 1 else f"{bloqueadas} rutas bloqueadas"
            self.texto_aviso.configure(text=f"{texto}. Las rutas bloqueadas no podrán usarse para envíos.")
            self.aviso.grid()
        else:
            self.aviso.grid_remove()

        self.actualizar_optimizacion(escenario)

    def actualizar_optimizacion(self, escenario):
        habilitado = False
        if self.optimizando:
            texto = "Optimización en curso…"
        elif escenario is None:
            texto = "Abre un escenario válido para optimizar"
        else:
            try:
                validar_escenario(escenario)
            except ValueError:
                texto = "Corrige los datos del escenario para poder optimizar"
            else:
                habilitado = True
                texto = "Motor de optimización disponible"

        _configurar_boton_accion(self.boton_optimizar, "optimizar", habilitado)
        self.nota_motor.configure(text=texto)

    def mostrar_resultados(self, resultado, lineas, escenario):
        """Despliega un resultado vinculado a la versión del escenario calculada."""
        self.escenario_resultados = deepcopy(escenario)
        # Actualiza los tres indicadores destacados de la solución.
        self.valores_resultado["cobertura"].configure(
            text=formatear_porcentaje(resultado.get("cobertura_global"))
        )
        self.valores_resultado["costo"].configure(
            text=formatear_costo_total(resultado.get("costo_total"))
        )
        self.valores_resultado["tiempo"].configure(
            text=formatear_tiempo(resultado.get("tiempo_solucion"))
        )

        estado = formatear_estado(resultado.get("estado", "desconocido"))
        self.resultado_estado.configure(text=f"Estado de la solución: {estado}")

        # Inserta el informe línea por línea para destacar los títulos de cada sección.
        self.texto_resultados.configure(state="normal")
        self.texto_resultados.delete("1.0", "end")
        for linea in lineas:
            if linea and linea.isupper() and len(linea) > 3:
                self.texto_resultados.insert("end", linea + "\n", "titulo_seccion")
            else:
                self.texto_resultados.insert("end", linea + "\n")
        self.texto_resultados.configure(state="disabled")
        self.panel_resultados.grid(row=7, column=0, sticky="ew", pady=(16, 4))
