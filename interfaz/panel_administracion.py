"""Contiene controles reutilizables para formularios, selectores de entidades, tablas y ventanas de diálogo."""

from tkinter import Label, StringVar, messagebox, ttk
from tkinter.font import Font

import customtkinter as ctk

from .panel_inicio import BLANCO, BOSQUE, CREMA, TEXTO_SECUNDARIO, VERDE, etiqueta, icono


VERDE_CLARO = "#E4ECE1"
BORDE = "#D7E0D6"
DESHABILITADO = "#EBEEEA"
ACCIONES = (
    (VERDE, BLANCO, BOSQUE),
    ("#E9F0E7", BOSQUE, "#DAE7DA"),
    ("#F6E8E5", "#843B35", "#EED9D5"),
)


def leer_numero(texto, campo):
    numero = texto.strip().replace(",", ".")
    try:
        return int(numero) if numero.isdecimal() else float(numero)
    except ValueError:
        raise ValueError(f"Ingresa un valor numérico para {campo}.") from None


def entrada_formulario(padre, ejemplo):
    return ctk.CTkEntry(padre, placeholder_text=ejemplo, border_color=BORDE,
                        fg_color=BLANCO, height=34, font=("Segoe UI", 14))


def opciones_entidades(registros, con_peso=False):
    opciones = {}
    for registro in registros:
        base = f"{registro['id']} — {registro['nombre']}"
        if con_peso:
            base += f" (peso {registro['peso']})"
        texto = base
        sufijo = 2
        while texto in opciones:
            texto = f"{base} ({sufijo})"
            sufijo += 1
        opciones[texto] = registro
    return opciones


class SelectorEntidades(ctk.CTkComboBox):
    """Selector reutilizable que muestra entidades y conserva sus identificadores."""
    def __init__(self, padre, registros, aviso, command=None):
        self.aviso = aviso
        self.opciones = opciones_entidades(registros)
        super().__init__(
            padre, values=list(self.opciones), state="readonly", command=command,
            height=34, border_color=BORDE, fg_color=BLANCO, button_color=VERDE,
            font=("Segoe UI", 14), dropdown_font=("Segoe UI", 13),
        )
        self.set(aviso)

    def entidad(self):
        return self.opciones.get(self.get())

    def fijar(self, identificador):
        for texto, entidad in self.opciones.items():
            if entidad["id"] == identificador:
                self.set(texto)
                self.configure(state="disabled")
                return

        raise StopIteration

    def cargar_opciones(self, registros, aviso_vacio, conservar=False):
        anterior = self.get() if conservar else None
        self.opciones = opciones_entidades(registros)
        self.configure(values=list(self.opciones), state="readonly")
        if anterior in self.opciones:
            self.set(anterior)
        else:
            self.set(self.aviso if self.opciones else aviso_vacio)
        if not self.opciones:
            self.configure(state="disabled")


def crear_dialogo(app, titulo, descripcion):
    ventana = ctk.CTkToplevel(app, fg_color=CREMA)
    ventana.withdraw()
    ventana.title(f"Red de Ayuda — {titulo}")
    ventana.transient(app)
    ventana.grid_columnconfigure(0, weight=1)
    ventana.grid_rowconfigure(0, weight=1)
    ficha = ctk.CTkScrollableFrame(
        ventana, fg_color=CREMA, corner_radius=0, scrollbar_button_color=BORDE,
        scrollbar_button_hover_color="#A8BAAB",
    )
    ficha.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 2))
    ficha.grid_columnconfigure(0, weight=1)
    etiqueta(ficha, titulo, 25, True).grid(row=0, sticky="w", padx=12)
    etiqueta(ficha, descripcion, 13, color=TEXTO_SECUNDARIO,
             wraplength=350).grid(row=1, sticky="w", padx=12, pady=(0, 6))
    return ventana, ficha


def botones_dialogo(ventana, texto, aplicar):
    botones = ctk.CTkFrame(ventana, fg_color="transparent")
    botones.grid(row=1, column=0, sticky="ew", padx=19, pady=(3, 12))
    principal = ctk.CTkButton(botones, text=texto, fg_color=VERDE, hover_color=BOSQUE,
                              text_color=BLANCO, text_color_disabled=TEXTO_SECUNDARIO,
                              command=aplicar)
    principal.pack(side="right")
    ctk.CTkButton(botones, text="Cancelar", width=85, command=ventana.destroy,
                  fg_color=BLANCO, text_color=BOSQUE, hover_color=VERDE_CLARO).pack(side="right", padx=8)
    ventana.bind("<Escape>", lambda _: ventana.destroy())
    return botones, principal


