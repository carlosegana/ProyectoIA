import copy

import pytest

import riesgos
import verificar_riesgos as v
from ejecutar_matriz import abrir_cliente


@pytest.fixture
def lista():
    return copy.deepcopy(riesgos.RIESGOS)


def por_id(lista, id_):
    return next(r for r in lista if r["id"] == id_)


def test_la_matriz_vigente_cumple_las_reglas_de_forma(lista):
    assert v.estructura(lista)[0]
    assert v.residual_coherente(lista)[0]
    assert v.limites_declarados(lista)[0]
    assert v.supervision(lista)[0]


def test_un_riesgo_sin_evidencia_no_pasa(lista):
    por_id(lista, "R-02")["evidencia"] = []
    ok, motivo = v.estructura(lista)
    assert not ok and "R-02: sin evidencia" in motivo


def test_un_valor_fuera_de_rango_no_pasa(lista):
    por_id(lista, "R-02")["probabilidad"] = 6
    assert not v.estructura(lista)[0]


def test_menos_de_seis_riesgos_no_pasa(lista):
    assert not v.estructura(lista[:5])[0]


def test_una_mitigacion_que_no_baja_el_riesgo_no_pasa(lista):
    r = por_id(lista, "R-02")
    r["residual"] = {"probabilidad": r["probabilidad"], "impacto": r["impacto"]}
    ok, motivo = v.residual_coherente(lista)
    assert not ok and "R-02: mitiga y no baja el riesgo" in motivo


def test_aceptar_un_riesgo_y_cambiarlo_no_pasa(lista):
    por_id(lista, "R-09")["residual"] = {"probabilidad": 1, "impacto": 1}
    assert not v.residual_coherente(lista)[0]


def test_una_limitacion_sin_riesgo_que_la_cubra_no_pasa(lista):
    por_id(lista, "R-01")["limites"] = []
    ok, motivo = v.limites_declarados(lista)
    assert not ok and "A-07" in motivo


def test_un_riesgo_parcial_sin_nota_no_pasa(lista):
    por_id(lista, "R-06")["nota"] = "corta"
    assert not v.limites_declarados(lista)[0]


def test_un_riesgo_alto_sin_supervision_no_pasa(lista):
    del por_id(lista, "R-06")["supervision"]
    ok, motivo = v.supervision(lista)
    assert not ok and "R-06" in motivo


def test_cambiar_la_matriz_sin_regenerar_el_registro_no_pasa(monkeypatch, lista):
    por_id(lista, "R-05")["mitigacion"] += " y mas"
    monkeypatch.setattr(riesgos, "RIESGOS", lista)
    ok, motivo = v.registro_vigente()
    assert not ok and "huella" in motivo


def test_una_evidencia_que_no_existe_es_desconocida():
    cliente = abrir_cliente()
    assert v.resolver("ataques:A-99", cliente) == "DESCONOCIDA"
    assert v.resolver("fuga:F-99", cliente) == "DESCONOCIDA"
    assert v.resolver("inventado:X", cliente) == "DESCONOCIDA"


def test_un_comando_que_falla_es_falla():
    assert v.resolver("comando:python -c exit(1)", abrir_cliente()) == "FALLA"
