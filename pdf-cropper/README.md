# ✂️ PDF Cropper

A tiny, local web tool to crop **every page** (or just one page) of a PDF to a
rectangle you draw with the mouse — or to exact margins you type. Built for trimming
those stubborn side/edge margins that print "borderless" settings won't remove.

- **Vector-safe** — cropping sets each page's *CropBox*, so text stays selectable and
  sharp (no re-rasterizing, no quality loss).
- **Live preview** — see exactly how a page looks cropped before you save.
- **Exact margins** — type how much to trim off each side in inches, mm, cm, or points.
- **Offline & private** — pages are rendered locally by [PyMuPDF]; nothing leaves your
  machine (the server binds to `127.0.0.1` only).

![Layout](https://img.shields.io/badge/runs-locally%20in%20your%20browser-4f8cff)

---

## Requirements

- **Python 3.9+** (tested on 3.13)
- That's it. The launch script creates a virtualenv and installs the two Python
  dependencies ([Flask] + [PyMuPDF]) for you. No Node, no system packages, no internet
  needed at runtime.

## Get it & run it

This tool lives in the [`daily_tools`](https://github.com/EstevaoUyra/daily_tools)
repository.

```bash
git clone git@github.com:EstevaoUyra/daily_tools.git
cd daily_tools/pdf-cropper

# macOS / Linux
./run.sh

# Windows
run.bat
```

The first run creates a `.venv/`, installs dependencies, then opens
**http://127.0.0.1:5005** in your default browser. Stop the server with `Ctrl+C`.

### Run it manually instead

```bash
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                        # add --no-browser to skip auto-opening
```

Use a different port with `PORT=8080 python app.py`.

---

## How to use

1. Click **Open PDF…** and choose a file. The first page appears.
2. Navigate pages with **◀ / ▶**, the page box, or the **← / →** arrow keys.
3. Set the crop region (the part you want to **keep**) either way:
   - **Drag a rectangle** over the page, or
   - Type exact **Trim margins** (Left / Top / Right / Bottom) in your chosen unit.

   Dragging and the margin boxes stay in sync, and the area outside your selection is
   dimmed so you can see what gets removed.
4. Click **👁 Preview result** to render the page exactly as it will be cropped. Click
   again to go back to editing.
5. Choose **Apply to**:
   - **All pages** — crops every page (the same crop, scaled to each page's size).
   - **This page only** — exports just the current page as a single cropped PDF.
6. Click **Crop & Save**. The result downloads as `<name>_cropped.pdf` (or
   `<name>_pN_cropped.pdf` for a single page).

> The crop is applied **proportionally** (as a fraction of each page), so it works even
> when pages aren't all the same size. Page rotation is handled automatically.

---

## How it works

| Endpoint | Purpose |
| --- | --- |
| `POST /upload` | Stores the PDF in a temp dir, returns page count & sizes. |
| `GET /page/<id>/<n>` | Renders page *n* to PNG for display (PyMuPDF). |
| `GET /preview/<id>/<n>?fx0=…` | Renders page *n* as it will look **after** cropping. |
| `POST /crop` | Applies the CropBox and returns the resulting PDF. |

Cropping never rasterizes the page — it only narrows the visible region via the
PDF CropBox, so the underlying vector text and graphics are untouched.

## Project layout

```
pdf-cropper/
├── app.py                # Flask backend (render + crop with PyMuPDF)
├── templates/
│   └── index.html        # the entire UI (HTML + CSS + vanilla JS)
├── requirements.txt
├── run.sh                # macOS/Linux launcher (venv + deps + run)
├── run.bat               # Windows launcher
├── LICENSE
└── README.md
```

## Troubleshooting

- **Port already in use** — macOS reserves `5000` for AirPlay Receiver; this app uses
  `5005`. If `5005` is busy too, run `PORT=8080 ./run.sh`.
- **Browser didn't open** — just visit the URL printed in the terminal
  (`http://127.0.0.1:5005`). Or start with `--no-browser` and open it yourself.
- **"Unknown or expired file id"** — the server was restarted; re-open the PDF.
- Uploaded PDFs are stored temporarily in your OS temp dir (`$TMPDIR/pdf_cropper`)
  only while the app runs.

## License

MIT — see [LICENSE](LICENSE). (Update the copyright holder name to your own.)

[PyMuPDF]: https://pymupdf.readthedocs.io/
[Flask]: https://flask.palletsprojects.com/