def habilitar_accion_de_pareja(boton, primero, segundo):
    habilitado = primero.entidad() is not None and segundo.entidad() is not None
    boton.configure(state="normal" if habilitado else "disabled",
                    fg_color=VERDE if habilitado else DESHABILITADO)


def crear_tabla(padre, columnas):
    estilo = ttk.Style(padre)
    # El tema clam permite dibujar nuestros encabezados y barras en Windows.
    if "clam" in estilo.theme_names() and estilo.theme_use() != "clam":
        estilo.theme_use("clam")
    escala = padre.winfo_fpixels("1i") / 96
    estilo.configure("RedAyuda.Treeview", background=BLANCO, fieldbackground=BLANCO,
                     foreground=BOSQUE, borderwidth=0, rowheight=round(36 * escala),
                     font=("Segoe UI", 11))
    estilo.map("RedAyuda.Treeview", background=[("selected", VERDE)],
               foreground=[("selected", BLANCO)])
    estilo.configure("RedAyuda.Treeview.Heading", background=VERDE_CLARO, foreground=BOSQUE,
                     font=("Segoe UI", 11, "bold"), padding=(8, 8), relief="flat")
    estilo.map("RedAyuda.Treeview.Heading", background=[("active", VERDE_CLARO)])
    for orientacion in ("Horizontal", "Vertical"):
        estilo.configure(f"RedAyuda.{orientacion}.TScrollbar", background=BORDE,
                         troughcolor=CREMA, bordercolor=CREMA, arrowcolor=TEXTO_SECUNDARIO,
                         lightcolor=BORDE, darkcolor=BORDE)

    claves = [clave for clave, _, _ in columnas]
    tabla = ttk.Treeview(padre, columns=claves, show="headings", height=6,
                         selectmode="browse", style="RedAyuda.Treeview")
    for clave, titulo, ancho in columnas:
        minimo = max(1, round(ancho * escala))
        tabla.heading(clave, text=titulo, anchor="w")
        tabla.column(clave, width=minimo, minwidth=minimo,
                     stretch=clave in ("nombre", "centro", "zona", "ayuda", "unidad"), anchor="w")
    tabla.tag_configure("par", background=BLANCO)
    tabla.tag_configure("impar", background="#F1F5EF")
    tabla.grid(row=0, column=0, sticky="nsew")
    padre.grid_columnconfigure(0, weight=1)
    padre.grid_rowconfigure(0, weight=1)
    for vertical in (False, True):
        eje = "Vertical" if vertical else "Horizontal"
        vista = tabla.yview if vertical else tabla.xview
        barra = ttk.Scrollbar(padre, orient=eje.lower(), command=vista,
                              style=f"RedAyuda.{eje}.TScrollbar")
        barra.grid(row=0 if vertical else 1, column=1 if vertical else 0,
                   sticky="ns" if vertical else "ew")

        def actualizar_barra(inicio, fin, control=barra):
            control.set(inicio, fin)
            if float(inicio) <= 0 and float(fin) >= 1:
                control.grid_remove()
            else:
                control.grid()

        tabla.configure(**{"yscrollcommand" if vertical else "xscrollcommand": actualizar_barra})
    return tabla


