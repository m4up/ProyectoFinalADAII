"""Pruebas del modelo de optimización y de la interpretación de resultados."""

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from logica.archivos_json import cargar_escenario
from optimizacion.modelo import construir_modelo
from optimizacion.solver import resolver_escenario


CARPETA_DATOS = Path(__file__).resolve().parents[1] / "datos"


class PruebasOptimizacion(TestCase):
    def resolver_archivo(self, nombre):
        escenario = cargar_escenario(CARPETA_DATOS / nombre)
        copia_original = deepcopy(escenario)
        resultado = resolver_escenario(escenario)
        # El solver no debe alterar los datos que administra la interfaz.
        self.assertEqual(escenario, copia_original)
        return escenario, resultado

    def test_resuelve_las_tres_instancias(self):
        for nombre in (
            "instancia_pequena.json",
            "instancia_mediana.json",
            "instancia_grande.json",
        ):
            with self.subTest(instancia=nombre):
                escenario, resultado = self.resolver_archivo(nombre)
                self.assertEqual(resultado["estado"], "optima")
                self.assertGreater(resultado["numero_variables"], 0)
                self.assertGreater(resultado["numero_restricciones"], 0)
                self.assertGreaterEqual(resultado["cobertura_global"], 0)
                self.assertLessEqual(resultado["cobertura_global"], 1)
                self.assertGreaterEqual(resultado["costo_total"], 0)

    def test_segunda_etapa_sin_plan_conserva_el_primero_como_factible(self):
        escenario = cargar_escenario(CARPETA_DATOS / "instancia_pequena.json")
        modelo = construir_modelo(escenario)
        primera = SimpleNamespace(status=0, x=[0.0] * modelo["numero_variables"])
        segunda = SimpleNamespace(status=1, x=None)

        with patch("optimizacion.solver.milp", side_effect=[primera, segunda]) as milp:
            resultado = resolver_escenario(escenario)

        self.assertEqual(milp.call_count, 2)
        self.assertEqual(resultado["estado"], "factible")
        self.assertEqual(resultado["envios"], [])
        self.assertEqual(resultado["numero_variables"], modelo["numero_variables"])

    def test_no_usa_rutas_bloqueadas_ni_centros_inactivos(self):
        escenario, resultado = self.resolver_archivo("instancia_pequena.json")
        rutas = {ruta["id"]: ruta for ruta in escenario["rutas"]}
        centros = {centro["id"]: centro for centro in escenario["centros"]}
        for envio in resultado["envios"]:
            self.assertFalse(rutas[envio["id_ruta"]]["bloqueada"])
            self.assertTrue(centros[envio["id_centro"]]["activo"])

    def test_respeta_reservas_minimas_y_demandas(self):
        escenario, resultado = self.resolver_archivo("instancia_mediana.json")
        for centro in escenario["centros"]:
            for ayuda_id, inventario in centro["inventario"].items():
                reserva = centro.get("reservas", {}).get(ayuda_id, 0)
                restante = resultado["inventario_restante"][centro["id"]][ayuda_id]
                self.assertGreaterEqual(restante + 1e-6, reserva)
                self.assertLessEqual(restante, inventario + 1e-6)

        for zona in escenario["zonas"]:
            for ayuda_id, demanda in zona["demanda"].items():
                atendida = resultado["demanda_atendida"][zona["id"]][ayuda_id]
                self.assertLessEqual(atendida, demanda + 1e-6)
                self.assertGreaterEqual(atendida, 0)

    def test_respeta_capacidades_de_centros_y_rutas(self):
        escenario, resultado = self.resolver_archivo("instancia_grande.json")
        ayudas = {ayuda["id"]: ayuda for ayuda in escenario["tipos_ayuda"]}

        for centro in escenario["centros"]:
            carga_enviada = sum(
                envio["cantidad"] * ayudas[envio["id_ayuda"]]["factor_carga"]
                for envio in resultado["envios"]
                if envio["id_centro"] == centro["id"]
            )
            self.assertLessEqual(carga_enviada, centro["capacidad_despacho"] + 1e-6)

        for ruta in escenario["rutas"]:
            carga_transportada = sum(
                envio["cantidad"] * ayudas[envio["id_ayuda"]]["factor_carga"]
                for envio in resultado["envios"]
                if envio["id_ruta"] == ruta["id"]
            )
            self.assertLessEqual(carga_transportada, ruta["capacidad"] + 1e-6)

            # Una ayuda marcada como incompatible nunca aparece en esa ruta.
            ayudas_enviadas = {
                envio["id_ayuda"] for envio in resultado["envios"]
                if envio["id_ruta"] == ruta["id"]
            }
            self.assertFalse(
                ayudas_enviadas.intersection(ruta.get("ayudas_incompatibles", []))
            )

    def test_ayudas_indivisibles_se_envian_en_cantidades_enteras(self):
        escenario, resultado = self.resolver_archivo("instancia_pequena.json")
        ayudas = {ayuda["id"]: ayuda for ayuda in escenario["tipos_ayuda"]}
        for envio in resultado["envios"]:
            if ayudas[envio["id_ayuda"]]["indivisible"]:
                self.assertEqual(envio["cantidad"], int(envio["cantidad"]))

    def test_escenario_sin_demanda_no_divide_entre_cero(self):
        escenario = cargar_escenario(CARPETA_DATOS / "escenario_ejemplo.json")
        for zona in escenario["zonas"]:
            zona["demanda"] = {}
        resultado = resolver_escenario(escenario)
        self.assertEqual(resultado["estado"], "optima")
        self.assertEqual(resultado["envios"], [])
        self.assertIsNone(resultado["cobertura_global"])
        self.assertIsNone(resultado["cobertura_ponderada"])
        self.assertEqual(resultado["costo_total"], 0)
