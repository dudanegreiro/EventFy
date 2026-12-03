from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("A data e hora devem incluir o fuso horario.")
    return value


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    senha: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def validate_email_shape(cls, value: str) -> str:
        normalized = value.strip()
        if "@" not in normalized or "." not in normalized.rsplit("@", 1)[-1]:
            raise ValueError("Informe um e-mail valido.")
        return normalized


class UserRegistrationRequest(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254)
    senha: str = Field(min_length=12, max_length=72)
    tipo_usuario: Literal["ORGANIZADOR", "PRESTADOR"]

    @field_validator("nome")
    @classmethod
    def validate_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("O nome nao pode ficar vazio.")
        return normalized

    @field_validator("senha")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("A senha deve ter no maximo 72 bytes em UTF-8.")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if "@" not in normalized or "." not in normalized.rsplit("@", 1)[-1]:
            raise ValueError("Informe um e-mail valido.")
        return normalized


class UserResponse(BaseModel):
    id_usuario: int
    nome: str
    email: str
    tipo_usuario: Literal["ORGANIZADOR", "PRESTADOR", "ADMINISTRADOR"]


class AdminUserResponse(UserResponse):
    ativo: bool
    criado_em: datetime


class AdminServiceResponse(BaseModel):
    id_servico: int
    id_prestador: int
    nome_prestador: str
    nome: str
    categoria: str
    descricao: str | None
    preco: Decimal
    localizacao: str | None
    ativo: bool
    visivel_catalogo: bool
    criado_em: datetime


class ModerationChangeRequest(BaseModel):
    ativo: bool | None = None
    visivel_catalogo: bool | None = None
    motivo: str = Field(min_length=10, max_length=500)

    @field_validator("motivo")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Informe o motivo da acao administrativa.")
        return normalized

    @model_validator(mode="after")
    def validate_single_action(self) -> "ModerationChangeRequest":
        if (self.ativo is None) == (self.visivel_catalogo is None):
            raise ValueError("Informe ativo ou visivel_catalogo, mas nao ambos.")
        return self


class ModerationActionResponse(BaseModel):
    id_historico_moderacao: int
    acao: Literal[
        "CONTA_DESATIVADA",
        "CONTA_REATIVADA",
        "SERVICO_OCULTADO",
        "SERVICO_RESTAURADO",
    ]
    id_usuario_alvo: int | None
    id_servico_alvo: int | None
    motivo: str
    data_hora: datetime


class ModerationAuditEntry(ModerationActionResponse):
    id_administrador: int
    nome_administrador: str
    nome_usuario_alvo: str | None = None
    nome_servico_alvo: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class PeriodModel(BaseModel):
    data_inicio: datetime
    data_fim: datetime

    @field_validator("data_inicio", "data_fim")
    @classmethod
    def validate_timezone(cls, value: datetime) -> datetime:
        return require_timezone(value)

    @model_validator(mode="after")
    def validate_period(self) -> "PeriodModel":
        if self.data_fim <= self.data_inicio:
            raise ValueError("data_fim deve ser posterior a data_inicio.")
        return self


class EventCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=160)
    descricao: str | None = Field(default=None, max_length=4000)
    data_inicio: datetime
    data_fim: datetime
    local: str = Field(min_length=1, max_length=200)

    @field_validator("data_inicio", "data_fim")
    @classmethod
    def validate_event_timezone(cls, value: datetime) -> datetime:
        return require_timezone(value)

    @field_validator("nome", "local")
    @classmethod
    def validate_nonblank(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("O campo nao pode ficar vazio.")
        return normalized

    @model_validator(mode="after")
    def validate_event_period(self) -> "EventCreate":
        if self.data_fim < self.data_inicio:
            raise ValueError("data_fim deve ser igual ou posterior a data_inicio.")
        return self


class EventUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=160)
    descricao: str | None = Field(default=None, max_length=4000)
    data_inicio: datetime | None = None
    data_fim: datetime | None = None
    local: str | None = Field(default=None, min_length=1, max_length=200)

    @field_validator("data_inicio", "data_fim")
    @classmethod
    def validate_event_timezone(cls, value: datetime | None) -> datetime | None:
        return require_timezone(value) if value is not None else None

    @field_validator("nome", "local")
    @classmethod
    def validate_nonblank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("O campo nao pode ficar vazio.")
        return normalized

    @model_validator(mode="after")
    def validate_patch(self) -> "EventUpdate":
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar.")
        for field in ("nome", "data_inicio", "data_fim", "local"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} nao pode ser nulo.")
        if (
            self.data_inicio is not None
            and self.data_fim is not None
            and self.data_fim < self.data_inicio
        ):
            raise ValueError("data_fim deve ser igual ou posterior a data_inicio.")
        return self


class ReservationCreate(PeriodModel):
    id_evento: int = Field(gt=0)
    id_servico: int = Field(gt=0)
    observacao: str | None = Field(default=None, max_length=2000)


