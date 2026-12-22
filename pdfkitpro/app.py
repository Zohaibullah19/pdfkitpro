"""PDFKit Pro — merge, split, extract, rotate PDFs and convert images.

Privacy: uploads are processed in memory and the result is streamed back.
Nothing is written to disk or kept after the request finishes.
"""
from __future__ import annotations

import io
import os

from flask import Flask, jsonify, render_template, request, send_file

from . import core

MAX_MB = int(os.environ.get("MAX_UPLOAD_MB", "25"))


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024

    @app.get("/")
    def index():
        return render_template("index.html", max_mb=MAX_MB)

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    def _files(field="files"):
        return [
            (f.filename or "file", f.read())
            for f in request.files.getlist(field)
            if f and f.filename
        ]

    def _download(data: bytes, filename: str, mimetype="application/pdf"):
        return send_file(
            io.BytesIO(data), as_attachment=True,
            download_name=filename, mimetype=mimetype,
        )

    @app.post("/api/info")
    def info():
        files = _files("file")
        if not files:
            return jsonify(error="Choose a PDF first."), 400
        name, data = files[0]
        try:
            return jsonify(core.pdf_info(data, name))
        except core.PdfError as exc:
            return jsonify(error=str(exc)), 400

    @app.post("/api/merge")
    def merge():
        try:
            return _download(core.merge_pdfs(_files()), "merged.pdf")
        except core.PdfError as exc:
            return jsonify(error=str(exc)), 400

    @app.post("/api/split")
    def split():
        files = _files("file")
        if not files:
            return jsonify(error="Choose a PDF first."), 400
        name, data = files[0]
        try:
            return _download(
                core.split_pdf(data, name, request.form.get("ranges", "")),
                "split-pages.zip", "application/zip",
            )
        except core.PdfError as exc:
            return jsonify(error=str(exc)), 400

    @app.post("/api/extract")
    def extract():
        files = _files("file")
        if not files:
            return jsonify(error="Choose a PDF first."), 400
        name, data = files[0]
        try:
            return _download(
                core.extract_pages(data, name, request.form.get("ranges", "")),
                "extracted-pages.pdf",
            )
        except core.PdfError as exc:
            return jsonify(error=str(exc)), 400

    @app.post("/api/rotate")
    def rotate():
        files = _files("file")
        if not files:
            return jsonify(error="Choose a PDF first."), 400
        name, data = files[0]
        try:
            angle = int(request.form.get("angle", "90"))
            return _download(
                core.rotate_pages(data, name, request.form.get("ranges", "all"), angle),
                "rotated.pdf",
            )
        except (core.PdfError, ValueError) as exc:
            return jsonify(error=str(exc)), 400

    @app.post("/api/images-to-pdf")
    def images():
        try:
            return _download(core.images_to_pdf(_files()), "images.pdf")
        except core.PdfError as exc:
            return jsonify(error=str(exc)), 400

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error=f"File too large — the limit is {MAX_MB} MB per upload."), 413

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
