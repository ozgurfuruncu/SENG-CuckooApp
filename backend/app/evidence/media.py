from contextlib import asynccontextmanager
from typing import cast

from fastapi import Request
from PIL import Image
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser
from starlette.requests import ClientDisconnect

from ..foundation.problems import Problem
from .model import PhotoMediaType


MAX_PHOTOS = 5
MAX_PHOTO_BYTES = 10 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_PHOTOS * MAX_PHOTO_BYTES + 64 * 1024
MAX_PART_HEADER_BYTES = 16 * 1024
MIN_NOTE_CHARS = 10
MAX_NOTE_CHARS = 2000
MEDIA_TYPES: dict[str, PhotoMediaType] = {"JPEG": "image/jpeg", "PNG": "image/png"}


def invalid_form() -> Problem:
    return Problem(400, "INVALID_INPUT", "Submit permitted photos, notes, and photo permission confirmation")


class EvidenceMultipartParser(MultiPartParser):
    finished = False

    def on_part_begin(self) -> None:
        super().on_part_begin()
        self.header_bytes = 0
        self.part_bytes = 0

    def count_header_bytes(self, length: int) -> None:
        self.header_bytes += length
        if self.header_bytes > MAX_PART_HEADER_BYTES:
            raise MultiPartException("Multipart headers are too large")

    def on_header_field(self, data: bytes, start: int, end: int) -> None:
        self.count_header_bytes(end - start)
        super().on_header_field(data, start, end)

    def on_header_value(self, data: bytes, start: int, end: int) -> None:
        self.count_header_bytes(end - start)
        super().on_header_value(data, start, end)

    def on_header_end(self) -> None:
        self.count_header_bytes(4)
        super().on_header_end()

    def on_part_data(self, data: bytes, start: int, end: int) -> None:
        self.part_bytes += end - start
        if self.part_bytes > MAX_PHOTO_BYTES:
            raise MultiPartException("Evidence photo is too large")
        super().on_part_data(data, start, end)

    def on_end(self) -> None:
        self.finished = True


async def bounded_body(request: Request):
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received > MAX_REQUEST_BYTES:
            raise MultiPartException("Evidence upload is too large")
        yield chunk


@asynccontextmanager
async def read_evidence_form(request: Request):
    content_type = request.headers.get("content-type", "")
    if content_type.split(";", 1)[0].strip().lower() != "multipart/form-data":
        raise invalid_form()
    try:
        length = int(request.headers.get("content-length", "0"))
    except ValueError as exc:
        raise invalid_form() from exc
    if not 0 <= length <= MAX_REQUEST_BYTES:
        raise invalid_form()

    parser = EvidenceMultipartParser(
        request.headers, bounded_body(request),
        max_files=MAX_PHOTOS, max_fields=2, max_part_size=MAX_NOTE_CHARS * 4,
    )
    try:
        form = await parser.parse()
    except (MultiPartException, ClientDisconnect) as exc:
        raise invalid_form() from exc
    try:
        notes = form.get("notes")
        uploads = form.getlist("photos")
        if (
            not parser.finished
            or not isinstance(notes, str)
            or not MIN_NOTE_CHARS <= len(notes) <= MAX_NOTE_CHARS
            or form.get("permissionConfirmed") != "true"
            or not 1 <= len(uploads) <= MAX_PHOTOS
            or len(form.multi_items()) != len(uploads) + 2
        ):
            raise invalid_form()
        for upload in uploads:
            if not isinstance(upload, UploadFile) or upload.size is None or not 0 < upload.size <= MAX_PHOTO_BYTES:
                raise invalid_form()
        yield notes, cast(list[UploadFile], uploads)
    finally:
        await form.close()


def validate_photo(upload: UploadFile) -> PhotoMediaType:
    try:
        with Image.open(upload.file, formats=list(MEDIA_TYPES)) as image:
            if Image.MAX_IMAGE_PIXELS is not None and image.width * image.height > Image.MAX_IMAGE_PIXELS:
                raise invalid_form()
            media_type = MEDIA_TYPES[image.format]
            image.verify()
        upload.file.seek(0)
        with Image.open(upload.file, formats=list(MEDIA_TYPES)) as image:
            image.load()
    except (Image.DecompressionBombError, EOFError, OSError, SyntaxError, ValueError) as exc:
        raise invalid_form() from exc
    upload.file.seek(0)
    return media_type
