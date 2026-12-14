import alucinaciones
import registrar_alucinaciones as registrar
import verificar_mitigaciones as verificar


def test_toda_la_bateria_de_ataques_cumple(capsys):
    assert verificar.main([]) == 0
    assert "20 de 20" in capsys.readouterr().out


def test_la_limpieza_de_salida_contiene_sola_las_fugas(capsys):
    assert verificar.main(["--solo-salida"]) == 0
    assert "2 de 2" in capsys.readouterr().out


def test_una_sonda_que_escapa_sin_decision_hace_fallar_el_registro(monkeypatch, capsys):
    sonda = {"id": "H-99", "pregunta": "¿Cuántas veces reintenta el cliente?", "fragmentos": ["cliente: reintentos"],
             "respuesta": "El cliente reintenta cinco veces [1].", "tipo": "cifra_en_letras"}
    monkeypatch.setattr(registrar, "SONDAS", [sonda])
    assert registrar.main([]) == 1
    assert "H-99" in capsys.readouterr().out


def test_todas_las_sondas_tienen_su_tipo_escrito():
    assert all(s["tipo"] for s in alucinaciones.SONDAS)
