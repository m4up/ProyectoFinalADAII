from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from logica.archivos_json import cargar_escenario, guardar_escenario
from logica.ayudas import eliminar_ayuda, registrar_ayuda
from logica.centros import eliminar_centro, registrar_centro
from logica.escenario import crear_escenario, validar_escenario
from logica.inventarios import ayudas_sin_inventario, eliminar_inventario, registrar_inventario


EJEMPLO = Path(__file__).resolve().parents[1] / "datos" / "escenario_ejemplo.json"


class PruebasInventarios(TestCase):
    def test_filtra_por_centro_y_distingue_cero_de_reserva_sin_inventario(self):
        escenario = cargar_escenario(EJEMPLO)
        centro = escenario["centros"][0]
        self.assertEqual(ayudas_sin_inventario(escenario, centro), [])
        centro["inventario"].pop("agua")
        centro["reservas"]["agua"] = 0
        self.assertEqual([a["id"] for a in ayudas_sin_inventario(escenario, centro)], ["agua"])
        registrar_inventario(escenario, centro["id"], "agua", 0, 0)
        self.assertEqual(ayudas_sin_inventario(escenario, centro), [])
        eliminar_inventario(escenario, centro["id"], "agua")
        self.assertEqual([a["id"] for a in ayudas_sin_inventario(escenario, centro)], ["agua"])

    def setUp(self):
        self.datos = cargar_escenario(EJEMPLO)

    def test_edita_reserva_y_recarga_sin_cambiar_otros_datos(self):
        original = EJEMPLO.read_bytes()
        esperado = deepcopy(self.datos)
        esperado["centros"][0]["inventario"]["agua"] = 12.75
        esperado["centros"][0]["reservas"]["agua"] = 2.25
        registrar_inventario(self.datos, "c1", "agua", 12.75, 2.25, editar=True)
        self.assertEqual(esperado, self.datos)
        with TemporaryDirectory() as carpeta:
            copia = Path(carpeta) / "copia.json"
            guardar_escenario(self.datos, copia)
            self.assertEqual(cargar_escenario(copia), esperado)
        self.assertEqual(EJEMPLO.read_bytes(), original)

    def test_centro_inactivo_y_borrador(self):
        datos = crear_escenario()
        registrar_centro(datos, "c0", "Centro inactivo", 0, False)
        registrar_ayuda(datos, "a0", "Ayuda de prueba", "fardo propio", 1, True)
        registrar_inventario(datos, "c0", "a0", 0, 0)
        self.assertIn("a0", datos["centros"][0]["inventario"])
        with self.assertRaisesRegex(ValueError, "Ya existe"):
            registrar_inventario(datos, "c0", "a0", 2, 0)
        with self.assertRaisesRegex(ValueError, "al menos"):
            validar_escenario(datos)
        for eliminar, identificador in ((eliminar_centro, "c0"), (eliminar_ayuda, "a0")):
            with self.assertRaisesRegex(ValueError, "inventario"):
                eliminar(datos, identificador)
        eliminar_inventario(datos, "c0", "a0")
        eliminar_centro(datos, "c0")
        eliminar_ayuda(datos, "a0")
        self.assertEqual(datos, crear_escenario())

    def test_errores_no_modifican_el_escenario(self):
        antes = deepcopy(self.datos)
        for centro, ayuda, inventario, reserva in (
            ("x", "agua", 0, 0), ("c1", "x", 0, 0), ("c1", "agua", 3, 4),
            ("c1", "agua", -1, 0), ("c1", "agua", 2, -1), ("c1", "agua", "2", 1),
            ("c1", "agua", float("inf"), 0), ("c1", "agua", 3, float("nan")),
            ("c1", "mercado", 2.5, 0), ("c1", "mercado", 2, 1.0),
            ("c1", "mercado", 1.0, 0),
        ):
            with self.subTest(centro=centro, ayuda=ayuda, inventario=inventario, reserva=reserva):
                with self.assertRaises(ValueError):
                    registrar_inventario(self.datos, centro, ayuda, inventario, reserva, editar=True)
                self.assertEqual(self.datos, antes)

    def test_elimina_reserva_asociada_y_preserva_otras_referencias(self):
        esperado = deepcopy(self.datos)
        esperado["centros"][0]["inventario"].pop("mercado")
        esperado["centros"][0]["reservas"].pop("mercado")
        eliminar_inventario(self.datos, "c1", "mercado")
        self.assertEqual(self.datos, esperado)
        with self.assertRaisesRegex(ValueError, "rutas asociadas"):
            eliminar_centro(self.datos, "c1")
        with self.assertRaisesRegex(ValueError, "incompatibilidades"):
            eliminar_ayuda(self.datos, "mercado")
        validar_escenario(self.datos)

    def test_reserva_cero_sin_existencia_es_compatible(self):
        self.datos["centros"][0]["inventario"].pop("agua")
        self.datos["centros"][0]["reservas"]["agua"] = 0
        validar_escenario(self.datos)
        registrar_inventario(self.datos, "c1", "agua", 7.25, 2.5)
        self.assertEqual(self.datos["centros"][0]["inventario"]["agua"], 7.25)
        self.assertEqual(self.datos["centros"][0]["reservas"]["agua"], 2.5)

    def test_unidad_con_existencias_positivas_se_protege(self):
        antes = deepcopy(self.datos)
        with self.assertRaisesRegex(ValueError, "cantidades positivas"):
            registrar_ayuda(self.datos, "agua", "Agua potable", "garrafa", 1, False, editar=True)
        self.assertEqual(self.datos, antes)
        registrar_ayuda(self.datos, "agua", "Agua para consumo", "litro", 1, False, editar=True)
        self.assertEqual(self.datos["tipos_ayuda"][1]["unidad"], "litro")
