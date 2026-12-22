import io, zipfile
import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pdfkitpro import core
from pdfkitpro.app import create_app


def make_pdf(pages=3):
    w = PdfWriter()
    for _ in range(pages):
        w.add_blank_page(width=595, height=842)
    buf = io.BytesIO(); w.write(buf); return buf.getvalue()


def page_count(data):
    return len(PdfReader(io.BytesIO(data)).pages)


def test_merge_combines_pages_in_order():
    assert page_count(core.merge_pdfs([("a.pdf", make_pdf(2)), ("b.pdf", make_pdf(3))])) == 5


def test_merge_needs_two_files():
    with pytest.raises(core.PdfError):
        core.merge_pdfs([("a.pdf", make_pdf(1))])


def test_split_makes_one_pdf_per_range():
    out = core.split_pdf(make_pdf(6), "doc.pdf", "1-2, 4, 5-6")
    zf = zipfile.ZipFile(io.BytesIO(out))
    assert zf.namelist() == ["doc-p1-2.pdf", "doc-p4.pdf", "doc-p5-6.pdf"]
    assert page_count(zf.read("doc-p1-2.pdf")) == 2


def test_extract_picks_pages():
    assert page_count(core.extract_pages(make_pdf(6), "d.pdf", "2, 4-5")) == 3


def test_rotate_only_selected_pages():
    out = core.rotate_pages(make_pdf(3), "d.pdf", "2", 90)
    rotations = [p.rotation for p in PdfReader(io.BytesIO(out)).pages]
    assert rotations == [0, 90, 0]


def test_images_to_pdf_one_page_each():
    imgs = []
    for color in ("red", "blue"):
        buf = io.BytesIO(); Image.new("RGB", (200, 100), color).save(buf, "PNG")
        imgs.append((f"{color}.png", buf.getvalue()))
    assert page_count(core.images_to_pdf(imgs)) == 2


def test_bad_range_is_rejected():
    with pytest.raises(core.PdfError):
        core.extract_pages(make_pdf(3), "d.pdf", "2-9")


def test_info_reports_pages_and_thumbnails():
    info = core.pdf_info(make_pdf(2), "d.pdf")
    assert info["page_count"] == 2
    assert info["pages"][0]["thumbnail"].startswith("data:image/png;base64,")


def test_api_merge_download():
    client = create_app().test_client()
    resp = client.post("/api/merge", data={
        "files": [(io.BytesIO(make_pdf(1)), "a.pdf"), (io.BytesIO(make_pdf(2)), "b.pdf")],
    }, content_type="multipart/form-data")
    assert resp.status_code == 200
    assert page_count(resp.data) == 3
