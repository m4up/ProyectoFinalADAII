from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from logica.archivos_json import cargar_escenario, guardar_escenario
from logica.escenario import crear_escenario, validar_escenario
from logica.prioridades import registrar_prioridad, zonas_con_prioridad
from logica.zonas import eliminar_zona, registrar_zona


EJEMPLO = Path(__file__).resolve().parents[1] / "datos" / "escenario_ejemplo.json"


class PruebasZonas(TestCase):
    def test_alta_en_borrador_con_poblacion_cero_y_demanda_vacia(self):
        escenario = crear_escenario()
        self.assertEqual(escenario["prioridades"], [])
        registrar_prioridad(escenario, "baja", "Baja", 1.5)
        registrar_zona(escenario, "z1", "El Mirador", 0, "baja")
        self.assertEqual(escenario["zonas"], [
            {"id": "z1", "nombre": "El Mirador", "poblacion": 0, "prioridad": "baja", "demanda": {}}
        ])

    def test_rechaza_poblaciones_invalidas_y_prioridad_inexistente(self):
        escenario = cargar_escenario(EJEMPLO)
        esperado = deepcopy(escenario)
        for poblacion in (-1, 1.0, 1.5, float("inf"), float("nan"), "20", True):
            with self.subTest(poblacion=poblacion):
                with self.assertRaisesRegex(ValueError, "poblacion"):
                    registrar_zona(escenario, "z4", "Nueva", poblacion, "alta")
                self.assertEqual(escenario, esperado)
        with self.assertRaisesRegex(ValueError, "prioridad desconocida"):
            registrar_zona(escenario, "z4", "Nueva", 20, "otra")
        with self.assertRaisesRegex(ValueError, "Ya existe"):
            registrar_zona(escenario, "z1", "Duplicada", 2, "alta")
        with self.assertRaisesRegex(ValueError, "Identificador"):
            registrar_zona(escenario, " ", "Nueva", 20, "alta")
        with self.assertRaisesRegex(ValueError, "nombre"):
            registrar_zona(escenario, "z4", " ", 20, "alta")
        self.assertEqual(escenario, esperado)

    def test_edita_y_reasigna_sin_perder_demandas_ni_rutas(self):
        original = EJEMPLO.read_bytes()
        escenario = cargar_escenario(EJEMPLO)
        esperado = deepcopy(escenario)
        esperado["zonas"][0].update(nombre="La Rivera ampliada", poblacion=175, prioridad="alta")
        registrar_zona(escenario, "z1", "La Rivera ampliada", 175, "alta", editar=True)
        self.assertEqual(escenario, esperado)
        self.assertFalse(zonas_con_prioridad(escenario, "critica"))
        self.assertEqual([z["id"] for z in zonas_con_prioridad(escenario, "alta")], ["z1", "z2"])
        with TemporaryDirectory() as directorio:
            copia = Path(directorio) / "copia.json"
            guardar_escenario(escenario, copia)
            self.assertEqual(cargar_escenario(copia), esperado)
        self.assertEqual(EJEMPLO.read_bytes(), original)

    def test_elimina_zona_libre_y_protege_sus_dependencias(self):
        escenario = cargar_escenario(EJEMPLO)
        with self.assertRaisesRegex(ValueError, "demandas registradas.*rutas asociadas"):
            eliminar_zona(escenario, "z1")
        registrar_zona(escenario, "libre", "Nueva", 8, "alta")
        zona = escenario["zonas"][-1]
        zona["demanda"]["agua"] = 0
        with self.assertRaisesRegex(ValueError, "demandas registradas"):
            eliminar_zona(escenario, "libre")
        zona["demanda"].clear()
        escenario["rutas"].append(dict(escenario["rutas"][0], id="r_extra", destino="libre", bloqueada=True))
        with self.assertRaisesRegex(ValueError, "rutas asociadas.*r_extra"):
            eliminar_zona(escenario, "libre")
        escenario["rutas"].pop()
        eliminar_zona(escenario, "libre")
        self.assertEqual(escenario, cargar_escenario(EJEMPLO))

    def test_validador_del_json_comparte_las_reglas_de_zonas(self):
        escenario = cargar_escenario(EJEMPLO)
        escenario["zonas"][0]["poblacion"] = 1.5
        with self.assertRaisesRegex(ValueError, "poblacion"):
            validar_escenario(escenario)
        escenario["zonas"][0]["poblacion"] = 0
        escenario["zonas"][0]["restricciones"] = []
        with self.assertRaisesRegex(ValueError, "campo desconocido.*restricciones"):
            validar_escenario(escenario)