class PanelAdministracion(ctk.CTkFrame):
    """Presentación compartida por los paneles de administración del escenario."""
    clave_marca = None
    texto_busqueda = "Buscar por ID o nombre"
    mensaje_alta_bloqueada = ""

    def __init__(self, padre, aplicacion):
        super().__init__(padre, fg_color=CREMA)
        self.app = aplicacion
        self.grid_columnconfigure(0, weight=1)
        self.titulo = etiqueta(self, self.titulo_panel, 32, True)
        self.titulo.grid(row=0, sticky="ew")
        # Tk mide el ancho real en píxeles y permite que la etiqueta crezca al envolver el texto.
        self.descripcion = Label(
            self, text=self.descripcion_panel, background=CREMA, foreground=TEXTO_SECUNDARIO,
            font=("Segoe UI", 11), anchor="w", justify="left", width=1, wraplength=300,
            padx=0, pady=2, borderwidth=0, highlightthickness=0,
        )
        self.descripcion.bind("<Configure>", self.ajustar_descripcion)
        self.descripcion.grid(row=1, sticky="ew", pady=(0, 14))

        ficha = ctk.CTkFrame(self, fg_color=VERDE_CLARO, corner_radius=6)
        ficha.grid(row=2, sticky="ew", pady=(0, 12))
        ficha.grid_columnconfigure(0, weight=1)
        etiqueta(ficha, "Escenario actual", 12, color=TEXTO_SECUNDARIO).grid(
            row=0, column=0, sticky="w", padx=12, pady=(6, 0)
        )
        self.nombre_escenario = etiqueta(ficha, "", 15, True)
        self.nombre_escenario.grid(row=1, column=0, padx=12, pady=(0, 6), sticky="ew")
        self.estado = etiqueta(ficha, "", 13, True, VERDE)
        self.estado.grid(row=1, column=1, padx=12, pady=(0, 6), sticky="e")

        tarjetas = ctk.CTkFrame(self, fg_color="transparent")
        tarjetas.grid(row=3, sticky="ew", pady=(0, 14))
        self.indicadores = []
        for i, texto in enumerate(self.nombres_indicadores):
            tarjetas.grid_columnconfigure(i, weight=1, uniform="indicadores")
            tarjeta = ctk.CTkFrame(tarjetas, fg_color=BLANCO, border_width=1,
                                   border_color=BORDE, corner_radius=6)
            tarjeta.grid(row=0, column=i, sticky="ew", padx=(0, 6) if i < 2 else 0)
            etiqueta(tarjeta, texto, 13, color=TEXTO_SECUNDARIO).pack(anchor="w", padx=10, pady=(5, 0))
            cantidad = etiqueta(tarjeta, "0", 27, True, (BOSQUE, VERDE, TEXTO_SECUNDARIO)[i])
            cantidad.pack(anchor="w", padx=10, pady=(0, 6))
            self.indicadores.append(cantidad)

        tarjeta = ctk.CTkFrame(self, fg_color=BLANCO, border_width=1, border_color=BORDE, corner_radius=6)
        tarjeta.grid(row=4, sticky="ew")
        tarjeta.grid_columnconfigure(0, weight=1)
        etiqueta(tarjeta, self.titulo_tabla, 17, True).grid(row=0, sticky="w", padx=12, pady=(9, 3))
        barra = ctk.CTkFrame(tarjeta, fg_color="transparent")
        barra.grid(row=1, sticky="ew", padx=12, pady=(0, 9))
        barra.grid_columnconfigure(0, weight=1)
        botones = ctk.CTkFrame(barra, fg_color="transparent")
        botones.grid(row=0, column=0, sticky="w")
        self.botones = []
        for i, (texto, simbolo, comando) in enumerate((
            ("Agregar", "nuevo", self.formulario),
            ("Editar", "editar", lambda: self.formulario(editar=True)),
            ("Eliminar", "eliminar", self.eliminar),
        )):
            fondo, color, hover = ACCIONES[i]
            boton = ctk.CTkButton(botones, text=texto, image=icono(simbolo, color, 15),
                                  width=78, height=34, fg_color=fondo, text_color=color,
                                  hover_color=hover, command=comando, font=("Segoe UI", 13))
            boton.grid(row=0, column=i, padx=(0, 5))
            self.botones.append((boton, simbolo, fondo, color))

        self.busqueda = StringVar(master=self)
        self.entrada_busqueda = ctk.CTkEntry(
            barra, textvariable=self.busqueda, width=172, border_color=BORDE,
            font=("Segoe UI", 13),
        )
        # La etiqueta permanece visible mientras se escribe.
        self.etiqueta_busqueda = etiqueta(barra, self.texto_busqueda, 12, color=TEXTO_SECUNDARIO)
        self.etiqueta_busqueda.grid(row=0, column=1, sticky="e", padx=(6, 8))
        self.entrada_busqueda.grid(row=0, column=2, sticky="e")

        marco_tabla = ctk.CTkFrame(tarjeta, fg_color=BLANCO)
        marco_tabla.grid(row=2, sticky="ew", padx=12)
        self.tabla = crear_tabla(marco_tabla, self.columnas)
        self.filas_disponibles = 6
        self.tabla.bind("<<TreeviewSelect>>", self.actualizar_acciones)
        self.pie = etiqueta(tarjeta, "", 13, color=TEXTO_SECUNDARIO)
        self.pie.grid(row=3, sticky="ew", padx=12, pady=(5, 8))
        self.nota = etiqueta(self, "Los cambios se aplican en memoria. Guarda el JSON desde Inicio.",
                             13, color=TEXTO_SECUNDARIO)
        self.nota.grid(row=5, sticky="ew", pady=(6, 0))
        self.escenario_anterior = None
        self.ancho_anterior = 0
        self.busqueda.trace_add("write", self.filtrar)
        self.bind("<Configure>", self.adaptar_ancho)

    def adaptar_ancho(self, evento):
        escala = max(1, self.winfo_fpixels("1i") / 96)
        ancho = int(evento.width / escala)
        if ancho < 60 or ancho == self.ancho_anterior:
            return
        self.ancho_anterior = ancho
        for texto in (self.titulo, self.pie, self.nota):
            texto.configure(wraplength=max(100, ancho - 26))
        self.nombre_escenario.configure(wraplength=max(100, ancho - 178))
        if ancho < 640:
            self.etiqueta_busqueda.grid(row=1, column=0, sticky="w", padx=0, pady=(5, 0))
            self.entrada_busqueda.grid(row=2, column=0, columnspan=3, sticky="ew")
        else:
            self.etiqueta_busqueda.grid(row=0, column=1, sticky="e", padx=(6, 8), pady=0)
            self.entrada_busqueda.grid(row=0, column=2, columnspan=1, sticky="e")

    def ajustar_descripcion(self, evento):
        ancho = max(1, evento.width)
        if int(self.descripcion.cget("wraplength")) != ancho:
            self.descripcion.configure(wraplength=ancho)

    def registros(self):
        if self.app.escenario is None:
            return []
        return self.app.escenario[self.clave_lista]

    def ajustar_altura(self, alto_ventana):
        escala = max(1, self.winfo_fpixels("1i") / 96)
        alto_para_filas = alto_ventana / escala - 350
        filas = max(3, min(12, int(alto_para_filas // 36)))
        if filas != self.filas_disponibles:
            self.filas_disponibles = filas
            self.ajustar_filas_visibles(len(self.tabla.get_children()))

    def ajustar_filas_visibles(self, cantidad):
        self.tabla.configure(height=max(2, min(self.filas_disponibles, cantidad)))

    def actualizar(self):
        escenario = self.app.escenario
        if escenario is not self.escenario_anterior:
            self.escenario_anterior = escenario
            self.busqueda.set("")
        nombre = escenario["nombre"] if escenario is not None else "Ningún escenario abierto"
        self.nombre_escenario.configure(text=nombre)
        self.estado.configure(text=self.app.estado_actual())
        for indicador, valor in zip(self.indicadores, self.conteos(self.registros())):
            indicador.configure(text=str(valor))
        self.entrada_busqueda.configure(state="normal" if escenario is not None else "disabled")
        self.filtrar()

    def filtrar(self, *_):
        seleccion = self.tabla.selection()
        filas = self.tabla.get_children()
        if filas:
            self.tabla.delete(*filas)
        consulta = self.busqueda.get().strip().casefold()
        registros = self.registros()
        visibles = [registro for registro in registros
                    if self.coincide_busqueda(registro, consulta)]
        for i, registro in enumerate(visibles):
            self.tabla.insert("", "end", iid=registro["id"], values=self.valores_fila(registro),
                              tags=("par" if i % 2 == 0 else "impar",))
        self.ajustar_columna_id(visibles)
        if seleccion and self.tabla.exists(seleccion[0]):
            self.tabla.selection_set(seleccion[0])
        self.ajustar_filas_visibles(len(visibles))
        if self.app.escenario is None:
            texto = "Crea o carga un escenario en Inicio."
        elif not registros:
            texto = self.mensaje_sin_registros()
        elif not visibles:
            texto = "No hay coincidencias para esta búsqueda."
        else:
            texto = f"{len(visibles)} de {len(registros)} registros"
        if registros and self.mensaje_alta_bloqueada and not self.puede_agregar():
            texto += f"\n{self.mensaje_alta_bloqueada}"
        self.pie.configure(text=texto)
        self.actualizar_acciones()

    def coincide_busqueda(self, registro, consulta):
        return consulta in registro["id"].casefold() or consulta in registro["nombre"].casefold()

    def ajustar_columna_id(self, registros):
        for clave, _, ancho_base in self.columnas:
            if clave == "id":
                fuente = Font(root=self.tabla, family="Segoe UI", size=11)
                escala = self.winfo_fpixels("1i") / 96
                texto_mas_ancho = max((fuente.measure(registro["id"]) for registro in registros), default=0)
                ancho = max(round(ancho_base * escala), texto_mas_ancho + round(18 * escala))
                self.tabla.column("id", width=ancho, minwidth=ancho)
                break

    def mensaje_sin_registros(self):
        return self.mensaje_vacio

    def puede_agregar(self):
        return self.app.escenario is not None

    def actualizar_acciones(self, evento=None):
        for i, (boton, simbolo, fondo, color) in enumerate(self.botones):
            habilitado = self.puede_agregar() if i == 0 else bool(self.tabla.selection())
            tinta = color if habilitado else TEXTO_SECUNDARIO
            boton.configure(state="normal" if habilitado else "disabled",
                            fg_color=fondo if habilitado else DESHABILITADO,
                            text_color_disabled=TEXTO_SECUNDARIO, image=icono(simbolo, tinta, 15))

    def seleccionado(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            return None

        id_seleccionado = seleccion[0]
        for registro in self.registros():
            if registro["id"] == id_seleccionado:
                return registro

        return None

    def cambios_aplicados(self):
        self.actualizar()
        self.app.inicio.actualizar(self.app.escenario, self.app.estado_actual())

    def eliminar(self):
        registro = self.seleccionado()
        if registro is None or not messagebox.askyesno(
            "Eliminar registro", f"¿Eliminar «{registro.get('nombre', registro['id'])}»?", parent=self.app
        ):
            return
        try:
            self.eliminar_registro(self.app.escenario, registro["id"])
        except ValueError as error:
            messagebox.showerror("Registro relacionado con otros datos", str(error), parent=self.app)
            return
        self.cambios_aplicados()

    def formulario(self, editar=False):
        registro = self.seleccionado() if editar else None
        if (editar and registro is None) or (not editar and not self.puede_agregar()):
            return

        titulo = f"Editar {self.nombre_registro}" if editar else self.titulo_nuevo
        ventana, ficha = crear_dialogo(self.app, titulo, self.descripcion_formulario)
        entradas = {}
        for i, (clave, texto, ejemplo) in enumerate(self.campos, start=2):
            etiqueta(ficha, texto, 14, True).grid(row=i*2, sticky="w", padx=12, pady=(5, 0))
            valor = str(registro[clave]) if editar else ""
            entrada = self.crear_entrada(ficha, clave, ejemplo, valor)
            entrada.grid(row=i*2+1, sticky="ew", padx=12)
            if editar and clave == "id":
                entrada.configure(state="disabled")
            entradas[clave] = entrada

        if not editar:
            self.opciones_de_alta(ficha, entradas)
        fila = len(self.campos)*2+4
        marca = None
        if self.clave_marca:
            opciones = ctk.CTkFrame(ficha, fg_color=VERDE_CLARO)
            opciones.grid(row=fila, sticky="ew", padx=12, pady=(10, 4))
            marca = ctk.CTkCheckBox(opciones, text=self.texto_marca, text_color=BOSQUE,
                                    fg_color=VERDE, hover_color=BOSQUE, font=("Segoe UI", 14))
            marca.pack(anchor="w", padx=12, pady=(8, 0))
            etiqueta(opciones, self.ayuda_marca, 13, color=TEXTO_SECUNDARIO,
                     wraplength=330).pack(anchor="w", padx=12, pady=(0, 7))
            marcada = registro[self.clave_marca] if editar else self.marca_inicial
            if marcada:
                marca.select()
        etiqueta(ficha, "Aplica los cambios en memoria. Guarda el JSON desde Inicio.",
                 12, color=TEXTO_SECUNDARIO, wraplength=350).grid(row=fila+1, sticky="w", padx=12, pady=4)

        def aplicar():
            valores = {clave: entrada.get() for clave, entrada in entradas.items()}
            for clave in ("id", "nombre"):
                valores[clave] = valores[clave].strip()
            if editar:
                valores["id"] = registro["id"]
            try:
                marcada = marca is not None and bool(marca.get())
                self.aplicar_registro(valores, marcada, editar)
            except ValueError as error:
                messagebox.showerror("Revisa los datos", str(error), parent=ventana)
                return
            ventana.destroy()
            self.cambios_aplicados()

        botones, _ = botones_dialogo(ventana, "Guardar cambios" if editar else self.texto_registrar, aplicar)
        self.app.mostrar_dialogo(ventana, entradas["nombre" if editar else "id"], ficha, botones)

    def opciones_de_alta(self, ficha, entradas):
        """Los paneles pueden agregar un selector antes de los campos de alta."""

    def crear_entrada(self, padre, clave, ejemplo, valor):
        entrada = entrada_formulario(padre, ejemplo)
        if valor:
            entrada.insert(0, valor)
        return entrada
