"""Handle only authenticated, size-bounded, decoded profile photos."""

from io import BytesIO

from fastapi import Request
from PIL import Image, ImageOps
from sqlalchemy import and_, select
from starlette.concurrency import run_in_threadpool
from starlette.formparsers import MultiPartException, MultiPartParser
from starlette.requests import ClientDisconnect

from ..applications.model import avatar_relationship, task_applications as applications
from ..foundation.problems import Problem
from ..tasks.model import tasks

MAX_AVATAR_BYTES = 2 * 1024 * 1024
MAX_PIXELS = 16_000_000
AVATAR_SIDE = 384


def may_view_avatar(connection, viewer: str, subject: str, viewer_role: str) -> bool:
    if viewer == subject:
        return True
    if viewer_role == "CREATE":
        relationship = and_(tasks.c.employer_id == viewer, applications.c.worker_id == subject)
    else:
        relationship = and_(tasks.c.assigned_worker_id == viewer, applications.c.worker_id == viewer,
                            tasks.c.employer_id == subject)
    authorized = select(tasks.c.id).join_from(
        tasks, applications, applications.c.task_id == tasks.c.id,
    ).where(avatar_relationship(), relationship).exists()
    return bool(connection.scalar(select(authorized)))


def invalid_photo():
    return Problem(400, "INVALID_AVATAR", "Supply a single JPEG or PNG up to 2 MiB")


def sanitize_photo(file) -> bytes:
    try:
        with Image.open(file, formats=["JPEG", "PNG"]) as photo:
            if photo.width * photo.height > MAX_PIXELS or getattr(photo, "is_animated", False):
                raise invalid_photo()
            oriented = ImageOps.exif_transpose(photo)
            resized = ImageOps.fit(oriented.convert("RGB"), (AVATAR_SIDE, AVATAR_SIDE), Image.Resampling.LANCZOS)
            # Do not propagate EXIF, ICC, location or appended data from the original.
            resized.info.clear()
            result = BytesIO()
            resized.save(result, "JPEG", quality=85)
            return result.getvalue()
    except (Image.DecompressionBombError, OSError, EOFError, SyntaxError, ValueError) as exc:
        raise invalid_photo() from exc


async def bounded_stream(request):
    received = 0
    async for block in request.stream():
        received += len(block)
        if received > MAX_AVATAR_BYTES + 16384:
            raise MultiPartException("Avatar request too large")
        yield block


async def read_avatar(request: Request) -> bytes:
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "multipart/form-data":
        raise invalid_photo()
    try:
        form = await MultiPartParser(request.headers, bounded_stream(request), max_fields=0, max_files=1).parse()
    except (MultiPartException, ClientDisconnect, ValueError) as exc:
        raise invalid_photo() from exc
    try:
        photo = form.get("photo")
        if not photo or not photo.size or photo.size > MAX_AVATAR_BYTES:
            raise invalid_photo()
        return await run_in_threadpool(sanitize_photo, photo.file)
    finally:
        await form.close()
