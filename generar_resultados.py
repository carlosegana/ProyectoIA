import json
import os
import sys

# Agregar el directorio padre al path para imports absolutos
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.consumir_gemini import consultar_modelo, calcular_metricas, MODELO


# 20 consultas de ejemplo para el taller mecánico
CONSULTAS = [
    ("¿Cada cuántos kilómetros debo cambiar el aceite del motor?",
     "Cambia el aceite cada 5,000 a 10,000 kilómetros, dependiendo del tipo de aceite y las recomendaciones del fabricante."),

    ("¿Qué hace el líquido de frenos?",
     "El líquido de frenos transmite la presión del pedal a las pinzas y transmite la fuerza necesaria para detener el vehículo."),

    ("¿Cuándo debo cambiar las pastillas de freno?",
     "Debes cambiar las pastillas cuando tienen menos de 3mm de grosor, generalmente cada 30,000 a 50,000 kilómetros."),

    ("¿Por qué mi auto se sobrecalienta?",
     "El sobrecalentamiento puede ser por termostato dañado, falta de refrigerante, ventilador defectuoso o bomba de agua fallando."),

    ("¿Qué es la presión de aire en los neumáticos?",
     "Es la cantidad de aire dentro del neumático, debe estar entre 30 y 35 PSI según el fabricante para un desgaste uniforme."),

    ("¿Cómo saber si la batería está muerta?",
     "Si el motor no arranca, las luces están tenues o hay un clic al girar la llave, la batería puede estar muerta."),

    ("¿Qué síntomas tiene una transmisión defectuosa?",
     "Cambios bruscos, retrasos al acelerar, ruidos extraños o el auto no cambia de marcha."),

    ("¿Cuándo cambiar el filtro de aire?",
     "Cámbialo cada 15,000 a 30,000 kilómetros o si está muy sucio y negro."),

    ("¿Qué es la alineación de ruedas?",
     "Es ajustar los ángulos de las ruedas para que el auto vaya en línea recta y no desgaste los neumáticos irregularmente."),

    ("¿Por qué vibran los frenos?",
     "Las vibraciones en el pedal pueden ser por discos de freno deformados o pastillas desgastadas irregularmente."),

    ("¿Qué hace el alternador?",
     "El alternador genera electricidad para cargar la batería y alimentar los sistemas eléctricos del auto mientras está encendido."),

    ("¿Cómo saber si hay fuga de aceite?",
     "Manchas de aceite en el suelo, olor a aceite quemado o nivel bajo en el dipstick indican fuga."),

    ("¿Qué es el código de falla del motor?",
     "Es un código que indica un problema específico en el sistema del motor, se lee con un escáner OBD-II."),

    ("¿Por qué la dirección se siente dura?",
     "Puede ser por falta de fluido de dirección asistida, bomba dañada o correas flojas."),

    ("¿Cuándo cambiar el anticongelante?",
     "Cámbialo cada 2 a 3 años o 50,000 kilómetros para evitar corrosión en el sistema de enfriamiento."),

    ("¿Qué síntomas tiene un catalizador dañado?",
     "Pérdida de potencia, olor a huevo podrido, aumento de consumo de combustible o luz de check engine encendida."),

    ("¿Por qué mi auto consume mucho combustible?",
     "Filtros sucios, presión incorrecta de neumáticos, inyectores dañados o conducción agresiva pueden aumentar el consumo."),

    ("¿Qué es el balanceo de ruedas?",
     "Es distribuir el peso uniformemente en cada rueda para evitar vibraciones a alta velocidad."),

    ("¿Cómo saber si los amortiguadores están malos?",
     "El auto rebota excesivamente, hay ruidos al pasar baches o los neumáticos se desgastan de forma irregular."),

    ("¿Qué hace la bujía?",
     "La bujía genera la chispa que enciende la mezcla de aire y combustible en los cilindros del motor."),
]


def generar_resultados():
    """Genera 20 respuestas con sus métricas y las guarda en JSON"""
    resultados = []

    print(f"Generando resultados con modelo: {MODELO}")
    print(f"Total de consultas: {len(CONSULTAS)}\n")

    for i, (consulta, referencia) in enumerate(CONSULTAS, 1):
        print(f"[{i}/{len(CONSULTAS)}] Procesando: {consulta[:50]}...")

        try:
            respuesta = consultar_modelo(consulta)
            metricas = calcular_metricas(referencia, respuesta)

            resultado = {
                "consulta": consulta,
                "referencia": referencia,
                "respuesta": respuesta,
                "metricas": metricas
            }
            resultados.append(resultado)
            print(f"  F1: {metricas['f1']}\n")

        except Exception as error:
            print(f"  Error: {error}\n")
            resultado = {
                "consulta": consulta,
                "referencia": referencia,
                "respuesta": f"ERROR: {error}",
                "metricas": {"precision": 0.0, "cobertura": 0.0, "f1": 0.0}
            }
            resultados.append(resultado)

    # Guardar resultados
    with open("resultados_metricas.json", "w", encoding="utf-8") as archivo:
        json.dump(resultados, archivo, indent=2, ensure_ascii=False)

    print(f"\n✅ Resultados guardados en resultados_metricas.json")
    print(f"Total: {len(resultados)} respuestas")


if __name__ == "__main__":
    generar_resultados()
