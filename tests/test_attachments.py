"""Testes unitarios do modulo de anexos extraido na refatoracao EVT-42."""

import io
import zipfile
from pathlib import Path
from uuid import uuid4

import pytest

from eventfy_api.attachments import (
    MAX_ATTACHMENT_BYTES,
    delete_stored_file,
    detect_attachment_type,
    resolve_attachment_path,
    save_attachment_bytes,
    validate_attachment_upload,
)
from eventfy_api.errors import ApiError


DOCX_MIME = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


def _make_minimal_docx() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<document/>")
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("filename", "content", "expected_mime"),
    [
        ("foto.jpg", b"\xff\xd8\xff\xe0jpeg", "image/jpeg"),
        ("foto.jpeg", b"\xff\xd8\xff\xe1jpeg", "image/jpeg"),
        ("banner.png", b"\x89PNG\r\n\x1a\npng", "image/png"),
        ("logo.webp", b"RIFF1234WEBPvp8", "image/webp"),
        ("contrato.pdf", b"%PDF-1.7\n", "application/pdf"),
        ("escopo.docx", _make_minimal_docx(), DOCX_MIME),
    ],
)
def test_detect_attachment_type_accepts_supported_magic_bytes(
    filename: str,
    content: bytes,
    expected_mime: str,
) -> None:
    assert detect_attachment_type(filename, content) == expected_mime


def test_detect_attachment_type_rejects_mismatched_extension_or_zip() -> None:
    assert detect_attachment_type("falso.png", b"\xff\xd8\xff\xe0jpeg") is None
    assert detect_attachment_type("semextensao", b"%PDF-1.7") is None

    other_zip = io.BytesIO()
    with zipfile.ZipFile(other_zip, "w") as archive:
        archive.writestr("readme.txt", "nao e docx")
    assert detect_attachment_type("arquivo.docx", other_zip.getvalue()) is None


def test_validate_attachment_upload_enforces_name_size_and_mime() -> None:
    with pytest.raises(ApiError) as empty_name:
        validate_attachment_upload("", "application/pdf", b"%PDF-1.7")
    assert empty_name.value.status_code == 422
    assert empty_name.value.code == "INVALID_FILE_NAME"

    with pytest.raises(ApiError) as empty_body:
        validate_attachment_upload("doc.pdf", "application/pdf", b"")
    assert empty_body.value.status_code == 422
    assert empty_body.value.code == "EMPTY_FILE"

    with pytest.raises(ApiError) as oversized:
        validate_attachment_upload(
            "grande.pdf",
            "application/pdf",
            b"%PDF-1.7" + b"0" * MAX_ATTACHMENT_BYTES,
        )
    assert oversized.value.status_code == 413
    assert oversized.value.code == "FILE_TOO_LARGE"

    with pytest.raises(ApiError) as wrong_mime:
        validate_attachment_upload("doc.pdf", "image/png", b"%PDF-1.7")
    assert wrong_mime.value.status_code == 415
    assert wrong_mime.value.code == "UNSUPPORTED_FILE_TYPE"

    name, mime = validate_attachment_upload(
        "dir/doc.pdf", "application/pdf", b"%PDF-1.7"
    )
    assert name == "doc.pdf"
    assert mime == "application/pdf"


def test_resolve_save_and_delete_attachment_files(tmp_path: Path) -> None:
    file_key = uuid4()
    saved_path = save_attachment_bytes(tmp_path, file_key, b"%PDF-1.7\n")
    assert saved_path.is_file()
    assert resolve_attachment_path(tmp_path, file_key) == saved_path

    delete_stored_file(saved_path)
    assert not saved_path.exists()
    delete_stored_file(saved_path)


def test_resolve_attachment_path_blocks_traversal(tmp_path: Path) -> None:
    with pytest.raises(ApiError) as exc_info:
        resolve_attachment_path(tmp_path, "../segredo.txt")
    assert exc_info.value.status_code == 422
    assert exc_info.value.code == "INVALID_FILE_NAME"
