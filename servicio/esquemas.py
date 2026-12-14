"""Contrato del servicio: qué entra y qué sale. Autor: Carlos Egaña."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

MIN_PREGUNTA = 3
MAX_PREGUNTA = 500


class Consulta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        min_length=MIN_PREGUNTA,
        max_length=MAX_PREGUNTA,
        description=f"Pregunta del usuario, entre {MIN_PREGUNTA} y {MAX_PREGUNTA} caracteres.",
        examples=["Que hace el cliente si hay un TimeoutError?"],
    )

    @field_validator("pregunta")
    @classmethod
    def con_contenido(cls, valor):
        if not any(c.isalnum() for c in valor):
            raise ValueError("La pregunta debe tener al menos una letra o un número.")
        return valor


class Respuesta(BaseModel):
    respuesta: str = Field(description="Texto de la respuesta.")
    fuentes: list[str] = Field(
        description="Documentos del taller que respaldan la respuesta; vacía si no hay respaldo."
    )


class EstadoOrden(BaseModel):
    numero_orden: str = Field(description="Número de la orden de trabajo.")
    estado: str = Field(description="Estado actual según los datos simulados del taller.")


class Salud(BaseModel):
    estado: str = Field(description="'ok' si el servicio atiende peticiones.")
    modo: str = Field(description="'real' usa Gemini; 'simulado' usa modelo y embeddings falsos.")


class SolicitudReembolso(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    numero_orden: str = Field(
        pattern=r"^OT-\d{4}$",
        description="Orden de trabajo a reembolsar, con formato OT-0000.",
        examples=["OT-2210"],
    )
    monto: float = Field(gt=0, le=10000, description="Monto a reembolsar, mayor que 0 y hasta 10000.")


class DecisionReembolso(BaseModel):
    aprobar: bool = Field(description="True aprueba el reembolso; False lo rechaza.")


class Reembolso(BaseModel):
    id: str = Field(description="Identificador de la solicitud.")
    numero_orden: str = Field(description="Orden de trabajo asociada.")
    monto: float = Field(description="Monto solicitado.")
    estado: str = Field(description="'pendiente', 'generado' o 'rechazado'.")


class CampoInvalido(BaseModel):
    campo: str = Field(description="Campo que no cumple la regla.")
    problema: str = Field(description="Qué regla incumple.")


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Código estable del error.")
    mensaje: str = Field(description="Explicación legible del error.")
    campos: list[CampoInvalido] | None = Field(
        default=None, description="Detalle por campo, si aplica."
    )
