#!/usr/bin/env python3
"""PDF Cropper — a tiny local web tool to crop PDF pages to a rectangle.

Pages are rendered to PNG with PyMuPDF (so no pdf.js / internet is needed), and the
crop is applied by setting each page's CropBox. That keeps text vector & selectable
instead of re-rasterizing — perfect for trimming stubborn side/edge margins.

Features:
  * Drag a rectangle, or type exact margins (in / mm / cm / pt) to trim per side.
  * Live preview of the cropped result before saving.
  * Crop every page, or export just the current page as a single cropped PDF.

Run:  python app.py        (opens http://127.0.0.1:5005 in your browser)
"""
import io
import os
import sys
import uuid
import tempfile
import threading
import webbrowser

import fitz  # PyMuPDF
from flask import Flask, request, jsonify, send_file, render_template, abort, Response

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024  # 500 MB upload cap

WORKDIR = os.path.join(tempfile.gettempdir(), "pdf_cropper")
os.makedirs(WORKDIR, exist_ok=True)

# file_id -> {"path": <temp pdf path>, "name": <original filename>}
SESSIONS = {}

RENDER_TARGET_PX = 1400          # target for the longer side of the preview image
MIN_ZOOM, MAX_ZOOM = 0.5, 3.0    # clamp so tiny/huge pages still render sensibly
MAX_ENUM_PAGES = 2000            # cap per-page size enumeration sent to the browser


def _session_or_404(file_id):
    sess = SESSIONS.get(file_id)
    if not sess or not os.path.exists(sess["path"]):
        abort(404, "Unknown or expired file id — please re-open the PDF.")
    return sess


def parse_fractions(src, strict=True):
    """Read & sanitize the crop rectangle (page fractions, top-left origin)."""
    try:
        fx0, fy0 = float(src["fx0"]), float(src["fy0"])
        fx1, fy1 = float(src["fx1"]), float(src["fy1"])
    except (KeyError, TypeError, ValueError):
        abort(400, "Missing or invalid crop fractions.")
    fx0, fx1 = sorted((min(max(fx0, 0.0), 1.0), min(max(fx1, 0.0), 1.0)))
    fy0, fy1 = sorted((min(max(fy0, 0.0), 1.0), min(max(fy1, 0.0), 1.0)))
    if (fx1 - fx0) < 0.001 or (fy1 - fy0) < 0.001:
        if strict:
            abort(400, "Selection too small.")
        # keep a non-empty box so a preview still renders something
        fx1 = min(1.0, fx0 + 0.001)
        fy1 = min(1.0, fy0 + 0.001)
    return fx0, fy0, fx1, fy1


def apply_crop(page, fx0, fy0, fx1, fy1):
    """Set a page's CropBox from fractional coords. Returns True if applied."""
    r = page.rect  # current visible rect, in displayed (rotated) coords
    box = fitz.Rect(
        r.x0 + fx0 * r.width, r.y0 + fy0 * r.height,
        r.x0 + fx1 * r.width, r.y0 + fy1 * r.height,
    )
    # set_cropbox expects *unrotated* coords; map back if the page is rotated.
    if page.rotation:
        box = box * page.derotation_matrix
    box.normalize()
    box.intersect(page.mediabox)  # must stay within the mediabox
    box.normalize()
    if box.is_empty or box.is_infinite:
        return False
    try:
        page.set_cropbox(box)
        return True
    except Exception:  # noqa: BLE001 - skip a page that refuses the box
        return False


