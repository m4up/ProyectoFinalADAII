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


class PanelInicio(ctk.CTkFrame):
    def __init__(self, padre, nuevo, cargar, guardar, editar_nombre):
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
        for texto, comando, simbolo in (
            ("Nuevo escenario", nuevo, "nuevo"), ("Cargar archivo JSON", cargar, "cargar"),
            ("Guardar escenario", guardar, "guardar"), ("Ejecutar optimización", None, "optimizar"),
        ):
            boton = ctk.CTkButton(
                acciones, text=texto, command=comando, width=110, height=39,
                image=icono(simbolo, BLANCO if comando else TEXTO_SECUNDARIO, 17),
                font=("Segoe UI", 14), corner_radius=5, fg_color=VERDE if comando else "#DDE2DB",
                text_color=BLANCO, text_color_disabled="#506055", hover_color=BOSQUE,
                state="normal" if comando else "disabled",
            )
            self.botones.append(boton)
            if simbolo == "guardar":
                self.boton_guardar = boton

        self.nota_motor = etiqueta(
            self, "Motor de optimización pendiente de integración",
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
        resumen = ctk.CTkFrame(self, fg_color=BLANCO, corner_radius=6)
        resumen.grid(row=7, sticky="ew", pady=(14, 0))
        etiqueta(resumen, "Resumen del escenario", 19, True).pack(anchor="w", padx=16, pady=(12, 2))
        self.detalle = etiqueta(resumen, "", 15)
        self.detalle.pack(fill="x", padx=16, pady=(2, 14))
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
        for texto in (self.subtitulo, self.nota_motor, self.detalle, self.texto_aviso):
            texto.configure(wraplength=max(90, ancho - 75))
        self.nombre.configure(wraplength=max(90, ancho - 170))

    def actualizar(self, escenario, estado):
        abierto = escenario is not None
        estado_boton = "normal" if abierto else "disabled"
        fondo_boton = VERDE if abierto else "#DDE2DB"
        tinta_icono = BLANCO if abierto else TEXTO_SECUNDARIO
        self.boton_guardar.configure(
            state=estado_boton, fg_color=fondo_boton, image=icono("guardar", tinta_icono, 17),
        )
        self.boton_editar_nombre.configure(
            state=estado_boton, fg_color=fondo_boton, image=icono("editar", tinta_icono, 15),
        )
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

        if escenario is None:
            self.detalle.configure(text="Crea un escenario o carga un archivo JSON para consultar sus datos.")
            return

        activos = sum(centro["activo"] for centro in escenario["centros"])
        no_bloqueadas = len(escenario["rutas"]) - bloqueadas
        try:
            validar_escenario(escenario)
            validacion = "Datos válidos"
        except ValueError as error:
            validacion = str(error)
        self.detalle.configure(text=(
            f"{escenario['nombre']} · {estado}\n"
            f"Centros activos: {activos}   ·   Inactivos: {len(escenario['centros']) - activos}\n"
            f"Rutas no bloqueadas: {no_bloqueadas}   ·   Bloqueadas: {bloqueadas}\n"
            f"Validación: {validacion}\nOptimización: pendiente de integración"
        ))