class ServiceEvaluationCreate(BaseModel):
    nota: int = Field(strict=True, ge=1, le=5)


class ReservationDecision(BaseModel):
    decisao: Literal["APROVADA", "RECUSADA"]
    motivo: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_rejection_reason(self) -> "ReservationDecision":
        if self.decisao == "RECUSADA" and len((self.motivo or "").strip()) < 10:
            raise ValueError(
                "A justificativa de recusa deve ter pelo menos 10 caracteres."
            )
        return self


class ReservationCancellation(BaseModel):
    motivo: str = Field(min_length=10, max_length=2000)

    @field_validator("motivo")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 10:
            raise ValueError(
                "A justificativa do cancelamento deve ter pelo menos 10 caracteres."
            )
        return normalized


class PublicService(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_servico: int
    nome: str
    categoria: str
    descricao: str | None
    preco: Decimal
    id_prestador: int
    localizacao: str | None = None
    ativo: bool = True
    visivel_catalogo: bool = True
    arquivos: list["ServiceFile"] = Field(default_factory=list)
    disponibilidades: list["AvailablePeriod"] = Field(default_factory=list)


class ServiceCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=160)
    categoria: str = Field(min_length=1, max_length=80)
    descricao: str | None = Field(default=None, max_length=4000)
    preco: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    localizacao: str = Field(min_length=1, max_length=200)

    @field_validator("nome", "categoria", "localizacao")
    @classmethod
    def validate_service_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("O campo nao pode ficar vazio.")
        return normalized


class ServiceUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=160)
    categoria: str | None = Field(default=None, min_length=1, max_length=80)
    descricao: str | None = Field(default=None, max_length=4000)
    preco: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2,
    )
    localizacao: str | None = Field(default=None, min_length=1, max_length=200)

    @field_validator("nome", "categoria", "localizacao")
    @classmethod
    def validate_service_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip()
        if not normalized:
            raise ValueError("O campo nao pode ficar vazio.")
        return normalized

    @model_validator(mode="after")
    def validate_changes(self) -> "ServiceUpdate":
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo para atualizar.")
        for field in ("nome", "categoria", "preco", "localizacao"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"O campo {field} nao pode ser nulo.")
        return self


class AvailabilityCreate(PeriodModel):
    tipo: Literal["DISPONIVEL", "BLOQUEIO_MANUAL"]
    motivo: str | None = Field(default=None, max_length=500)


class ServiceFile(BaseModel):
    id_arquivo: int
    nome_original: str
    url: str
    tipo_mime: str
    tamanho: int


class AvailablePeriod(BaseModel):
    data_inicio: datetime
    data_fim: datetime


class EventResponse(BaseModel):
    id_evento: int
    id_organizador: int | None = None
    nome: str
    descricao: str | None
    data_inicio: datetime
    data_fim: datetime
    local: str
    criado_em: datetime | None = None


class ReservationResponse(BaseModel):
    id_reserva: int
    id_evento: int
    id_servico: int
    id_solicitante: int
    status: Literal[
        "SOLICITADA",
        "EM_ANALISE",
        "APROVADA",
        "CONFIRMADA",
        "RECUSADA",
        "CANCELADA",
        "EXPIRADA",
        "FINALIZADA",
    ]
    data_inicio: datetime
    data_fim: datetime
    observacao: str | None = None
    motivo_recusa: str | None = None
    criado_em: datetime
    prazo_contratual_dias: Literal[45, 60]
    prazo_contratual_politica: Literal["pma-45d-v1", "pma-60d-v2"]
    prazo_contratual_fim: datetime
    nome_evento: str | None = None
    nome_solicitante: str | None = None


class TransitionResponse(BaseModel):
    id_reserva: int
    status: Literal["EM_ANALISE", "CONFIRMADA"]


class CancellationResponse(BaseModel):
    id_reserva: int
    status: Literal["CANCELADA"]
    motivo: str


class ExpirationResponse(BaseModel):
    quantidade: int
    reservas_expiradas: list[int]


class DecisionResponse(BaseModel):
    id_reserva: int
    status: Literal["APROVADA", "RECUSADA"]
    motivo: str | None = None


class ReservationHistoryEntry(BaseModel):
    id_historico: int
    id_reserva: int
    id_usuario: int | None
    status_anterior: str | None
    status_novo: str
    data_hora: datetime
    observacao: str | None
    motivo: str | None
    autor_nome: str
    autor_perfil: str | None


class RatingCreate(BaseModel):
    """Nota da avaliacao: inteiro de 1 a 5, sem comentario (RF17, RN12, DP05)."""

    model_config = ConfigDict(extra="forbid")

    nota: int = Field(ge=1, le=5, strict=True)


class RatingResponse(BaseModel):
    id_avaliacao: int
    id_reserva: int
    nota: int
    criado_em: datetime
