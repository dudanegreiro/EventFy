"""Validacao e armazenamento em disco de anexos de servicos (EVT-42)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from uuid import UUID

from eventfy_api.errors import ApiError

MAX_ATTACHMENT_BYTES = 10_000_000
ATTACHMENT_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ),
}


def detect_attachment_type(filename: str, content: bytes) -> str | None:
    """Identifica o MIME real via assinatura de bytes e extensao permitida."""
    if filename.rsplit(".", 1)[-1].lower() not in {
        extension.removeprefix(".") for extension in ATTACHMENT_TYPES
    }:
        return None

    extension = Path(filename).suffix.lower()
    if content.startswith(b"\xff\xd8\xff"):
        detected = "image/jpeg"
    elif content.startswith(b"\x89PNG\r\n\x1a\n"):
        detected = "image/png"
    elif (
        len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WEBP"
    ):
        detected = "image/webp"
    elif content.startswith(b"%PDF-"):
        detected = "application/pdf"
    elif zipfile.is_zipfile(io.BytesIO(content)):
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                names = set(archive.namelist())
        except zipfile.BadZipFile:
            return None
        if {"[Content_Types].xml", "word/document.xml"}.issubset(names):
            detected = (
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            )
        else:
            return None
    else:
        return None

    if ATTACHMENT_TYPES.get(extension) != detected:
        return None
    return detected


def validate_attachment_upload(
    raw_filename: str | None,
    content_type: str | None,
    content: bytes,
) -> tuple[str, str]:
    """Valida nome, tamanho e assinatura MIME sem alterar os erros de contrato."""
    filename = Path(raw_filename or "").name
    if not filename or len(filename) > 255:
        raise ApiError(422, "INVALID_FILE_NAME", "Nome do arquivo invalido.")
    if not content:
        raise ApiError(422, "EMPTY_FILE", "O arquivo enviado esta vazio.")
    if len(content) > MAX_ATTACHMENT_BYTES:
        raise ApiError(
            413,
            "FILE_TOO_LARGE",
            "O tamanho maximo permitido por arquivo e 10.000.000 bytes.",
        )

    detected_type = detect_attachment_type(filename, content)
    if detected_type is None or content_type != detected_type:
        raise ApiError(
            415,
            "UNSUPPORTED_FILE_TYPE",
            (
                "Envie JPEG, PNG, WebP, PDF ou DOCX com tipo MIME "
                "correspondente ao conteudo."
            ),
        )
    return filename, detected_type


def resolve_attachment_path(base_dir: Path, file_key: UUID | str) -> Path:
    """Resolve o caminho do anexo garantindo que permaneca dentro de base_dir."""
    key_text = str(file_key)
    if not key_text or "/" in key_text or "\\" in key_text or key_text in {".", ".."}:
        raise ApiError(422, "INVALID_FILE_NAME", "Nome do arquivo invalido.")
    resolved_base = base_dir.resolve()
    candidate = (resolved_base / key_text).resolve()
    if resolved_base not in candidate.parents:
        raise ApiError(422, "INVALID_FILE_NAME", "Nome do arquivo invalido.")
    return base_dir / key_text


def save_attachment_bytes(base_dir: Path, file_key: UUID, content: bytes) -> Path:
    """Persiste bytes de anexo em arquivo exclusivo no diretorio configurado."""
    file_path = resolve_attachment_path(base_dir, file_key)
    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with file_path.open("xb") as stored_file:
            stored_file.write(content)
    except OSError as exception:
        raise ApiError(
            500,
            "FILE_STORAGE_ERROR",
            "Nao foi possivel armazenar o arquivo.",
        ) from exception
    return file_path


def delete_stored_file(file_path: Path) -> None:
    """Remove arquivo gravado quando a transacao de metadados falha."""
    file_path.unlink(missing_ok=True)
