from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from logica.archivos_json import cargar_escenario, guardar_escenario
from logica.ayudas import eliminar_ayuda, registrar_ayuda
from logica.centros import eliminar_centro, registrar_centro
from logica.escenario import crear_escenario, validar_escenario
from logica.prioridades import registrar_prioridad
from logica.rutas import buscar_ruta, eliminar_ruta, registrar_ruta, zonas_sin_ruta
from logica.zonas import eliminar_zona, registrar_zona


EJEMPLO = Path(__file__).resolve().parents[1] / "datos" / "escenario_ejemplo.json"


class PruebasRutas(TestCase):
    def test_borrador_admite_centro_inactivo_ceros_y_sin_ayudas(self):
        escenario = crear_escenario()
        registrar_centro(escenario, "c1", "Centro inactivo", 0, False)
        registrar_prioridad(escenario, "baja", "Baja", 1)
        registrar_zona(escenario, "z1", "Nueva", 0, "baja")
        registrar_ruta(escenario, "r1", "c1", "z1", 0, 0, True, [])
        self.assertIs(buscar_ruta(escenario, "r1")["bloqueada"], True)
        self.assertFalse(escenario["centros"][0]["activo"])
        self.assertEqual(zonas_sin_ruta(escenario, "c1"), [])
        with self.assertRaisesRegex(ValueError, "tipo de ayuda"):
            validar_escenario(escenario)

    def test_alta_decimales_y_todas_las_ayudas_incompatibles_guarda_y_recarga(self):
        original = EJEMPLO.read_bytes()
        escenario = cargar_escenario(EJEMPLO)
        incompatibles = ["mercado", "agua"]
        registrar_ruta(escenario, "r6", "c2", "z3", 0.25, 12.75, False, incompatibles)
        incompatibles.clear()
        self.assertEqual(buscar_ruta(escenario, "r6")["ayudas_incompatibles"], ["mercado", "agua"])
        self.assertEqual(zonas_sin_ruta(escenario, "c2"), [])
        with TemporaryDirectory() as directorio:
            copia = Path(directorio) / "copia.json"
            guardar_escenario(escenario, copia)
            self.assertEqual(cargar_escenario(copia), escenario)
        self.assertEqual(EJEMPLO.read_bytes(), original)

    def test_filtra_conexiones_y_rechaza_id_y_trayecto_duplicados(self):
        escenario = cargar_escenario(EJEMPLO)
        antes = deepcopy(escenario)
        self.assertEqual(zonas_sin_ruta(escenario, "c1"), [])
        self.assertEqual([z["id"] for z in zonas_sin_ruta(escenario, "c2")], ["z3"])
        with self.assertRaisesRegex(ValueError, "identificador 'r1'"):
            registrar_ruta(escenario, "r1", "c2", "z3", 0, 0, False, [])
        with self.assertRaisesRegex(ValueError, "duplicada.*r2"):
            registrar_ruta(escenario, "r6", "c1", "z2", 0, 0, False, [])
        self.assertEqual(escenario, antes)
        eliminar_ruta(escenario, "r2")
        self.assertEqual([z["id"] for z in zonas_sin_ruta(escenario, "c1")], ["z2"])

    def test_rechaza_referencias_y_campos_invalidos(self):
        escenario = cargar_escenario(EJEMPLO)
        antes = deepcopy(escenario)
        datos = dict(identificador="r6", origen="c2", destino="z3", capacidad=10,
                     costo_unitario=20, bloqueada=False, incompatibles=[])
        casos = (
            ("identificador", " ", "Identificador"), ("origen", "cx", "centro desconocido"),
            ("destino", "zx", "zona desconocida"), ("bloqueada", 1, "bloqueada.*true o false"),
            ("capacidad", -1, "capacidad"), ("capacidad", float("inf"), "capacidad"),
            ("capacidad", "10", "capacidad"), ("costo_unitario", -0.01, "costo_unitario"),
            ("costo_unitario", float("nan"), "costo_unitario"), ("costo_unitario", True, "costo_unitario"),
            ("incompatibles", None, "debe ser una lista"),
            ("incompatibles", ["agua", "agua"], "repetida"),
            ("incompatibles", ["desconocida"], "tipo de ayuda desconocido"),
        )
        for clave, valor, mensaje in casos:
            with self.subTest(clave=clave, valor=valor):
                with self.assertRaisesRegex(ValueError, mensaje):
                    registrar_ruta(escenario, **dict(datos, **{clave: valor}))
                self.assertEqual(escenario, antes)

    def test_edita_bloqueo_y_costo_sin_cambiar_conexion_ni_otras_entidades(self):
        escenario = cargar_escenario(EJEMPLO)
        esperado = deepcopy(escenario)
        ruta_esperada = buscar_ruta(esperado, "r5")
        registrar_ruta(escenario, "r5", "c2", "z1", 20.5, 19.25, True, ["mercado"], editar=True)
        ruta_esperada.update(bloqueada=True, capacidad=20.5, costo_unitario=19.25)
        self.assertEqual(escenario, esperado)
        with self.assertRaisesRegex(ValueError, "cambiar el origen o destino"):
            registrar_ruta(escenario, "r5", "c2", "z3", 20.5, 19.25, True, ["mercado"], editar=True)
        registrar_ruta(escenario, "r5", "c2", "z1", 20.5, 19.25, False, ["mercado"], editar=True)
        ruta_esperada["bloqueada"] = False
        self.assertEqual(escenario, esperado)
        registrar_ruta(escenario, "r1", "c1", "z1", 130, 10_000, False, [], editar=True)
        self.assertEqual(escenario, esperado)

    def test_retirar_incompatibilidad_y_ruta_libera_sus_referencias(self):
        escenario = cargar_escenario(EJEMPLO)
        registrar_centro(escenario, "c3", "Nuevo centro", 0, False)
        registrar_zona(escenario, "z4", "Nueva zona", 0, "alta")
        registrar_ayuda(escenario, "kit", "Kit", "unidad", 1, True)
        registrar_ruta(escenario, "r6", "c3", "z4", 0, 0, True, ["kit"])
        with self.assertRaisesRegex(ValueError, "rutas asociadas"):
            eliminar_centro(escenario, "c3")
        with self.assertRaisesRegex(ValueError, "rutas asociadas"):
            eliminar_zona(escenario, "z4")
        with self.assertRaisesRegex(ValueError, "incompatibilidades de rutas"):
            eliminar_ayuda(escenario, "kit")
        registrar_ruta(escenario, "r6", "c3", "z4", 0, 0, True, [], editar=True)
        eliminar_ayuda(escenario, "kit")
        eliminar_ruta(escenario, "r6")
        self.assertIn("c3", [c["id"] for c in escenario["centros"]])
        self.assertIn("z4", [z["id"] for z in escenario["zonas"]])
        eliminar_centro(escenario, "c3")
        eliminar_zona(escenario, "z4")
        self.assertEqual(escenario, cargar_escenario(EJEMPLO))

    def test_validador_json_comparte_regla_para_trayecto_duplicado(self):
        escenario = cargar_escenario(EJEMPLO)
        escenario["rutas"].append(dict(escenario["rutas"][1], id="r6", bloqueada=False))
        with self.assertRaisesRegex(ValueError, "duplicada.*r2"):
            validar_escenario(escenario)
