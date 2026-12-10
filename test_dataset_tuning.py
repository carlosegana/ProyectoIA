"""
Pruebas del dataset de tuning y de su validador. No usan la API.
"""

import json

from google.genai import types

import dataset_tuning as dt


class TestDataset:
    def test_tiene_al_menos_10_ejemplos(self):
        assert len(dt.EJEMPLOS_RAW) >= 10

    def test_pasa_la_validacion(self):
        assert dt.validar_dataset(dt.construir_ejemplos()) == []

    def test_los_textos_son_unicos(self):
        textos = [texto for texto, _ in dt.EJEMPLOS_RAW]
        assert len(set(textos)) == len(textos)

    def test_cubre_todas_las_categorias_de_servicio(self):
        assert set(dt.chequear_balance(dt.EJEMPLOS_RAW, "servicio")) == set(dt.SERVICIOS)

    def test_cubre_las_tres_urgencias(self):
        assert set(dt.chequear_balance(dt.EJEMPLOS_RAW, "urgencia")) == set(dt.URGENCIAS)

    def test_ninguna_categoria_domina(self):
        for clave in dt.CLAVES:
            balance = dt.chequear_balance(dt.EJEMPLOS_RAW, clave)
            assert max(balance.values()) / min(balance.values()) <= 3

    def test_los_outputs_son_json_con_comillas_dobles(self):
        for ej in dt.construir_ejemplos():
            assert list(json.loads(ej.output)) == ["servicio", "urgencia"]


class TestValidador:
    def ejemplos_validos(self):
        return dt.construir_ejemplos()

    def test_detecta_texto_vacio_y_clave_faltante(self):
        malos = self.ejemplos_validos() + [types.TuningExample(text_input="", output='{"servicio": "motor"}')]
        problemas = dt.validar_dataset(malos)
        n = len(malos) - 1
        assert f"ejemplo {n}: text_input vacio" in problemas
        assert f'ejemplo {n}: output no tiene la clave "urgencia"' in problemas

    def test_detecta_duplicados_y_json_invalido(self):
        base = self.ejemplos_validos()
        malos = base + [types.TuningExample(text_input=base[0].text_input, output="no es json")]
        problemas = dt.validar_dataset(malos)
        n = len(malos) - 1
        assert f"ejemplo {n}: text_input duplicado" in problemas
        assert f"ejemplo {n}: output no es JSON valido" in problemas

    def test_detecta_comillas_simples(self):
        malos = [types.TuningExample(text_input="x", output="{'servicio': 'motor', 'urgencia': 'alta'}")]
        assert dt.validar_dataset(malos) == ["ejemplo 0: output no es JSON valido"]

    def test_detecta_categoria_fuera_de_lista(self):
        malos = [types.TuningExample(text_input="x", output='{"servicio": "pintura", "urgencia": "alta"}')]
        assert any("fuera de las categorías" in p for p in dt.validar_dataset(malos))

    def test_detecta_output_vacio(self):
        malos = [types.TuningExample(text_input="x", output="  ")]
        assert dt.validar_dataset(malos) == ["ejemplo 0: output vacio"]
