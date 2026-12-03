import logging
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from math import ceil
from time import perf_counter
from typing import Any
from uuid import UUID, uuid4

import psycopg
from fastapi import Depends, FastAPI, File, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from psycopg.errors import ExclusionViolation, ForeignKeyViolation, UniqueViolation

from eventfy_api.attachments import (
    MAX_ATTACHMENT_BYTES,
    delete_stored_file,
    resolve_attachment_path,
    save_attachment_bytes,
    validate_attachment_upload,
)
from eventfy_api.config import Settings, get_settings
from eventfy_api.database import get_connection
from eventfy_api.domain import (
    RESERVATION_RESPONSE_SLA,
    can_cancel_reservation,
    can_transition,
    cancellation_window_is_open,
    contract_term_deadline,
    contract_term_policy,
    reservation_expiration_due,
    service_period_is_available,
)
from eventfy_api.errors import ApiError, error_response
from eventfy_api.observability import (
    REQUEST_ID_CTX,
    configure_logging,
    log_critical_alert,
    normalize_request_id,
)
from eventfy_api.schemas import (
    AdminServiceResponse,
    AdminUserResponse,
    AvailabilityCreate,
    CancellationResponse,
    DecisionResponse,
    EventCreate,
    EventResponse,
    EventUpdate,
    ExpirationResponse,
    LoginRequest,
    ModerationActionResponse,
    ModerationAuditEntry,
    ModerationChangeRequest,
    PublicService,
    RatingCreate,
    RatingResponse,
    ReservationCreate,
    ReservationCancellation,
    ReservationDecision,
    ReservationHistoryEntry,
    ReservationResponse,
    ServiceCreate,
    ServiceUpdate,
    TransitionResponse,
    TokenResponse,
    UserRegistrationRequest,
    UserResponse,
    require_timezone,
)
from eventfy_api.security import create_access_token, get_current_user, require_role

configure_logging()
http_logger = logging.getLogger("eventfy.http")
health_logger = logging.getLogger("eventfy.health")
USER_EMAIL_UNIQUE_CONSTRAINT = "usuario_email_lower_uk"

