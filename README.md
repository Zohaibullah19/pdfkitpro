# PDFKit Pro

Merge, split, extract and rotate PDF pages — or turn images into a PDF —
without uploading your documents to a sketchy website. Files are processed
in server memory and streamed straight back; nothing is stored.

![PDFKit Pro merge screen](docs/screenshot-merge.png)

## Why

Every office runs into the same small PDF jobs: combine a contract with its
appendix, send only pages 2–3 of a report, fix a sideways scan, bundle photos
into one PDF. The usual answer is a random free website that keeps your files.
PDFKit Pro is a small self-hostable tool that does these five jobs cleanly,
shows you every page before you commit, and keeps nothing.

## Features

- **Merge PDFs** — add two or more PDFs, drag to reorder, download one file
- **Split** — page ranges like `1-3, 5` become one PDF per range, delivered as a ZIP
- **Extract pages** — pull selected pages into a single new PDF
- **Rotate** — 90° / 180° / 270°, all pages or just the ones you pick
- **Images → PDF** — each image becomes one page, in the order shown
- **Page previews** — thumbnails, page count, page size and file size before you run a job
- **Private by design** — uploads live only in memory; no disk writes, no database
- **Honest errors** — password-protected PDFs and bad page ranges are refused with a clear message

![Split with page thumbnails](docs/screenshot-split.png)

## Tech stack

Python · Flask · pypdf · PyMuPDF (thumbnails) · Pillow · vanilla JS drag-and-drop UI

## Run locally

```bash
pip install -r requirements.txt
python run.py            # http://127.0.0.1:5000
```

Sample files to try it with are in `sample_data/` (regenerate with
`python scripts/make_samples.py`).

## Tests

```bash
pip install pytest
python -m pytest tests -q
```

9 tests cover merge order, split ZIP contents, extract, per-page rotation,
images-to-PDF, range validation, thumbnail info and the merge API.

## Deploy

`render.yaml` is included for a free Render web service. Note: free hosting
sleeps when idle, so the first request after a quiet spell takes a few
seconds to wake. For an always-on internal tool, run it on any small server —
it's a single Flask process. Upload limit is configurable with `MAX_UPLOAD_MB`
(default 25).

## License

MIT — see [LICENSE](LICENSE). Built by Zohaib Ullah, Full-Stack Developer.
