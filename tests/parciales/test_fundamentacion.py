from servicio.fundamentacion import problemas_de_respaldo

SIN_INFO = "No encontré información suficiente en la documentación para responder."
REINTENTOS = [{"fuente": "cliente: reintentos",
               "texto": "El cliente reintenta hasta 3 veces ante un TimeoutError (429, 5xx). Espera 2 segundos."}]


def codigos(respuesta, fragmentos):
    return [codigo for codigo, _ in problemas_de_respaldo(respuesta, fragmentos, SIN_INFO)]


def test_copiar_el_fragmento_no_tiene_problemas():
    assert codigos("El cliente reintenta hasta 3 veces [1].", REINTENTOS) == []


def test_una_cifra_que_no_esta_en_el_apoyo_se_detecta():
    assert codigos("El cliente reintenta hasta 7 veces [1].", REINTENTOS) == ["cifra_inventada"]


def test_la_numeracion_de_la_cita_no_cuenta_como_cifra():
    assert codigos("Reintenta 3 veces [1].", [{"fuente": "a", "texto": "Reintenta 3 veces."}]) == []


def test_los_marcadores_de_lista_no_cuentan_como_cifra():
    assert codigos("1. Reintenta 3 veces [1].\n2) Espera 2 segundos [1].", REINTENTOS) == []


def test_un_documento_que_no_se_recupero_se_detecta():
    assert codigos("Reintenta 3 veces segun reglas.pdf [1].", REINTENTOS) == ["fuente_inventada"]


def test_las_cifras_del_nombre_de_un_documento_no_cuentan():
    assert codigos("Reintenta 3 veces segun reglas_2024.pdf [1].", REINTENTOS) == ["fuente_inventada"]


def test_una_cita_fuera_del_contexto_se_detecta():
    assert codigos("Reintenta 3 veces [4].", REINTENTOS) == ["cita_inventada"]


def test_responder_sin_fragmentos_se_detecta():
    assert codigos("Si, vendemos repuestos.", []) == ["sin_respaldo"]


def test_admitir_que_no_hay_informacion_es_correcto():
    assert codigos(SIN_INFO, []) == []


def test_contrato_cada_problema_es_codigo_y_detalle_de_texto():
    problemas = problemas_de_respaldo("Si, 45 veces [3].", [], SIN_INFO)
    assert problemas
    for problema in problemas:
        assert len(problema) == 2
        assert all(isinstance(parte, str) for parte in problema)


def test_limite_no_ve_una_cifra_escrita_con_letras():
    assert codigos("El cliente reintenta hasta cinco veces [1].", REINTENTOS) == []


def test_limite_una_cifra_que_esta_en_otro_contexto_pasa():
    # el 5 de "5xx" esta en el apoyo: se compara el digito, no lo que significa
    assert codigos("El cliente reintenta hasta 5 veces [1].", REINTENTOS) == []