app = FastAPI(
    title="EventFy API",
    version=os.getenv("VERSAO_APP", "0.2.0"),
    description="API REST para catalogo, eventos e fluxo principal de reservas.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    request_id = normalize_request_id(request.headers.get("X-Request-ID"), uuid4().hex)
    request.state.request_id = request_id
    token = REQUEST_ID_CTX.set(request_id)
    started = perf_counter()
    try:
        response = await call_next(request)
    finally:
        REQUEST_ID_CTX.reset(token)

    duration_ms = round((perf_counter() - started) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    extra = {
        "event": "http_request",
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code,
        "duration_ms": duration_ms,
    }
    if response.status_code >= 500:
        extra["alert"] = True
        http_logger.error("Requisicao finalizada com erro de servidor.", extra=extra)
    elif response.status_code >= 400:
        http_logger.warning("Requisicao recusada ou invalida.", extra=extra)
    else:
        http_logger.info("Requisicao processada.", extra=extra)
    return response


LOGIN_MAX_FAILED_ATTEMPTS = 5
LOGIN_FAILURE_WINDOW = timedelta(minutes=15)
LOGIN_LOCKOUT_DURATION = timedelta(minutes=15)


@app.exception_handler(ApiError)
async def handle_api_error(_: Request, exception: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exception.status_code,
        content=error_response(exception.code, exception.message),
        headers=exception.headers,
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(
    _: Request,
    exception: RequestValidationError,
) -> JSONResponse:
    details = [
        {
            "field": ".".join(str(part) for part in error["loc"]),
            "message": error["msg"],
            "code": error["type"],
        }
        for error in exception.errors()
    ]
    return JSONResponse(
        status_code=422,
        content=error_response(
            "VALIDATION_ERROR",
            "A requisicao contem dados invalidos.",
            details,
        ),
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(
    request: Request,
    exception: Exception,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or normalize_request_id(
        request.headers.get("X-Request-ID"), uuid4().hex
    )
    log_critical_alert(
        http_logger,
        event="unhandled_exception",
        message=f"Erro interno nao tratado em {request.method} {request.url.path}.",
        error_type=type(exception).__name__,
        error_code="INTERNAL_ERROR",
        request_id=request_id,
    )
    return JSONResponse(
        status_code=500,
        content=error_response("INTERNAL_ERROR", "Erro interno inesperado."),
        headers={"X-Request-ID": request_id},
    )


@app.get("/api/health")
def health(
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    try:
        with psycopg.connect(settings.url_do_banco, connect_timeout=3) as conn:
            conn.execute("SELECT 1").fetchone()
    except psycopg.Error as exc:
        log_critical_alert(
            health_logger,
            event="database_unavailable",
            message="Falha de conectividade com o PostgreSQL no health check.",
            error_type=type(exc).__name__,
            error_code="DATABASE_UNAVAILABLE",
        )
        return JSONResponse(
            status_code=503,
            content={
                "status": "degraded",
                "version": settings.versao_app,
                "environment": settings.ambiente,
                "database": "unavailable",
            },
        )
    return JSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "version": settings.versao_app,
            "environment": settings.ambiente,
            "database": "ok",
        },
    )


@app.post("/api/auth/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    settings: Settings = Depends(get_settings),
    connection: psycopg.Connection = Depends(get_connection),
) -> TokenResponse:
    email = request.email.strip().lower()
    now = datetime.now(timezone.utc)
    connection.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
        (email,),
    )
    attempt = connection.execute(
        """
        SELECT falhas, janela_inicio, bloqueado_ate
        FROM public.tentativa_login
        WHERE email_digest = digest(%s, 'sha256')
        FOR UPDATE
        """,
        (email,),
    ).fetchone()
    if attempt and attempt["bloqueado_ate"] and attempt["bloqueado_ate"] > now:
        retry_after = max(1, ceil((attempt["bloqueado_ate"] - now).total_seconds()))
        raise ApiError(
            429,
            "LOGIN_RATE_LIMITED",
            "Muitas tentativas de login. Tente novamente mais tarde.",
            {"Retry-After": str(retry_after)},
        )

    user = connection.execute(
        """
        SELECT id_usuario, tipo_usuario
        FROM public.usuario
        WHERE lower(email) = lower(%s)
          AND ativo
          AND senha_hash = crypt(%s, senha_hash)
        """,
        (email, request.senha),
    ).fetchone()
    if user is None:
        if attempt and attempt["janela_inicio"] > now - LOGIN_FAILURE_WINDOW:
            failures = attempt["falhas"] + 1
            window_started = attempt["janela_inicio"]
        else:
            failures = 1
            window_started = now
        locked_until = (
            now + LOGIN_LOCKOUT_DURATION
            if failures >= LOGIN_MAX_FAILED_ATTEMPTS
            else None
        )
        connection.execute(
            """
            INSERT INTO public.tentativa_login (
                email_digest, falhas, janela_inicio, bloqueado_ate, atualizado_em
            )
            VALUES (digest(%s, 'sha256'), %s, %s, %s, %s)
            ON CONFLICT (email_digest) DO UPDATE SET
                falhas = EXCLUDED.falhas,
                janela_inicio = EXCLUDED.janela_inicio,
                bloqueado_ate = EXCLUDED.bloqueado_ate,
                atualizado_em = EXCLUDED.atualizado_em
            """,
            (email, failures, window_started, locked_until, now),
        )
        # Failed-attempt counters must persist despite the API error response.
        connection.commit()
        if locked_until is not None:
            raise ApiError(
                429,
                "LOGIN_RATE_LIMITED",
                "Muitas tentativas de login. Tente novamente mais tarde.",
                {"Retry-After": str(ceil(LOGIN_LOCKOUT_DURATION.total_seconds()))},
            )
        raise ApiError(
            401,
            "INVALID_CREDENTIALS",
            "E-mail ou senha invalidos.",
            {"WWW-Authenticate": "Bearer"},
        )
    connection.execute(
        "DELETE FROM public.tentativa_login WHERE email_digest = digest(%s, 'sha256')",
        (email,),
    )
    expires_at = now + timedelta(minutes=settings.duracao_token_minutos)
    token_id = uuid4()
    connection.execute(
        "DELETE FROM public.sessao_autenticacao WHERE expira_em <= %s",
        (now,),
    )
    connection.execute(
        """
        INSERT INTO public.sessao_autenticacao (token_id, id_usuario, expira_em)
        VALUES (%s, %s, %s)
        """,
        (token_id, user["id_usuario"], expires_at),
    )
    return TokenResponse(
        access_token=create_access_token(
            user["id_usuario"],
            user["tipo_usuario"],
            token_id,
            settings,
        )
    )


@app.post("/api/auth/register", status_code=201, response_model=UserResponse)
def register(
    request: UserRegistrationRequest,
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    user = connection.execute(
        """
        INSERT INTO public.usuario (nome, email, senha_hash, tipo_usuario)
        VALUES (%s, %s, crypt(%s, gen_salt('bf', 12)), %s)
        RETURNING id_usuario, nome, email, tipo_usuario
        """,
        (
            request.nome,
            request.email,
            request.senha,
            request.tipo_usuario,
        ),
    ).fetchone()
    return user


@app.post("/api/auth/logout", status_code=204)
def logout(
    user: dict[str, Any] = Depends(get_current_user),
    connection: psycopg.Connection = Depends(get_connection),
) -> None:
    connection.execute(
        """
        UPDATE public.sessao_autenticacao
        SET revogada_em = now()
        WHERE token_id = %s AND revogada_em IS NULL
        """,
        (user["_token_id"],),
    )


def _lock_active_administrator(
    connection: psycopg.Connection,
    administrator_id: int,
) -> None:
    connection.execute("SELECT pg_advisory_xact_lock(40, 1)")
    active_administrator = connection.execute(
        """
        SELECT id_usuario
        FROM public.usuario
        WHERE id_usuario = %s
          AND tipo_usuario = 'ADMINISTRADOR'
          AND ativo
        FOR SHARE
        """,
        (administrator_id,),
    ).fetchone()
    if active_administrator is None:
        raise ApiError(
            401,
            "UNAUTHENTICATED",
            "A sessao administrativa nao esta mais ativa.",
            {"WWW-Authenticate": "Bearer"},
        )


@app.get("/api/admin/usuarios", response_model=list[AdminUserResponse])
def list_users_for_moderation(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_role("ADMINISTRADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> list[dict[str, Any]]:
    return connection.execute(
        """
        SELECT id_usuario, nome, email, tipo_usuario, ativo, criado_em
        FROM public.usuario
        ORDER BY id_usuario
        LIMIT %s OFFSET %s
        """,
        (limit, offset),
    ).fetchall()


@app.patch(
    "/api/admin/usuarios/{user_id}/status",
    response_model=ModerationActionResponse,
)
def moderate_user_status(
    user_id: int,
    request: ModerationChangeRequest,
    administrator: dict[str, Any] = Depends(require_role("ADMINISTRADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    if request.ativo is None:
        raise ApiError(
            422,
            "INVALID_MODERATION_ACTION",
            "Esta rota aceita somente alteracoes do estado da conta.",
        )
    if user_id == administrator["id_usuario"] and not request.ativo:
        raise ApiError(
            409,
            "CANNOT_DEACTIVATE_SELF",
            "O administrador autenticado nao pode desativar a propria conta.",
        )

    _lock_active_administrator(connection, administrator["id_usuario"])
    target = connection.execute(
        """
        SELECT id_usuario, ativo, tipo_usuario
        FROM public.usuario
        WHERE id_usuario = %s
        FOR UPDATE
        """,
        (user_id,),
    ).fetchone()
    if target is None:
        raise ApiError(404, "USER_NOT_FOUND", "Conta nao encontrada.")
    if target["ativo"] == request.ativo:
        raise ApiError(
            409,
            "ACCOUNT_STATUS_UNCHANGED",
            "A conta ja esta no estado solicitado.",
        )
    if (
        target["tipo_usuario"] == "ADMINISTRADOR"
        and target["ativo"]
        and not request.ativo
    ):
        active_admins = connection.execute(
            """
            SELECT count(*) AS quantidade
            FROM public.usuario
            WHERE tipo_usuario = 'ADMINISTRADOR' AND ativo
            """
        ).fetchone()["quantidade"]
        if active_admins <= 1:
            raise ApiError(
                409,
                "LAST_ACTIVE_ADMIN",
                "A ultima conta administradora ativa nao pode ser desativada.",
            )

    updated = connection.execute(
        """
        UPDATE public.usuario
        SET ativo = %s, atualizado_em = now()
        WHERE id_usuario = %s
        RETURNING id_usuario
        """,
        (request.ativo, user_id),
    ).fetchone()
    if not request.ativo:
        connection.execute(
            """
            UPDATE public.sessao_autenticacao
            SET revogada_em = now()
            WHERE id_usuario = %s AND revogada_em IS NULL
            """,
            (user_id,),
        )
        if target["tipo_usuario"] == "PRESTADOR":
            connection.execute(
                """
                UPDATE public.servico
                SET visivel_catalogo = false, atualizado_em = now()
                WHERE id_prestador = %s
                  AND visivel_catalogo
                """,
                (user_id,),
            )

    action = "CONTA_REATIVADA" if request.ativo else "CONTA_DESATIVADA"
    return connection.execute(
        """
        INSERT INTO public.historico_moderacao (
            id_administrador, id_usuario_alvo, acao, motivo
        )
        VALUES (%s, %s, %s, %s)
        RETURNING id_historico_moderacao, acao, id_usuario_alvo,
                  id_servico_alvo, motivo, data_hora
        """,
        (administrator["id_usuario"], updated["id_usuario"], action, request.motivo),
    ).fetchone()


@app.get("/api/admin/servicos", response_model=list[AdminServiceResponse])
def list_services_for_moderation(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_role("ADMINISTRADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> list[dict[str, Any]]:
    return connection.execute(
        """
        SELECT s.id_servico, s.id_prestador, u.nome AS nome_prestador,
               s.nome, s.categoria, s.descricao, s.preco, s.localizacao,
               s.ativo, s.visivel_catalogo, s.criado_em
        FROM public.servico AS s
        JOIN public.usuario AS u ON u.id_usuario = s.id_prestador
        ORDER BY s.id_servico
        LIMIT %s OFFSET %s
        """,
        (limit, offset),
    ).fetchall()


@app.patch(
    "/api/admin/servicos/{service_id}/visibilidade",
    response_model=ModerationActionResponse,
)
def moderate_service_visibility(
    service_id: int,
    request: ModerationChangeRequest,
    administrator: dict[str, Any] = Depends(require_role("ADMINISTRADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    if request.visivel_catalogo is None:
        raise ApiError(
            422,
            "INVALID_MODERATION_ACTION",
            "Esta rota aceita somente alteracoes de visibilidade da publicacao.",
        )
    _lock_active_administrator(connection, administrator["id_usuario"])
    service = connection.execute(
        """
        SELECT id_servico, visivel_catalogo
        FROM public.servico
        WHERE id_servico = %s
        FOR UPDATE
        """,
        (service_id,),
    ).fetchone()
    if service is None:
        raise ApiError(404, "SERVICE_NOT_FOUND", "Servico nao encontrado.")
    if service["visivel_catalogo"] == request.visivel_catalogo:
        raise ApiError(
            409,
            "SERVICE_VISIBILITY_UNCHANGED",
            "A publicacao ja esta no estado de visibilidade solicitado.",
        )

    updated = connection.execute(
        """
        UPDATE public.servico
        SET visivel_catalogo = %s, atualizado_em = now()
        WHERE id_servico = %s
        RETURNING id_servico
        """,
        (request.visivel_catalogo, service_id),
    ).fetchone()
    action = "SERVICO_RESTAURADO" if request.visivel_catalogo else "SERVICO_OCULTADO"
    return connection.execute(
        """
        INSERT INTO public.historico_moderacao (
            id_administrador, id_servico_alvo, acao, motivo
        )
        VALUES (%s, %s, %s, %s)
        RETURNING id_historico_moderacao, acao, id_usuario_alvo,
                  id_servico_alvo, motivo, data_hora
        """,
        (
            administrator["id_usuario"],
            updated["id_servico"],
            action,
            request.motivo,
        ),
    ).fetchone()


@app.get("/api/admin/moderacoes", response_model=list[ModerationAuditEntry])
def list_moderation_history(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_role("ADMINISTRADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> list[dict[str, Any]]:
    return connection.execute(
        """
        SELECT h.id_historico_moderacao, h.id_administrador,
               admin.nome AS nome_administrador, h.id_usuario_alvo,
               target_user.nome AS nome_usuario_alvo, h.id_servico_alvo,
               target_service.nome AS nome_servico_alvo, h.acao, h.motivo,
               h.data_hora
        FROM public.historico_moderacao AS h
        JOIN public.usuario AS admin
          ON admin.id_usuario = h.id_administrador
        LEFT JOIN public.usuario AS target_user
          ON target_user.id_usuario = h.id_usuario_alvo
        LEFT JOIN public.servico AS target_service
          ON target_service.id_servico = h.id_servico_alvo
        ORDER BY h.data_hora DESC, h.id_historico_moderacao DESC
        LIMIT %s OFFSET %s
        """,
        (limit, offset),
    ).fetchall()


def _validate_catalog_period(
    data_inicio: datetime | None,
    data_fim: datetime | None,
) -> bool:
    if (data_inicio is None) != (data_fim is None):
        raise ApiError(
            422,
            "INVALID_AVAILABILITY_FILTER",
            "Informe data_inicio e data_fim juntos para filtrar disponibilidade.",
        )
    if data_inicio is None or data_fim is None:
        return False
    try:
        require_timezone(data_inicio)
        require_timezone(data_fim)
    except ValueError as exception:
        raise ApiError(
            422,
            "INVALID_AVAILABILITY_FILTER",
            str(exception),
        ) from exception
    if data_fim <= data_inicio:
        raise ApiError(
            422,
            "INVALID_AVAILABILITY_FILTER",
            "data_fim deve ser posterior a data_inicio.",
        )
    return True


def _service_has_active_reservations(
    connection: psycopg.Connection,
    service_id: int,
) -> bool:
    return connection.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM public.reserva
            WHERE id_servico = %s
              AND ativo
              AND status IN ('SOLICITADA', 'EM_ANALISE', 'APROVADA', 'CONFIRMADA')
        ) AS possui_reservas_ativas
        """,
        (service_id,),
    ).fetchone()["possui_reservas_ativas"]


def _event_has_active_reservations(
    connection: psycopg.Connection,
    event_id: int,
) -> bool:
    return connection.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM public.reserva
            WHERE id_evento = %s
              AND ativo
              AND status IN ('SOLICITADA', 'EM_ANALISE', 'APROVADA', 'CONFIRMADA')
        ) AS possui_reservas_ativas
        """,
        (event_id,),
    ).fetchone()["possui_reservas_ativas"]


def _owned_event(
    connection: psycopg.Connection,
    event_id: int,
    user: dict[str, Any],
) -> dict[str, Any]:
    event = connection.execute(
        """
        SELECT id_evento, id_organizador, nome, descricao,
               data_inicio, data_fim, local, ativo
        FROM public.evento
        WHERE id_evento = %s
        FOR UPDATE
        """,
        (event_id,),
    ).fetchone()
    if event is None:
        raise ApiError(404, "EVENT_NOT_FOUND", "Evento nao encontrado.")
    if event["id_organizador"] != user["id_usuario"]:
        raise ApiError(403, "FORBIDDEN", "Voce nao e titular deste evento.")
    if not event["ativo"]:
        raise ApiError(409, "EVENT_INACTIVE", "O evento ja esta desativado.")
    return event


def _owned_service(
    connection: psycopg.Connection,
    service_id: int,
    user: dict[str, Any],
) -> dict[str, Any]:
    service = connection.execute(
        """
        SELECT id_servico, id_prestador, nome, categoria, descricao,
               preco, localizacao, ativo
        FROM public.servico
        WHERE id_servico = %s
        FOR UPDATE
        """,
        (service_id,),
    ).fetchone()
    if service is None:
        raise ApiError(404, "SERVICE_NOT_FOUND", "Servico nao encontrado.")
    if service["id_prestador"] != user["id_usuario"]:
        raise ApiError(403, "FORBIDDEN", "Voce nao e titular deste servico.")
    return service


@app.get("/api/servicos", response_model=list[PublicService])
def list_services(
    categoria: str | None = None,
    termo: str | None = Query(default=None, max_length=160),
    preco_minimo: Decimal | None = Query(default=None, ge=0),
    preco_maximo: Decimal | None = Query(default=None, ge=0),
    localizacao: str | None = Query(default=None, max_length=200),
    data_inicio: datetime | None = None,
    data_fim: datetime | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    connection: psycopg.Connection = Depends(get_connection),
) -> list[dict[str, Any]]:
    has_availability_filter = _validate_catalog_period(data_inicio, data_fim)
    if (
        preco_minimo is not None
        and preco_maximo is not None
        and preco_maximo < preco_minimo
    ):
        raise ApiError(
            422,
            "INVALID_PRICE_RANGE",
            "preco_maximo deve ser maior ou igual a preco_minimo.",
        )

    normalized_term = termo.strip() if termo and termo.strip() else None
    normalized_location = (
        localizacao.strip() if localizacao and localizacao.strip() else None
    )
    search_pattern = f"%{normalized_term}%" if normalized_term else None
    location_pattern = f"%{normalized_location}%" if normalized_location else None
    rows = connection.execute(
        """
        SELECT s.id_servico, s.nome, s.categoria, s.descricao,
               s.preco, s.id_prestador, s.localizacao, s.ativo,
               s.visivel_catalogo
        FROM public.servico AS s
        JOIN public.usuario AS u ON u.id_usuario = s.id_prestador
        WHERE s.ativo AND s.visivel_catalogo AND u.ativo
          AND (%s::text IS NULL OR lower(s.categoria) = lower(%s))
          AND (
              %s::text IS NULL
              OR s.nome ILIKE %s
              OR coalesce(s.descricao, '') ILIKE %s
          )
          AND (%s::numeric IS NULL OR s.preco >= %s)
          AND (%s::numeric IS NULL OR s.preco <= %s)
          AND (
              %s::text IS NULL
              OR coalesce(s.localizacao, '') ILIKE %s
          )
          AND (
              NOT %s
              OR (
                  EXISTS (
                      SELECT 1
                      FROM public.disponibilidade_servico AS d
                      WHERE d.id_servico = s.id_servico
                        AND d.ativo
                        AND d.tipo = 'DISPONIVEL'
                        AND d.data_inicio <= %s
                        AND d.data_fim >= %s
                  )
                  AND NOT EXISTS (
                      SELECT 1
                      FROM public.disponibilidade_servico AS d
                      WHERE d.id_servico = s.id_servico
                        AND d.ativo
                        AND d.tipo = 'BLOQUEIO_MANUAL'
                        AND tstzrange(d.data_inicio, d.data_fim, '[)')
                            && tstzrange(%s, %s, '[)')
                  )
                  AND NOT EXISTS (
                      SELECT 1
                      FROM public.reserva AS r
                      WHERE r.id_servico = s.id_servico
                        AND r.ativo
                        AND r.status IN (
                            'SOLICITADA', 'EM_ANALISE', 'APROVADA', 'CONFIRMADA'
                        )
                        AND tstzrange(r.data_inicio, r.data_fim, '[)')
                            && tstzrange(%s, %s, '[)')
                  )
              )
          )
        ORDER BY s.id_servico
        LIMIT %s OFFSET %s
        """,
        (
            categoria,
            categoria,
            normalized_term,
            search_pattern,
            search_pattern,
            preco_minimo,
            preco_minimo,
            preco_maximo,
            preco_maximo,
            normalized_location,
            location_pattern,
            has_availability_filter,
            data_inicio,
            data_fim,
            data_inicio,
            data_fim,
            data_inicio,
            data_fim,
            limit,
            offset,
        ),
    ).fetchall()
    return rows


@app.get("/api/servicos/{service_id}", response_model=PublicService)
def get_service(
    service_id: int,
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    service = connection.execute(
        """
        SELECT s.id_servico, s.nome, s.categoria, s.descricao, s.preco,
               s.id_prestador, s.localizacao, s.ativo, s.visivel_catalogo
        FROM public.servico AS s
        JOIN public.usuario AS u ON u.id_usuario = s.id_prestador
        WHERE s.id_servico = %s AND s.ativo AND s.visivel_catalogo
          AND u.ativo
        """,
        (service_id,),
    ).fetchone()
    if service is None:
        raise ApiError(404, "SERVICE_NOT_FOUND", "Servico nao encontrado.")
    files = connection.execute(
        """
        SELECT id_arquivo, nome_original, url, tipo_mime, tamanho
        FROM public.arquivo
        WHERE id_servico = %s AND ativo
        ORDER BY id_arquivo
        """,
        (service_id,),
    ).fetchall()
    availability = connection.execute(
        """
        SELECT data_inicio, data_fim
        FROM public.disponibilidade_servico
        WHERE id_servico = %s AND ativo AND tipo = 'DISPONIVEL'
        ORDER BY data_inicio
        """,
        (service_id,),
    ).fetchall()
    return {
        **service,
        "arquivos": files,
        "disponibilidades": availability,
    }


@app.post("/api/servicos", status_code=201, response_model=PublicService)
def create_service(
    request: ServiceCreate,
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    return connection.execute(
        """
        INSERT INTO public.servico (
            id_prestador, nome, categoria, descricao, preco, localizacao
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id_servico, id_prestador, nome, categoria, descricao,
                  preco, localizacao, ativo, visivel_catalogo
        """,
        (
            user["id_usuario"],
            request.nome,
            request.categoria,
            request.descricao,
            request.preco,
            request.localizacao,
        ),
    ).fetchone()


@app.get("/api/prestador/servicos", response_model=list[PublicService])
def list_provider_services(
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> list[dict[str, Any]]:
    return connection.execute(
        """
        SELECT id_servico, id_prestador, nome, categoria, descricao,
               preco, localizacao, ativo, visivel_catalogo
        FROM public.servico
        WHERE id_prestador = %s
        ORDER BY id_servico
        """,
        (user["id_usuario"],),
    ).fetchall()


@app.patch("/api/servicos/{service_id}", response_model=PublicService)
def update_service(
    service_id: int,
    request: ServiceUpdate,
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    _owned_service(connection, service_id, user)
    changes = request.model_dump(exclude_unset=True)
    if {"preco", "localizacao"}.intersection(
        changes
    ) and _service_has_active_reservations(connection, service_id):
        raise ApiError(
            409,
            "SERVICE_HAS_ACTIVE_RESERVATIONS",
            "Preco e localizacao nao podem ser alterados enquanto houver reservas ativas.",
        )
    assignments = ", ".join(f"{field} = %s" for field in changes)
    values = list(changes.values()) + [service_id]
    updated = connection.execute(
        f"""
        UPDATE public.servico
        SET {assignments}, atualizado_em = now()
        WHERE id_servico = %s
        RETURNING id_servico, id_prestador, nome, categoria, descricao,
                  preco, localizacao, ativo, visivel_catalogo
        """,
        values,
    ).fetchone()
    return updated


@app.delete("/api/servicos/{service_id}", status_code=204)
def deactivate_service(
    service_id: int,
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> None:
    service = _owned_service(connection, service_id, user)
    if not service["ativo"]:
        raise ApiError(409, "SERVICE_ALREADY_INACTIVE", "O servico ja esta desativado.")
    if _service_has_active_reservations(connection, service_id):
        raise ApiError(
            409,
            "SERVICE_HAS_ACTIVE_RESERVATIONS",
            "O servico nao pode ser desativado enquanto houver reservas ativas.",
        )
    connection.execute(
        """
        UPDATE public.servico
        SET ativo = false, atualizado_em = now()
        WHERE id_servico = %s
        """,
        (service_id,),
    )


@app.post(
    "/api/servicos/{service_id}/disponibilidades",
    status_code=201,
)
def add_service_availability(
    service_id: int,
    request: AvailabilityCreate,
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    service = _owned_service(connection, service_id, user)
    if not service["ativo"]:
        raise ApiError(
            409, "SERVICE_INACTIVE", "Nao e possivel editar servico inativo."
        )
    if _service_has_active_reservations(connection, service_id):
        raise ApiError(
            409,
            "SERVICE_HAS_ACTIVE_RESERVATIONS",
            "A disponibilidade nao pode ser alterada enquanto houver reservas ativas.",
        )
    availability = connection.execute(
        """
        INSERT INTO public.disponibilidade_servico (
            id_servico, data_inicio, data_fim, tipo, motivo
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id_disponibilidade, id_servico, data_inicio, data_fim,
                  tipo, motivo, ativo
        """,
        (
            service_id,
            request.data_inicio,
            request.data_fim,
            request.tipo,
            request.motivo,
        ),
    ).fetchone()
    return availability


@app.get("/api/servicos/{service_id}/disponibilidades")
def list_service_availability(
    service_id: int,
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> list[dict[str, Any]]:
    _owned_service(connection, service_id, user)
    return connection.execute(
        """
        SELECT id_disponibilidade, id_servico, data_inicio, data_fim,
               tipo, motivo, ativo
        FROM public.disponibilidade_servico
        WHERE id_servico = %s
        ORDER BY data_inicio, id_disponibilidade
        """,
        (service_id,),
    ).fetchall()


@app.delete(
    "/api/servicos/{service_id}/disponibilidades/{availability_id}",
    status_code=204,
)
def deactivate_service_availability(
    service_id: int,
    availability_id: int,
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> None:
    _owned_service(connection, service_id, user)
    if _service_has_active_reservations(connection, service_id):
        raise ApiError(
            409,
            "SERVICE_HAS_ACTIVE_RESERVATIONS",
            "A disponibilidade nao pode ser alterada enquanto houver reservas ativas.",
        )
    result = connection.execute(
        """
        UPDATE public.disponibilidade_servico
        SET ativo = false
        WHERE id_disponibilidade = %s
          AND id_servico = %s
          AND ativo
        """,
        (availability_id, service_id),
    )
    if result.rowcount == 0:
        raise ApiError(
            404,
            "AVAILABILITY_NOT_FOUND",
            "Periodo de disponibilidade nao encontrado.",
        )


@app.post(
    "/api/servicos/{service_id}/arquivos",
    status_code=201,
)
def upload_service_file(
    service_id: int,
    file: UploadFile = File(...),
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    service = _owned_service(connection, service_id, user)
    if not service["ativo"]:
        raise ApiError(
            409, "SERVICE_INACTIVE", "Nao e possivel editar servico inativo."
        )
    if _service_has_active_reservations(connection, service_id):
        raise ApiError(
            409,
            "SERVICE_HAS_ACTIVE_RESERVATIONS",
            "Anexos nao podem ser alterados enquanto houver reservas ativas.",
        )

    content = file.file.read(MAX_ATTACHMENT_BYTES + 1)
    filename, detected_type = validate_attachment_upload(
        file.filename, file.content_type, content
    )

    file_key = uuid4()
    file_path = save_attachment_bytes(settings.local_dos_arquivos, file_key, content)

    file_url = f"/api/arquivos/{file_key}"
    try:
        metadata = connection.execute(
            """
            INSERT INTO public.arquivo (
                id_servico, nome_original, url, tipo_mime, tamanho
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id_arquivo, id_servico, nome_original, url,
                      tipo_mime, tamanho, ativo, criado_em
            """,
            (
                service_id,
                filename,
                file_url,
                detected_type,
                len(content),
            ),
        ).fetchone()
        connection.commit()
    except psycopg.Error:
        delete_stored_file(file_path)
        raise
    return metadata


@app.get("/api/arquivos/{file_key}")
def download_service_file(
    file_key: UUID,
    connection: psycopg.Connection = Depends(get_connection),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    file_record = connection.execute(
        """
        SELECT f.nome_original, f.tipo_mime, f.url
        FROM public.arquivo AS f
        JOIN public.servico AS s ON s.id_servico = f.id_servico
        WHERE f.url = %s AND f.ativo AND s.ativo AND s.visivel_catalogo
        """,
        (f"/api/arquivos/{file_key}",),
    ).fetchone()
    if file_record is None:
        raise ApiError(404, "FILE_NOT_FOUND", "Arquivo nao encontrado.")
    file_path = resolve_attachment_path(settings.local_dos_arquivos, file_key)
    if not file_path.is_file():
        raise ApiError(404, "FILE_NOT_FOUND", "Arquivo nao encontrado.")
    return FileResponse(
        file_path,
        media_type=file_record["tipo_mime"],
        filename=file_record["nome_original"],
    )


@app.delete(
    "/api/servicos/{service_id}/arquivos/{file_id}",
    status_code=204,
)
def deactivate_service_file(
    service_id: int,
    file_id: int,
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> None:
    _owned_service(connection, service_id, user)
    if _service_has_active_reservations(connection, service_id):
        raise ApiError(
            409,
            "SERVICE_HAS_ACTIVE_RESERVATIONS",
            "Anexos nao podem ser alterados enquanto houver reservas ativas.",
        )
    result = connection.execute(
        """
        UPDATE public.arquivo
        SET ativo = false
        WHERE id_arquivo = %s AND id_servico = %s AND ativo
        """,
        (file_id, service_id),
    )
    if result.rowcount == 0:
        raise ApiError(404, "FILE_NOT_FOUND", "Arquivo nao encontrado.")


@app.post("/api/eventos", status_code=201, response_model=EventResponse)
def create_event(
    request: EventCreate,
    user: dict[str, Any] = Depends(require_role("ORGANIZADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    event = connection.execute(
        """
        INSERT INTO public.evento (
            id_organizador, nome, descricao, data_inicio, data_fim, local
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id_evento, id_organizador, nome, descricao,
                  data_inicio, data_fim, local, criado_em
        """,
        (
            user["id_usuario"],
            request.nome,
            request.descricao,
            request.data_inicio,
            request.data_fim,
            request.local,
        ),
    ).fetchone()
    return event


@app.get("/api/eventos", response_model=list[EventResponse])
def list_events(
    user: dict[str, Any] = Depends(require_role("ORGANIZADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> list[dict[str, Any]]:
    return connection.execute(
        """
        SELECT id_evento, nome, descricao, data_inicio, data_fim, local
        FROM public.evento
        WHERE id_organizador = %s AND ativo
        ORDER BY data_inicio, id_evento
        """,
        (user["id_usuario"],),
    ).fetchall()


@app.patch("/api/eventos/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    request: EventUpdate,
    user: dict[str, Any] = Depends(require_role("ORGANIZADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    event = _owned_event(connection, event_id, user)
    changes = request.model_dump(exclude_unset=True)

    start = changes.get("data_inicio", event["data_inicio"])
    end = changes.get("data_fim", event["data_fim"])
    if end < start:
        raise ApiError(
            422,
            "INVALID_EVENT_PERIOD",
            "O fim do evento deve ser igual ou posterior ao inicio.",
        )

    protected_fields = {"data_inicio", "data_fim", "local"}
    changed_protected_fields = {
        field
        for field in protected_fields.intersection(changes)
        if changes[field] != event[field]
    }
    if changed_protected_fields and _event_has_active_reservations(
        connection, event_id
    ):
        raise ApiError(
            409,
            "EVENT_HAS_ACTIVE_RESERVATIONS",
            "Periodo e local nao podem ser alterados enquanto houver reservas ativas.",
        )

    assignments = ", ".join(f"{field} = %s" for field in changes)
    return connection.execute(
        f"""
        UPDATE public.evento
        SET {assignments}, atualizado_em = now()
        WHERE id_evento = %s
        RETURNING id_evento, id_organizador, nome, descricao,
                  data_inicio, data_fim, local, criado_em
        """,
        (*changes.values(), event_id),
    ).fetchone()


@app.delete("/api/eventos/{event_id}", status_code=204)
def deactivate_event(
    event_id: int,
    user: dict[str, Any] = Depends(require_role("ORGANIZADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> None:
    _owned_event(connection, event_id, user)
    if _event_has_active_reservations(connection, event_id):
        raise ApiError(
            409,
            "EVENT_HAS_ACTIVE_RESERVATIONS",
            "O evento nao pode ser desativado enquanto houver reservas ativas.",
        )
    connection.execute(
        """
        UPDATE public.evento
        SET ativo = false, atualizado_em = now()
        WHERE id_evento = %s
        """,
        (event_id,),
    )


def _reservation_for_user(
    connection: psycopg.Connection,
    reservation_id: int,
    user: dict[str, Any],
) -> dict[str, Any]:
    reservation = connection.execute(
        """
        SELECT r.id_reserva, r.id_evento, r.id_servico, r.id_solicitante,
               r.status, r.data_inicio, r.data_fim, r.observacao,
               r.motivo_recusa, r.criado_em,
               r.prazo_contratual_dias, r.prazo_contratual_politica,
               e.id_organizador,
               e.data_inicio AS evento_data_inicio, s.id_prestador
               r.motivo_recusa, r.criado_em, e.id_organizador,
               e.data_inicio AS evento_data_inicio, s.id_prestador,
               e.nome AS nome_evento, u.nome AS nome_solicitante
        FROM public.reserva AS r
        JOIN public.evento AS e ON e.id_evento = r.id_evento
        JOIN public.servico AS s ON s.id_servico = r.id_servico
        JOIN public.usuario AS u ON u.id_usuario = r.id_solicitante
        WHERE r.id_reserva = %s AND r.ativo
        FOR UPDATE OF r
        """,
        (reservation_id,),
    ).fetchone()
    if reservation is None:
        raise ApiError(404, "RESERVATION_NOT_FOUND", "Reserva nao encontrada.")

    is_organizer = (
        user["tipo_usuario"] == "ORGANIZADOR"
        and user["id_usuario"] == reservation["id_solicitante"]
        and user["id_usuario"] == reservation["id_organizador"]
    )
    is_provider = (
        user["tipo_usuario"] == "PRESTADOR"
        and user["id_usuario"] == reservation["id_prestador"]
    )
    if not (is_organizer or is_provider):
        raise ApiError(
            403,
            "FORBIDDEN",
            "Voce nao participa desta reserva.",
        )
    if _expire_if_overdue(connection, reservation):
        connection.commit()
    return _with_contract_term(reservation)


def _record_transition(
    connection: psycopg.Connection,
    reservation_id: int,
    actor_id: int | None,
    previous_status: str | None,
    new_status: str,
    note: str | None = None,
    reason: str | None = None,
) -> None:
    connection.execute(
        """
        INSERT INTO public.historico_reserva (
            id_reserva, id_usuario, status_anterior, status_novo,
            observacao, motivo
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (
            reservation_id,
            actor_id,
            previous_status,
            new_status,
            note,
            reason,
        ),
    )


def _expiration_started_at(
    connection: psycopg.Connection,
    reservation: dict[str, Any],
) -> datetime:
    if reservation["status"] == "SOLICITADA":
        return reservation["criado_em"]
    status = reservation["status"]
    entered_at = connection.execute(
        """
        SELECT max(data_hora) AS entrou_em
        FROM public.historico_reserva
        WHERE id_reserva = %s AND status_novo = %s
        """,
        (reservation["id_reserva"], status),
    ).fetchone()["entrou_em"]
    return entered_at or reservation["criado_em"]


def _transition_to_expired(
    connection: psycopg.Connection,
    reservation: dict[str, Any],
) -> None:
    previous_status = reservation["status"]
    connection.execute(
        """
        UPDATE public.reserva
        SET status = 'EXPIRADA', atualizado_em = now()
        WHERE id_reserva = %s
        """,
        (reservation["id_reserva"],),
    )
    connection.execute(
        """
        UPDATE public.disponibilidade_servico
        SET ativo = false
        WHERE id_reserva = %s AND ativo
        """,
        (reservation["id_reserva"],),
    )
    _record_transition(
        connection,
        reservation["id_reserva"],
        None,
        previous_status,
        "EXPIRADA",
        "Prazo de 48 horas sem resposta expirado.",
    )
    reservation["status"] = "EXPIRADA"


def _expire_if_overdue(
    connection: psycopg.Connection,
    reservation: dict[str, Any],
) -> bool:
    if reservation["status"] not in {"SOLICITADA", "EM_ANALISE", "APROVADA"}:
        return False
    state_entered_at = _expiration_started_at(connection, reservation)
    if not reservation_expiration_due(
        reservation["status"],
        state_entered_at,
        datetime.now(timezone.utc),
    ):
        return False
    _transition_to_expired(connection, reservation)
    return True


def _expire_overdue_reservations(
    connection: psycopg.Connection,
    scope_predicate: str | None = None,
    scope_params: tuple[Any, ...] = (),
    *,
    skip_locked: bool = True,
) -> list[int]:
    now = datetime.now(timezone.utc)
    extra_filter = f"AND {scope_predicate}" if scope_predicate else ""
    lock_clause = "FOR UPDATE OF r SKIP LOCKED" if skip_locked else "FOR UPDATE OF r"
    expired = connection.execute(
        f"""
        SELECT r.id_reserva, r.status, r.criado_em, sla.estado_desde
        FROM public.reserva AS r
        JOIN public.servico AS s ON s.id_servico = r.id_servico
        CROSS JOIN LATERAL (
            SELECT CASE r.status
                       WHEN 'SOLICITADA' THEN r.criado_em
                       WHEN 'EM_ANALISE' THEN COALESCE(
                           (
                               SELECT max(h.data_hora)
                               FROM public.historico_reserva AS h
                               WHERE h.id_reserva = r.id_reserva
                                 AND h.status_novo = 'EM_ANALISE'
                           ),
                           r.criado_em
                       )
                       WHEN 'APROVADA' THEN COALESCE(
                           (
                               SELECT max(h.data_hora)
                               FROM public.historico_reserva AS h
                               WHERE h.id_reserva = r.id_reserva
                                 AND h.status_novo = 'APROVADA'
                           ),
                           r.criado_em
                       )
                   END AS estado_desde
        ) AS sla
        WHERE r.ativo
          AND r.status IN ('SOLICITADA', 'EM_ANALISE', 'APROVADA')
          AND sla.estado_desde <= %s
          {extra_filter}
        ORDER BY sla.estado_desde, r.id_reserva
        {lock_clause}
        """,
        (now - RESERVATION_RESPONSE_SLA, *scope_params),
    ).fetchall()
    for reservation in expired:
        _transition_to_expired(connection, reservation)
    return [reservation["id_reserva"] for reservation in expired]


def _with_contract_term(reservation: dict[str, Any]) -> dict[str, Any]:
    return {
        **reservation,
        "prazo_contratual_fim": contract_term_deadline(reservation["criado_em"]),
    }


def _raise_if_expired(reservation: dict[str, Any]) -> None:
    if reservation["status"] == "EXPIRADA":
        raise ApiError(
            409,
            "RESERVATION_EXPIRED",
            "O prazo de 48 horas para responder a reserva expirou.",
        )


@app.post("/api/reservas", status_code=201, response_model=ReservationResponse)
def create_reservation(
    request: ReservationCreate,
    user: dict[str, Any] = Depends(require_role("ORGANIZADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    event = connection.execute(
        """
        SELECT id_evento, data_inicio, data_fim
        FROM public.evento
        WHERE id_evento = %s AND id_organizador = %s AND ativo
        FOR UPDATE
        """,
        (request.id_evento, user["id_usuario"]),
    ).fetchone()
    if event is None:
        raise ApiError(404, "EVENT_NOT_FOUND", "Evento nao encontrado.")
    if (
        request.data_inicio < event["data_inicio"]
        or request.data_fim > event["data_fim"]
    ):
        raise ApiError(
            422,
            "RESERVATION_OUTSIDE_EVENT",
            "O periodo solicitado deve estar dentro do periodo do evento.",
        )

    service = connection.execute(
        """
        SELECT s.id_servico
        FROM public.servico AS s
        JOIN public.usuario AS u ON u.id_usuario = s.id_prestador
        WHERE s.id_servico = %s
          AND s.ativo
          AND s.visivel_catalogo
          AND u.ativo
        FOR UPDATE OF s
        """,
        (request.id_servico,),
    ).fetchone()
    if service is None:
        raise ApiError(404, "SERVICE_NOT_FOUND", "Servico nao encontrado.")

    service_periods = connection.execute(
        """
        SELECT data_inicio, data_fim, tipo
        FROM public.disponibilidade_servico
        WHERE id_servico = %s
          AND ativo
          AND tipo IN ('DISPONIVEL', 'BLOQUEIO_MANUAL')
          AND data_inicio < %s
          AND data_fim > %s
        """,
        (
            request.id_servico,
            request.data_fim,
            request.data_inicio,
        ),
    ).fetchall()
    available_periods = [
        (period["data_inicio"], period["data_fim"])
        for period in service_periods
        if period["tipo"] == "DISPONIVEL"
    ]
    blocking_periods = [
        (period["data_inicio"], period["data_fim"])
        for period in service_periods
        if period["tipo"] == "BLOQUEIO_MANUAL"
    ]
    availability = service_period_is_available(
        request.data_inicio,
        request.data_fim,
        available_periods,
        blocking_periods,
    )
    if not availability:
        raise ApiError(
            409,
            "SERVICE_UNAVAILABLE",
            "O servico nao esta disponivel no periodo solicitado.",
        )

    try:
        contract_created_at = datetime.now(timezone.utc)
        contract_policy, contract_days = contract_term_policy(contract_created_at)
        reservation = connection.execute(
            """
            INSERT INTO public.reserva (
                id_evento, id_servico, id_solicitante, status,
                data_inicio, data_fim, observacao, criado_em,
                prazo_contratual_dias, prazo_contratual_politica
            )
            VALUES (
                %s, %s, %s, 'SOLICITADA', %s, %s, %s, %s, %s,
                %s
            )
            RETURNING id_reserva, id_evento, id_servico, id_solicitante,
                      status, data_inicio, data_fim, observacao, criado_em,
                      prazo_contratual_dias, prazo_contratual_politica
            """,
            (
                request.id_evento,
                request.id_servico,
                user["id_usuario"],
                request.data_inicio,
                request.data_fim,
                request.observacao,
                contract_created_at,
                contract_days,
                contract_policy,
            ),
        ).fetchone()
    except ExclusionViolation:
        raise ApiError(
            409,
            "SCHEDULE_CONFLICT",
            "Ja existe uma reserva ativa para este servico e periodo.",
        ) from None

    _record_transition(
        connection,
        reservation["id_reserva"],
        user["id_usuario"],
        None,
        "SOLICITADA",
        "Solicitacao criada.",
    )
    return _with_contract_term(reservation)


# Estados aceitos no filtro da fila (?status=).
RESERVATION_STATUS_PATTERN = "^(SOLICITADA|EM_ANALISE|APROVADA|CONFIRMADA|RECUSADA|CANCELADA|EXPIRADA|FINALIZADA)$"


@app.get("/api/reservas", response_model=list[ReservationResponse])
def list_reservations(
    status: str | None = Query(default=None, pattern=RESERVATION_STATUS_PATTERN),
    user: dict[str, Any] = Depends(get_current_user),
    connection: psycopg.Connection = Depends(get_connection),
) -> list[dict[str, Any]]:
    if user["tipo_usuario"] == "ORGANIZADOR":
        predicate = "r.id_solicitante = %s"
    elif user["tipo_usuario"] == "PRESTADOR":
        predicate = "s.id_prestador = %s"
    else:
        raise ApiError(403, "FORBIDDEN", "Seu perfil nao pode consultar reservas.")

    if _expire_overdue_reservations(
        connection,
        predicate,
        (user["id_usuario"],),
        skip_locked=False,
    ):
        connection.commit()

    reservations = connection.execute(
        f"""
        SELECT r.id_reserva, r.id_evento, r.id_servico, r.id_solicitante,
               r.status, r.data_inicio, r.data_fim, r.observacao,
               r.motivo_recusa, r.criado_em,
               r.prazo_contratual_dias, r.prazo_contratual_politica
               e.nome AS nome_evento, u.nome AS nome_solicitante
        FROM public.reserva AS r
        JOIN public.servico AS s ON s.id_servico = r.id_servico
        JOIN public.evento AS e ON e.id_evento = r.id_evento
        JOIN public.usuario AS u ON u.id_usuario = r.id_solicitante
        WHERE r.ativo AND {predicate}
          AND (%s::varchar IS NULL OR r.status = %s::varchar)
        ORDER BY r.criado_em DESC, r.id_reserva DESC
        """,
        (user["id_usuario"], status, status),
    ).fetchall()
    return [_with_contract_term(reservation) for reservation in reservations]


@app.get("/api/reservas/{reservation_id}", response_model=ReservationResponse)
def get_reservation(
    reservation_id: int,
    user: dict[str, Any] = Depends(get_current_user),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    return _reservation_for_user(connection, reservation_id, user)


@app.post(
    "/api/reservas/{reservation_id}/analise",
    response_model=TransitionResponse,
)
def begin_analysis(
    reservation_id: int,
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    reservation = _reservation_for_user(connection, reservation_id, user)
    _raise_if_expired(reservation)
    if not can_transition(reservation["status"], "EM_ANALISE"):
        raise ApiError(
            409,
            "INVALID_RESERVATION_STATE",
            "Somente reservas solicitadas podem iniciar analise.",
        )

    connection.execute(
        """
        UPDATE public.reserva
        SET status = 'EM_ANALISE', atualizado_em = now()
        WHERE id_reserva = %s
        """,
        (reservation_id,),
    )
    _record_transition(
        connection,
        reservation_id,
        user["id_usuario"],
        "SOLICITADA",
        "EM_ANALISE",
        "Prestador iniciou a analise.",
    )
    return {"id_reserva": reservation_id, "status": "EM_ANALISE"}


@app.post(
    "/api/reservas/{reservation_id}/decisao",
    response_model=DecisionResponse,
)
def decide_reservation(
    reservation_id: int,
    request: ReservationDecision,
    user: dict[str, Any] = Depends(require_role("PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    reservation = _reservation_for_user(connection, reservation_id, user)
    _raise_if_expired(reservation)
    if not can_transition(reservation["status"], request.decisao):
        raise ApiError(
            409,
            "INVALID_RESERVATION_STATE",
            "Somente reservas em analise podem receber uma decisao.",
        )

    reason = request.motivo.strip() if request.motivo else None
    if request.decisao == "APROVADA":
        connection.execute(
            """
            UPDATE public.reserva
            SET status = 'APROVADA', atualizado_em = now()
            WHERE id_reserva = %s
            """,
            (reservation_id,),
        )
        connection.execute(
            """
            INSERT INTO public.disponibilidade_servico (
                id_servico, id_reserva, data_inicio, data_fim, tipo, motivo
            )
            VALUES (%s, %s, %s, %s, 'RESERVA', %s)
            """,
            (
                reservation["id_servico"],
                reservation_id,
                reservation["data_inicio"],
                reservation["data_fim"],
                f"Pre-bloqueio da reserva {reservation_id}",
            ),
        )
        note = "Solicitacao aprovada."
    else:
        connection.execute(
            """
            UPDATE public.reserva
            SET status = 'RECUSADA', motivo_recusa = %s, atualizado_em = now()
            WHERE id_reserva = %s
            """,
            (reason, reservation_id),
        )
        note = "Solicitacao recusada."

    _record_transition(
        connection,
        reservation_id,
        user["id_usuario"],
        "EM_ANALISE",
        request.decisao,
        note,
        reason,
    )
    return {
        "id_reserva": reservation_id,
        "status": request.decisao,
        "motivo": reason,
    }


@app.post(
    "/api/reservas/{reservation_id}/cancelamento",
    response_model=CancellationResponse,
)
def cancel_reservation(
    reservation_id: int,
    request: ReservationCancellation,
    user: dict[str, Any] = Depends(require_role("ORGANIZADOR", "PRESTADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    reservation = _reservation_for_user(connection, reservation_id, user)
    _raise_if_expired(reservation)
    status = reservation["status"]
    if not can_cancel_reservation(user["tipo_usuario"], status):
        raise ApiError(
            409,
            "INVALID_RESERVATION_STATE",
            "Seu papel nao pode cancelar a reserva neste estado.",
        )
    if not cancellation_window_is_open(
        reservation["evento_data_inicio"],
        datetime.now(timezone.utc),
    ):
        raise ApiError(
            409,
            "CANCELLATION_WINDOW_CLOSED",
            "A reserva so pode ser cancelada antes do inicio do evento.",
        )

    connection.execute(
        """
        UPDATE public.reserva
        SET status = 'CANCELADA', atualizado_em = now()
        WHERE id_reserva = %s
        """,
        (reservation_id,),
    )
    connection.execute(
        """
        UPDATE public.disponibilidade_servico
        SET ativo = false
        WHERE id_reserva = %s AND ativo
        """,
        (reservation_id,),
    )
    _record_transition(
        connection,
        reservation_id,
        user["id_usuario"],
        status,
        "CANCELADA",
        "Reserva cancelada.",
        request.motivo,
    )
    return {
        "id_reserva": reservation_id,
        "status": "CANCELADA",
        "motivo": request.motivo,
    }


@app.post(
    "/api/reservas/{reservation_id}/confirmacao",
    response_model=TransitionResponse,
)
def confirm_reservation(
    reservation_id: int,
    user: dict[str, Any] = Depends(require_role("ORGANIZADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    reservation = _reservation_for_user(connection, reservation_id, user)
    _raise_if_expired(reservation)
    if not can_transition(reservation["status"], "CONFIRMADA"):
        raise ApiError(
            409,
            "INVALID_RESERVATION_STATE",
            "Somente reservas aprovadas podem ser confirmadas.",
        )

    approved_at = connection.execute(
        """
        SELECT max(data_hora) AS aprovada_em
        FROM public.historico_reserva
        WHERE id_reserva = %s AND status_novo = 'APROVADA'
        """,
        (reservation_id,),
    ).fetchone()["aprovada_em"]
    if approved_at is None:
        raise ApiError(
            409,
            "MISSING_APPROVAL_HISTORY",
            "A reserva nao possui registro da aprovacao.",
        )

    block = connection.execute(
        """
        UPDATE public.disponibilidade_servico
        SET motivo = %s
        WHERE id_reserva = %s AND tipo = 'RESERVA' AND ativo
        RETURNING id_disponibilidade
        """,
        (
            f"Bloqueio definitivo da reserva {reservation_id}",
            reservation_id,
        ),
    ).fetchone()
    if block is None:
        raise ApiError(
            409,
            "MISSING_SCHEDULE_BLOCK",
            "A reserva aprovada nao possui pre-bloqueio ativo na agenda.",
        )
    connection.execute(
        """
        UPDATE public.reserva
        SET status = 'CONFIRMADA', atualizado_em = now()
        WHERE id_reserva = %s
        """,
        (reservation_id,),
    )
    _record_transition(
        connection,
        reservation_id,
        user["id_usuario"],
        "APROVADA",
        "CONFIRMADA",
        "Contratacao confirmada.",
    )
    return {"id_reserva": reservation_id, "status": "CONFIRMADA"}


@app.post(
    "/api/jobs/reservas/expiracoes",
    response_model=ExpirationResponse,
)
def expire_overdue_reservations(
    _: dict[str, Any] = Depends(require_role("ADMINISTRADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    reservation_ids = _expire_overdue_reservations(connection)
    return {
        "quantidade": len(reservation_ids),
        "reservas_expiradas": reservation_ids,
    }


@app.get(
    "/api/reservas/{reservation_id}/historico",
    response_model=list[ReservationHistoryEntry],
)
def reservation_history(
    reservation_id: int,
    user: dict[str, Any] = Depends(get_current_user),
    connection: psycopg.Connection = Depends(get_connection),
) -> list[dict[str, Any]]:
    _reservation_for_user(connection, reservation_id, user)
    return connection.execute(
        """
        SELECT h.id_historico, h.id_reserva, h.id_usuario,
               h.status_anterior, h.status_novo, h.data_hora,
               h.observacao, h.motivo,
               COALESCE(u.nome, 'Sistema') AS autor_nome,
               u.tipo_usuario AS autor_perfil
        FROM public.historico_reserva AS h
        LEFT JOIN public.usuario AS u ON u.id_usuario = h.id_usuario
        WHERE h.id_reserva = %s
        ORDER BY h.data_hora, h.id_historico
        """,
        (reservation_id,),
    ).fetchall()


@app.post(
    "/api/reservas/{reservation_id}/avaliacao",
    status_code=201,
    response_model=RatingResponse,
)
def rate_reservation(
    reservation_id: int,
    request: RatingCreate,
    user: dict[str, Any] = Depends(require_role("ORGANIZADOR")),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    """Registra a nota do organizador titular, uma unica vez (RF17, RN12)."""
    reservation = _reservation_for_user(connection, reservation_id, user)
    if reservation["status"] != "FINALIZADA":
        raise ApiError(
            409,
            "RESERVATION_NOT_FINALIZED",
            "Somente reservas finalizadas podem ser avaliadas.",
        )
    try:
        return connection.execute(
            """
            INSERT INTO public.avaliacao (id_reserva, id_avaliador, nota)
            VALUES (%s, %s, %s)
            RETURNING id_avaliacao, id_reserva, nota, criado_em
            """,
            (reservation_id, user["id_usuario"], request.nota),
        ).fetchone()
    except UniqueViolation:
        raise ApiError(
            409,
            "RESERVATION_ALREADY_RATED",
            "Esta reserva ja foi avaliada.",
        ) from None


@app.get(
    "/api/reservas/{reservation_id}/avaliacao",
    response_model=RatingResponse,
)
def get_reservation_rating(
    reservation_id: int,
    user: dict[str, Any] = Depends(get_current_user),
    connection: psycopg.Connection = Depends(get_connection),
) -> dict[str, Any]:
    _reservation_for_user(connection, reservation_id, user)
    rating = connection.execute(
        """
        SELECT id_avaliacao, id_reserva, nota, criado_em
        FROM public.avaliacao
        WHERE id_reserva = %s
        """,
        (reservation_id,),
    ).fetchone()
    if rating is None:
        raise ApiError(404, "RATING_NOT_FOUND", "Esta reserva ainda nao foi avaliada.")
    return rating


@app.exception_handler(UniqueViolation)
async def handle_unique_violation(
    _: Request, exception: UniqueViolation
) -> JSONResponse:
    if getattr(exception.diag, "constraint_name", None) == USER_EMAIL_UNIQUE_CONSTRAINT:
        return JSONResponse(
            status_code=409,
            content=error_response(
                "EMAIL_ALREADY_REGISTERED",
                "Este e-mail já está cadastrado.",
            ),
        )
    return JSONResponse(
        status_code=409,
        content=error_response(
            "DUPLICATE_RESOURCE",
            "A operacao viola uma restricao de unicidade.",
        ),
    )


@app.exception_handler(ForeignKeyViolation)
async def handle_foreign_key_violation(
    _: Request,
    __: ForeignKeyViolation,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=error_response(
            "INVALID_REFERENCE",
            "Um dos recursos informados nao existe ou nao esta disponivel.",
        ),
    )