def render_png(page):
    long_side = max(page.rect.width, page.rect.height) or 1.0
    zoom = max(MIN_ZOOM, min(MAX_ZOOM, RENDER_TARGET_PX / long_side))
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    return pix.tobytes("png")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    f = request.files.get("pdf")
    if not f or not f.filename:
        abort(400, "No file uploaded.")
    file_id = uuid.uuid4().hex
    path = os.path.join(WORKDIR, file_id + ".pdf")
    f.save(path)
    try:
        doc = fitz.open(path)
        if doc.page_count == 0:
            raise ValueError("PDF has no pages.")
        num_pages = doc.page_count
        # Per-page point sizes let the browser convert margins (in/mm) accurately.
        pages = []
        if num_pages <= MAX_ENUM_PAGES:
            for i in range(num_pages):
                r = doc.load_page(i).rect
                pages.append({"w": round(r.width, 2), "h": round(r.height, 2)})
        r0 = doc.load_page(0).rect
        page0 = {"w": round(r0.width, 2), "h": round(r0.height, 2)}
        doc.close()
    except Exception as e:  # noqa: BLE001 - report any open/parse failure to the UI
        if os.path.exists(path):
            os.remove(path)
        abort(400, f"Could not read PDF: {e}")
    SESSIONS[file_id] = {"path": path, "name": f.filename}
    return jsonify({"id": file_id, "name": f.filename, "num_pages": num_pages,
                    "page0": page0, "pages": pages})


@app.route("/page/<file_id>/<int:n>")
def page_image(file_id, n):
    """Render page n (1-based) to a PNG for display."""
    sess = _session_or_404(file_id)
    doc = fitz.open(sess["path"])
    try:
        if n < 1 or n > doc.page_count:
            abort(404, "Page out of range.")
        png = render_png(doc.load_page(n - 1))
    finally:
        doc.close()
    return Response(png, mimetype="image/png", headers={"Cache-Control": "no-store"})


@app.route("/preview/<file_id>/<int:n>")
def preview(file_id, n):
    """Render page n as it WILL look after cropping to the given rectangle."""
    sess = _session_or_404(file_id)
    fx0, fy0, fx1, fy1 = parse_fractions(request.args, strict=False)
    doc = fitz.open(sess["path"])
    try:
        if n < 1 or n > doc.page_count:
            abort(404, "Page out of range.")
        page = doc.load_page(n - 1)
        apply_crop(page, fx0, fy0, fx1, fy1)
        png = render_png(page)
    finally:
        doc.close()
    return Response(png, mimetype="image/png", headers={"Cache-Control": "no-store"})


@app.route("/crop", methods=["POST"])
def crop():
    """Apply the crop and return the resulting PDF.

    Body: {id, fx0, fy0, fx1, fy1, page?}
      - page omitted  -> crop every page, return the whole document.
      - page = N (1+) -> return a single-page PDF of just that cropped page.
    """
    data = request.get_json(force=True, silent=True) or {}
    sess = _session_or_404(data.get("id"))
    fx0, fy0, fx1, fy1 = parse_fractions(data, strict=True)

    page_arg = data.get("page")
    src = fitz.open(sess["path"])
    try:
        if page_arg is not None:
            try:
                n = int(page_arg)
            except (TypeError, ValueError):
                abort(400, "Invalid page number.")
            if n < 1 or n > src.page_count:
                abort(400, "Page out of range.")
            out_doc = fitz.open()
            out_doc.insert_pdf(src, from_page=n - 1, to_page=n - 1)
            ok = apply_crop(out_doc.load_page(0), fx0, fy0, fx1, fy1)
            data_bytes = out_doc.tobytes(garbage=4, deflate=True)
            out_doc.close()
            cropped = 1 if ok else 0
            suffix = f"_p{n}_cropped"
        else:
            cropped = 0
            for page in src:
                if apply_crop(page, fx0, fy0, fx1, fy1):
                    cropped += 1
            data_bytes = src.tobytes(garbage=4, deflate=True)
            suffix = "_cropped"
    finally:
        src.close()

    if cropped == 0:
        abort(400, "Could not apply the crop to any page.")

    stem = os.path.splitext(os.path.basename(sess["name"]))[0] or "document"
    return send_file(io.BytesIO(data_bytes), mimetype="application/pdf",
                     as_attachment=True, download_name=f"{stem}{suffix}.pdf")


def _open_browser(url):
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()


def main():
    host = "127.0.0.1"
    port = int(os.environ.get("PORT", "5005"))
    url = f"http://{host}:{port}/"
    print(f"\n  ✂️  PDF Cropper running at {url}\n  Press Ctrl+C to stop.\n")
    if "--no-browser" not in sys.argv:
        _open_browser(url)
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    main()
