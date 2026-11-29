from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from logica.archivos_json import cargar_escenario, guardar_escenario
from logica.escenario import crear_escenario, validar_escenario
from logica.prioridades import (
    eliminar_prioridad, prioridades_de_referencia_disponibles, registrar_prioridad, zonas_con_prioridad,
)


EJEMPLO = Path(__file__).resolve().parents[1] / "datos" / "escenario_ejemplo.json"


class PruebasPrioridades(TestCase):
    def test_ofrece_solo_referencias_cuyo_id_no_esta_registrado(self):
        self.assertEqual(list(prioridades_de_referencia_disponibles(crear_escenario())),
                         ["Crítica", "Alta", "Media", "Baja"])
        escenario = cargar_escenario(EJEMPLO)
        self.assertEqual(list(prioridades_de_referencia_disponibles(escenario)), ["Baja"])
        registrar_prioridad(escenario, "baja", "Nombre personalizado", 1.75)
        self.assertEqual(prioridades_de_referencia_disponibles(escenario), {})
        eliminar_prioridad(escenario, "baja")
        self.assertEqual(prioridades_de_referencia_disponibles(escenario), {"Baja": ("baja", "Baja", 1)})

    def test_registra_peso_decimal_en_borrador(self):
        escenario = crear_escenario()
        registrar_prioridad(escenario, "nueva", "Prioridad nueva", 1.25)
        self.assertEqual(escenario["prioridades"], [{"id": "nueva", "nombre": "Prioridad nueva", "peso": 1.25}])

    def test_rechaza_datos_invalidos_sin_cambiar_registros(self):
        escenario = crear_escenario()
        registrar_prioridad(escenario, "alta", "Alta", 3)
        original = deepcopy(escenario)
        with self.assertRaisesRegex(ValueError, "Ya existe.*Editar"):
            registrar_prioridad(escenario, "alta", "Duplicada", 3)
        for identificador, nombre, peso in (
            (" ", "Alta", 3), ("nueva", "", 3),
            ("nueva", "Nueva", 0), ("nueva", "Nueva", -1), ("nueva", "Nueva", "abc"),
            ("nueva", "Nueva", True), ("nueva", "Nueva", float("nan")),
            ("nueva", "Nueva", float("inf")),
        ):
            with self.subTest(identificador=identificador, peso=peso):
                with self.assertRaises(ValueError):
                    registrar_prioridad(escenario, identificador, nombre, peso)
                self.assertEqual(escenario, original)
        with self.assertRaisesRegex(ValueError, "seleccionada"):
            registrar_prioridad(escenario, "inexistente", "Sin registro", 2, editar=True)

    def test_edita_prioridad_en_uso_y_recarga_copia(self):
        original = EJEMPLO.read_bytes()
        escenario = cargar_escenario(EJEMPLO)
        esperado = deepcopy(escenario)
        esperado["prioridades"][0].update(nombre="Urgente", peso=5.75)
        registrar_prioridad(escenario, "critica", "Urgente", 5.75, editar=True)
        self.assertEqual(escenario, esperado)
        self.assertEqual(zonas_con_prioridad(escenario, "critica"), [esperado["zonas"][0]])
        with TemporaryDirectory() as directorio:
            copia = Path(directorio) / "copia.json"
            guardar_escenario(escenario, copia)
            self.assertEqual(cargar_escenario(copia), esperado)
        self.assertEqual(EJEMPLO.read_bytes(), original)

    def test_protege_prioridad_en_uso_y_elimina_otra_sin_referencias(self):
        escenario = cargar_escenario(EJEMPLO)
        original = deepcopy(escenario)
        with self.assertRaisesRegex(ValueError, "z1.*La Rivera"):
            eliminar_prioridad(escenario, "critica")
        self.assertEqual(escenario, original)
        registrar_prioridad(escenario, "baja", "Baja", 1)
        eliminar_prioridad(escenario, "baja")
        self.assertEqual(escenario, original)

    def test_rechaza_incompatibilidades_duplicadas(self):
        escenario = cargar_escenario(EJEMPLO)
        escenario["rutas"][-1]["ayudas_incompatibles"].append("mercado")
        with self.assertRaisesRegex(ValueError, "Ruta r5.*mercado.*repetida"):
            validar_escenario(escenario)

    def test_rechaza_reserva_positiva_sin_inventario(self):
        escenario = cargar_escenario(EJEMPLO)
        escenario["centros"][0]["inventario"].pop("mercado")
        with self.assertRaisesRegex(ValueError, "requiere un inventario registrado"):
            validar_escenario(escenario)
