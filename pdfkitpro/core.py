"""PDFKit Pro core operations. Everything runs in memory; nothing is stored."""
from __future__ import annotations

import io
import zipfile

import pymupdf
from PIL import Image
from pypdf import PdfReader, PdfWriter


class PdfError(ValueError):
    pass


def _reader(data: bytes, name: str = "file") -> PdfReader:
    try:
        reader = PdfReader(io.BytesIO(data))
        _ = len(reader.pages)
    except Exception as exc:
        raise PdfError(f"'{name}' is not a readable PDF.") from exc
    if reader.is_encrypted:
        raise PdfError(f"'{name}' is password-protected; unlock it first.")
    return reader


def parse_ranges(spec: str, total_pages: int) -> list[list[int]]:
    """Parse '1-3, 5, 8-10' into 0-based page-index groups. Raises PdfError."""
    groups: list[list[int]] = []
    for part in spec.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, _, b = part.partition("-")
            try:
                start, end = int(a), int(b)
            except ValueError as exc:
                raise PdfError(f"Bad page range '{part}'. Use e.g. 1-3, 5.") from exc
            if start > end:
                start, end = end, start
        else:
            try:
                start = end = int(part)
            except ValueError as exc:
                raise PdfError(f"Bad page number '{part}'. Use e.g. 1-3, 5.") from exc
        if start < 1 or end > total_pages:
            raise PdfError(
                f"Pages {start}-{end} are outside this PDF (1-{total_pages})."
            )
        groups.append(list(range(start - 1, end)))
    if not groups:
        raise PdfError("Enter at least one page or range, e.g. 1-3, 5.")
    return groups


def pdf_info(data: bytes, name: str, thumb_width: int = 220) -> dict:
    reader = _reader(data, name)
    doc = pymupdf.open(stream=data, filetype="pdf")
    pages = []
    for i, page in enumerate(doc):
        zoom = thumb_width / max(page.rect.width, 1)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        pages.append(
            {
                "page": i + 1,
                "width_pt": round(page.rect.width),
                "height_pt": round(page.rect.height),
                "rotation": page.rotation,
                "thumbnail": "data:image/png;base64,"
                + __import__("base64").b64encode(pix.tobytes("png")).decode(),
            }
        )
    return {
        "name": name,
        "size_bytes": len(data),
        "page_count": len(reader.pages),
        "pages": pages,
    }


def merge_pdfs(files: list[tuple[str, bytes]]) -> bytes:
    if len(files) < 2:
        raise PdfError("Add at least two PDFs to merge.")
    writer = PdfWriter()
    for name, data in files:
        for page in _reader(data, name).pages:
            writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def split_pdf(data: bytes, name: str, spec: str) -> bytes:
    """One output PDF per range group, returned as a ZIP."""
    reader = _reader(data, name)
    groups = parse_ranges(spec, len(reader.pages))
    stem = name.rsplit(".", 1)[0] or "document"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for group in groups:
            writer = PdfWriter()
            for idx in group:
                writer.add_page(reader.pages[idx])
            part = io.BytesIO()
            writer.write(part)
            label = (
                f"p{group[0] + 1}"
                if len(group) == 1
                else f"p{group[0] + 1}-{group[-1] + 1}"
            )
            zf.writestr(f"{stem}-{label}.pdf", part.getvalue())
    return buf.getvalue()


def extract_pages(data: bytes, name: str, spec: str) -> bytes:
    reader = _reader(data, name)
    groups = parse_ranges(spec, len(reader.pages))
    writer = PdfWriter()
    for group in groups:
        for idx in group:
            writer.add_page(reader.pages[idx])
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def rotate_pages(data: bytes, name: str, spec: str, angle: int) -> bytes:
    if angle not in (90, 180, 270):
        raise PdfError("Rotation must be 90, 180 or 270 degrees.")
    reader = _reader(data, name)
    targets = (
        set(range(len(reader.pages)))
        if spec.strip().lower() in ("", "all")
        else {i for g in parse_ranges(spec, len(reader.pages)) for i in g}
    )
    writer = PdfWriter()
    for i, page in enumerate(reader.pages):
        if i in targets:
            page.rotate(angle)
        writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def images_to_pdf(images: list[tuple[str, bytes]]) -> bytes:
    if not images:
        raise PdfError("Add at least one image.")
    writer = PdfWriter()
    for name, data in images:
        try:
            img = Image.open(io.BytesIO(data)).convert("RGB")
        except Exception as exc:
            raise PdfError(f"'{name}' is not a readable image.") from exc
        buf = io.BytesIO()
        img.save(buf, format="PDF", resolution=150.0)
        for page in PdfReader(io.BytesIO(buf.getvalue())).pages:
            writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()
