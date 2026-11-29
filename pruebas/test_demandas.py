from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from logica.archivos_json import cargar_escenario, guardar_escenario
from logica.ayudas import eliminar_ayuda, registrar_ayuda
from logica.demandas import ayudas_sin_demanda, eliminar_demanda, registrar_demanda
from logica.escenario import crear_escenario
from logica.prioridades import registrar_prioridad
from logica.zonas import eliminar_zona, registrar_zona


EJEMPLO = Path(__file__).resolve().parents[1] / "datos" / "escenario_ejemplo.json"


class PruebasDemandas(TestCase):
    def test_filtra_por_zona_y_cuenta_el_cero_como_registrado(self):
        escenario = cargar_escenario(EJEMPLO)
        registrar_zona(escenario, "z4", "Nueva", 0, "alta")
        zona = escenario["zonas"][-1]
        self.assertEqual([a["id"] for a in ayudas_sin_demanda(escenario, zona)], ["mercado", "agua"])
        registrar_demanda(escenario, "z4", "agua", 0)
        self.assertEqual([a["id"] for a in ayudas_sin_demanda(escenario, zona)], ["mercado"])
        self.assertEqual(ayudas_sin_demanda(escenario, escenario["zonas"][0]), [])
        eliminar_demanda(escenario, "z4", "agua")
        self.assertEqual([a["id"] for a in ayudas_sin_demanda(escenario, zona)], ["mercado", "agua"])

    def test_alta_en_borrador_sin_inventario_ni_rutas(self):
        escenario = crear_escenario()
        registrar_prioridad(escenario, "alta", "Alta", 3)
        registrar_zona(escenario, "z1", "Occidente", 10, "alta")
        registrar_ayuda(escenario, "agua", "Agua", "litro", 1, False)
        registrar_demanda(escenario, "z1", "agua", 125.5)
        self.assertEqual(escenario["zonas"][0]["demanda"], {"agua": 125.5})
        self.assertEqual(escenario["centros"], [])
        self.assertEqual(escenario["rutas"], [])

    def test_edicion_y_eliminacion_preservan_los_demas_datos(self):
        escenario = cargar_escenario(EJEMPLO)
        esperado = deepcopy(escenario)
        registrar_demanda(escenario, "z1", "agua", 8.5, editar=True)
        esperado["zonas"][0]["demanda"]["agua"] = 8.5
        self.assertEqual(escenario, esperado)
        eliminar_demanda(escenario, "z1", "agua")
        del esperado["zonas"][0]["demanda"]["agua"]
        self.assertEqual(escenario, esperado)

    def test_duplicados_y_referencias_invalidas(self):
        escenario = cargar_escenario(EJEMPLO)
        registrar_zona(escenario, "z4", "Sin demandas", 0, "alta")
        original = deepcopy(escenario)
        for zona, ayuda, mensaje in (
            ("z1", "agua", "Ya existe.*Editar"),
            ("inexistente", "agua", "zona afectada registrada"),
            ("z1", "inexistente", "tipo de ayuda registrado"),
        ):
            with self.subTest(zona=zona, ayuda=ayuda):
                with self.assertRaisesRegex(ValueError, mensaje):
                    registrar_demanda(escenario, zona, ayuda, 1)
        with self.assertRaisesRegex(ValueError, "ya no existe"):
            registrar_demanda(escenario, "z4", "mercado", 1, editar=True)
        with self.assertRaisesRegex(ValueError, "ya no existe"):
            eliminar_demanda(escenario, "z4", "mercado")
        self.assertEqual(escenario, original)

    def test_valida_cantidades_y_divisibilidad(self):
        escenario = cargar_escenario(EJEMPLO)
        esperado = deepcopy(escenario)
        for cantidad in (-1, float("inf"), float("nan"), True, "2"):
            with self.subTest(cantidad=cantidad), self.assertRaises(ValueError):
                registrar_demanda(escenario, "z1", "agua", cantidad, editar=True)
        for cantidad in (1.5, 1.0):
            with self.subTest(cantidad=cantidad), self.assertRaisesRegex(ValueError, "entero"):
                registrar_demanda(escenario, "z1", "mercado", cantidad, editar=True)
        self.assertEqual(escenario, esperado)
        registrar_demanda(escenario, "z1", "mercado", 15, editar=True)
        registrar_demanda(escenario, "z1", "agua", 2.25, editar=True)
        self.assertEqual(escenario["zonas"][0]["demanda"], {"mercado": 15, "agua": 2.25})

    def test_demanda_cero_simboliza_un_registro_existente(self):
        escenario = cargar_escenario(EJEMPLO)
        registrar_zona(escenario, "z4", "Nueva", 0, "alta")
        registrar_ayuda(escenario, "extra", "Extra", "caja", 1, True)
        registrar_demanda(escenario, "z4", "extra", 0)
        self.assertEqual(escenario["zonas"][-1]["demanda"], {"extra": 0})
        with self.assertRaisesRegex(ValueError, "Ya existe"):
            registrar_demanda(escenario, "z4", "extra", 0)
        with self.assertRaisesRegex(ValueError, "demandas registradas"):
            eliminar_zona(escenario, "z4")
        with self.assertRaisesRegex(ValueError, "demanda"):
            eliminar_ayuda(escenario, "extra")
        eliminar_demanda(escenario, "z4", "extra")
        self.assertEqual(escenario["zonas"][-1]["demanda"], {})
        eliminar_ayuda(escenario, "extra")
        eliminar_zona(escenario, "z4")
        self.assertEqual(escenario, cargar_escenario(EJEMPLO))

    def test_guarda_y_recarga_demanda_superior_a_existencias(self):
        original = EJEMPLO.read_bytes()
        escenario = cargar_escenario(EJEMPLO)
        registrar_zona(escenario, "z4", "Sin rutas", 10, "alta")
        inventario_total = sum(c["inventario"].get("mercado", 0) for c in escenario["centros"])
        registrar_demanda(escenario, "z4", "mercado", inventario_total + 1)
        registrar_demanda(escenario, "z4", "agua", 0)
        self.assertFalse(any(r["destino"] == "z4" for r in escenario["rutas"]))
        with TemporaryDirectory() as directorio:
            copia = Path(directorio) / "copia.json"
            guardar_escenario(escenario, copia)
            self.assertEqual(cargar_escenario(copia), escenario)
        self.assertEqual(EJEMPLO.read_bytes(), original)
