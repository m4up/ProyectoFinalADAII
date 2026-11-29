from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from logica.archivos_json import cargar_escenario, guardar_escenario
from logica.escenario import crear_escenario, renombrar_escenario, validar_escenario


DATOS = Path(__file__).resolve().parents[1] / "datos"
INSTANCIAS = {
    "instancia_pequena.json": (3, 5, 3),
    "instancia_mediana.json": (5, 10, 5),
    "instancia_grande.json": (8, 20, 6),
}


def oportunidades_de_envio(escenario):
    """Enumera trayectos y ayudas que por separado podrían transportar una cantidad positiva."""
    centros = {centro["id"]: centro for centro in escenario["centros"]}
    zonas = {zona["id"]: zona for zona in escenario["zonas"]}
    for ruta in escenario["rutas"]:
        centro = centros[ruta["origen"]]
        if not centro["activo"] or ruta["bloqueada"]:
            continue
        zona = zonas[ruta["destino"]]
        for ayuda in escenario["tipos_ayuda"]:
            ayuda_id = ayuda["id"]
            if ayuda_id in ruta.get("ayudas_incompatibles", []):
                continue
            inventario = centro["inventario"].get(ayuda_id, 0)
            reserva = centro.get("reservas", {}).get(ayuda_id, 0)
            disponible = inventario - reserva
            factor = ayuda["factor_carga"]
            demanda = zona["demanda"].get(ayuda_id, 0)
            limite_transporte = ruta["capacidad"] / factor
            limite_despacho = centro["capacidad_despacho"] / factor
            maximo_individual = min(disponible, demanda, limite_transporte, limite_despacho)
            if maximo_individual > 0:
                cantidad_suficiente = not ayuda["indivisible"] or maximo_individual >= 1
                if cantidad_suficiente:
                    yield ruta["id"], zona["id"], ayuda_id


class PruebasInstancias(TestCase):
    def test_tamanos_validez_y_guardado_sin_cambiar_originales(self):
        for nombre, esperado in INSTANCIAS.items():
            with self.subTest(nombre=nombre), TemporaryDirectory() as directorio:
                origen = DATOS / nombre
                original = origen.read_bytes()
                escenario = cargar_escenario(origen)
                validar_escenario(escenario)
                self.assertEqual(tuple(len(escenario[k]) for k in ("centros", "zonas", "tipos_ayuda")), esperado)
                copia = Path(directorio) / nombre
                guardar_escenario(escenario, copia)
                self.assertEqual(cargar_escenario(copia), escenario)
                self.assertEqual(origen.read_bytes(), original)

    def test_condiciones_de_las_instancias(self):
        for nombre in INSTANCIAS:
            with self.subTest(nombre=nombre):
                escenario = cargar_escenario(DATOS / nombre)
                ayudas = escenario["tipos_ayuda"]
                self.assertTrue(any(a["indivisible"] for a in ayudas))
                self.assertTrue(any(not a["indivisible"] for a in ayudas))
                self.assertTrue(any(ruta["bloqueada"] for ruta in escenario["rutas"]))
                self.assertTrue(any(ruta.get("ayudas_incompatibles") for ruta in escenario["rutas"]))
                self.assertTrue(any(reserva > 0 for c in escenario["centros"] for reserva in c.get("reservas", {}).values()))
                self.assertGreater(len({zona["prioridad"] for zona in escenario["zonas"]}), 1)
                self.assertGreater(len({r["costo_unitario"] for r in escenario["rutas"]}), 1)
                self.assertGreater(len({r["capacidad"] for r in escenario["rutas"]}), 1)
                if nombre != "instancia_pequena.json":
                    self.assertTrue(any(not centro["activo"] for centro in escenario["centros"]))

    def test_oportunidades_individuales_y_escasez_por_tipo(self):
        for nombre in INSTANCIAS:
            with self.subTest(nombre=nombre):
                escenario = cargar_escenario(DATOS / nombre)
                oportunidades = list(oportunidades_de_envio(escenario))
                self.assertGreater(len({zona for _, zona, _ in oportunidades}), 1)
                self.assertGreater(len({ayuda for _, _, ayuda in oportunidades}), 1)
                hay_escasez = False
                for ayuda in escenario["tipos_ayuda"]:
                    codigo = ayuda["id"]
                    disponible = sum(
                        c["inventario"].get(codigo, 0) - c.get("reservas", {}).get(codigo, 0)
                        for c in escenario["centros"] if c["activo"]
                    )
                    demanda = sum(zona["demanda"].get(codigo, 0) for zona in escenario["zonas"])
                    if disponible < demanda:
                        hay_escasez = True
                self.assertTrue(hay_escasez)

    def test_grande_incluye_zona_sin_conexion_habilitada(self):
        escenario = cargar_escenario(DATOS / "instancia_grande.json")
        zonas_con_oportunidades = {zona for _, zona, _ in oportunidades_de_envio(escenario)}
        self.assertNotIn("z20", zonas_con_oportunidades)
        self.assertTrue(any(cantidad > 0 for cantidad in escenario["zonas"][-1]["demanda"].values()))


class PruebasNombreEscenario(TestCase):
    def test_renombra_borrador_sin_alterar_los_demas_datos(self):
        escenario = crear_escenario()
        esperado = deepcopy(escenario)
        esperado["nombre"] = "Borrador de prueba"
        renombrar_escenario(escenario, "  Borrador de prueba  ")
        self.assertEqual(escenario, esperado)

    def test_rechaza_edicion_sin_escenario_o_con_nombre_invalido(self):
        escenario = crear_escenario()
        esperado = deepcopy(escenario)
        for nombre in ("", " \t ", None, 22):
            with self.subTest(nombre=nombre), self.assertRaises(ValueError):
                renombrar_escenario(escenario, nombre)
        self.assertEqual(escenario, esperado)
        with self.assertRaises(ValueError):
            renombrar_escenario(None, "Nuevo")

    def test_renombra_una_copia_y_recarga_sin_confundir_nombre_y_archivo(self):
        ejemplo = DATOS / "escenario_ejemplo.json"
        original = ejemplo.read_bytes()
        escenario = cargar_escenario(ejemplo)
        esperado = dict(escenario, nombre="Plan para La Rivera")
        renombrar_escenario(escenario, "Plan para La Rivera")
        self.assertEqual(escenario, esperado)
        with TemporaryDirectory() as directorio:
            copia = Path(directorio) / "copia.json"
            guardar_escenario(escenario, copia)
            self.assertEqual(cargar_escenario(copia), esperado)
        self.assertEqual(ejemplo.read_bytes(), original)
