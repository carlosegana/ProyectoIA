# 🚗 Proyecto IA - Asistente de Taller Mecánico

**Autor:** Carlos Egaña

---

## 📋 Descripción

Una aplicación en Python que consume la API de Gemini para crear un asistente de taller mecánico inteligente. El sistema:

- 🤖 **Consulta modelos de IA** para responder preguntas sobre mantenimiento automotriz
- 🔄 **Implementa reintentos automáticos** ante fallos de conexión o límites de uso
- 💰 **Calcula costos** de cada petición basándose en tokens consumidos
- 📊 **Compara modelos** para elegir el más eficiente en latencia y costo
- ✅ **Valida respuestas JSON** con esquemas definidos
- 🧪 **Incluye suite de pruebas** completa con mocks
- 🔀 **Sistema de enrutamiento** con LangChain para diferentes tipos de mensajes
- 🛡️ **Manejo de errores robusto** con fallbacks y try/except

---

## 🛠️ Requisitos

- **Python 3.11+** (probado con 3.12)
- **API Key de Gemini** (obténgala en [Google AI Studio](https://makersuite.google.com/app/apikey))
- **pip** (gestor de paquetes de Python)

---

## 📦 Instalación

```bash
# Clonar el repositorio
git clone https://github.com/carlosegana/ProyectoIA.git
cd ProyectoIA

# Crear y activar entorno virtual
python3 -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
```

**⚠️ Importante:** Abre `.env` y reemplaza `tu_api_key_aqui` por tu API key real. La key va solo en `.env`, nunca en `.env.example`.

---

## 🚀 Cómo ejecutarlo

Desde la raíz del proyecto con el entorno virtual activado:

| Comando | Descripción |
|---------|-------------|
| `python cliente.py` | Ejecuta una consulta de ejemplo al modelo |
| `python -m src.consumir_gemini` | Prueba con salida JSON, muestra latencia y costo |
| `python -m src.consistencia` | Ejecuta prueba de consistencia del banco de prompts |
| `python -m src.evaluacion_modelos` | Compara modelos candidatos (12 llamadas reales) |
| `python generar_resultados.py` | Genera 20 respuestas con métricas de evaluación |
| `python enrutamiento.py` | Ejecuta el sistema de enrutamiento con LangChain |
| `pytest test_cliente.py -v` | Ejecuta pruebas unitarias del cliente |
| `pytest test_orquestacion.py -v` | Ejecuta pruebas de orquestación y manejo de errores |

---

## 📁 Estructura del proyecto

```
ProyectoIA/
├── cliente.py                       # Punto de entrada: consulta de ejemplo
├── enrutamiento.py                  # Sistema de enrutamiento con LangChain
├── generar_resultados.py            # Generador de respuestas con métricas
├── revision_manual.py               # Revisión manual de resultados
├── test_cliente.py                  # Pruebas unitarias del cliente
├── test_orquestacion.py             # Pruebas de orquestación y manejo de errores
├── resultados_metricas.json         # Resultados con métricas F1
├── src/
│   ├── __init__.py
│   ├── consumir_gemini.py           # Funciones principales: armar_peticion, enviar_peticion, etc.
│   ├── consistencia.py              # Prueba de consistencia del banco de prompts
│   ├── evaluacion_modelos.py        # Comparación de modelos (latencia y costo)
│   └── prompts/
│       ├── __init__.py
│       ├── banco.py                 # Banco de prompts con esquemas JSON
│       └── registro_resultados.json # Resultados de prueba de consistencia
├── docs/
│   ├── arquitectura.png / .svg      # Diagrama de arquitectura
│   ├── decision-arquitectura.md     # Justificación de elección de modelo
│   ├── comparacion_modelos.md       # Datos crudos de comparación
│   └── limites_metrica.md          # Documentación de límites de la métrica
├── tests/                           # Directorio de pruebas adicionales
├── requirements.txt                 # Dependencias del proyecto
├── .env.example                     # Plantilla de variables de entorno
└── .gitignore                       # Archivos ignorados por Git
```

---

## 🏗️ Arquitectura

![Arquitectura de la aplicación](docs/arquitectura.png)

El sistema está diseñado en capas:

1. **Capa de cliente** (`cliente.py`) - Punto de entrada
2. **Capa de consumo** (`src/consumir_gemini.py`) - Abstracción de la API
3. **Capa de orquestación** (`enrutamiento.py`) - Enrutamiento y manejo de errores
4. **Capa de evaluación** (`generar_resultados.py`) - Métricas y análisis

---

## 🤖 Modelo seleccionado

**Modelo elegido:** `gemini-3.5-flash-lite`

**Justificación:**
- ⚡ **Baja latencia** (1.36s promedio vs 12.83s de gemini-3.6-flash)
- 💰 **Costo eficiente** (13.6x más económico que gemini-3.6-flash)
- ✅ **Calidad adecuada** para respuestas técnicas de taller mecánico

Ver análisis completo en [docs/decision-arquitectura.md](docs/decision-arquitectura.md)

---

## 🧪 Pruebas

El proyecto incluye dos suites de pruebas:

### Pruebas del Cliente (`test_cliente.py`)
- **28 pruebas** que cubren todas las funciones principales
- Usan mocks para evitar llamadas reales a la API
- Tiempo de ejecución: ~0.20s

```bash
pytest test_cliente.py -v
```

### Pruebas de Orquestación (`test_orquestacion.py`)
- **11 pruebas** para el sistema de enrutamiento y manejo de errores
- Verifica fallbacks, try/except general y clasificación
- Tiempo de ejecución: ~0.84s

```bash
pytest test_orquestacion.py -v
```

---

## 📊 Evaluación de Modelos

Se evaluaron tres modelos con la misma pregunta técnica:

| Modelo | Latencia Promedio | Costo por Petición | Peticiones Exitosas |
|--------|-------------------|-------------------|---------------------|
| gemini-3.6-flash | 12.83s | $0.002478 | 4/4 |
| **gemini-3.5-flash-lite** | **1.36s** | **$0.000182** | **4/4** |
| gemini-2.5-flash | Sin datos | Sin datos | 0/4 |

Datos completos en [docs/comparacion_modelos.md](docs/comparacion_modelos.md)

---

## 🔒 Seguridad

- ✅ `.env` está en `.gitignore` para proteger credenciales
- ✅ `.env.example` solo contiene valores de ejemplo
- ✅ La API key se envía en el header `x-goog-api-key`, no en la URL
- ✅ El historial de Git confirma que nunca se han commitado credenciales reales

---

## 📚 Documentación adicional

- [Decisión de arquitectura](docs/decision-arquitectura.md) - Análisis de selección de modelo
- [Comparación de modelos](docs/comparacion_modelos.md) - Datos crudos de evaluación
- [Límites de la métrica](docs/limites_metrica.md) - Análisis de limitaciones de F1-score

---

## 🛠️ Tecnologías utilizadas

- **Python 3.12** - Lenguaje principal
- **requests** - Cliente HTTP para la API
- **LangChain** - Framework de orquestación
- **pytest** - Framework de pruebas
- **scikit-learn** - Métricas de evaluación
- **python-dotenv** - Gestión de variables de entorno

---
