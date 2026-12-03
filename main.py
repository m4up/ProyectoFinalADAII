"""Punto de entrada de la aplicación Red de Ayuda."""

from interfaz.interfaz_principal import InterfazPrincipal


def main():
    # Se crea la ventana principal y se inicia el ciclo de eventos de Tkinter.
    aplicacion = InterfazPrincipal()
    aplicacion.mainloop()


# Evita iniciar la interfaz cuando este archivo se importa desde otro módulo.
if __name__ == "__main__":
    main()
