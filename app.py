"""
Background Remover - Web App
============================
A local web interface for removing image backgrounds using AI (rembg / U^2-Net).

Everything runs on YOUR computer. No API keys, no cloud, no cost.

Run it:
    python app.py

Then open your browser at:
    http://127.0.0.1:5000
"""

import io
import zipfile
from pathlib import Path

from flask import Flask, request, jsonify, send_file, render_template
from PIL import Image
from rembg import new_session, remove

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024  # 64 MB per request

# Load the AI model once at startup and reuse it for every request.
# This is what makes processing many images fast.
MODELS = {}


def get_session(model_name: str):
    """Return a cached rembg session for the given model, creating it on demand."""
    if model_name not in MODELS:
        MODELS[model_name] = new_session(model_name)
    return MODELS[model_name]


def parse_bg_color(value):
    """Turn '255,255,255' into an RGBA tuple, or None for transparent."""
    if not value:
        return None
    try:
        parts = [int(x) for x in value.split(",")]
        if len(parts) == 3 and all(0 <= c <= 255 for c in parts):
            return tuple(parts) + (255,)
    except (ValueError, AttributeError):
        pass
    return None


def process_image(file_bytes: bytes, model_name: str, bg_color):
    """Remove the background from raw image bytes. Returns (png_bytes, suggested_ext)."""
    session = get_session(model_name)

    with Image.open(io.BytesIO(file_bytes)) as img:
        img = img.convert("RGBA")
        result = remove(img, session=session)

    if bg_color is not None:
        background = Image.new("RGBA", result.size, bg_color)
        background.paste(result, (0, 0), result)
        result = background.convert("RGB")
        out = io.BytesIO()
        result.save(out, format="JPEG", quality=95)
        return out.getvalue(), ".jpg"

    out = io.BytesIO()
    result.save(out, format="PNG")
    return out.getvalue(), ".png"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/remove", methods=["POST"])
def remove_single():
    """Process one image and return the result image directly."""
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    file = request.files["image"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    model_name = request.form.get("model", "u2net")
    bg_color = parse_bg_color(request.form.get("bg_color"))

    try:
        result_bytes, ext = process_image(file.read(), model_name, bg_color)
    except Exception as e:  # noqa: BLE001
        return jsonify({"error": f"Failed to process image: {e}"}), 500

    mimetype = "image/jpeg" if ext == ".jpg" else "image/png"
    stem = Path(file.filename).stem
    return send_file(
        io.BytesIO(result_bytes),
        mimetype=mimetype,
        as_attachment=False,
        download_name=f"{stem}{ext}",
    )


@app.route("/remove-batch", methods=["POST"])
def remove_batch():
    """Process many images and return them all as a single ZIP file."""
    files = request.files.getlist("images")
    if not files:
        return jsonify({"error": "No images uploaded"}), 400

    model_name = request.form.get("model", "u2net")
    bg_color = parse_bg_color(request.form.get("bg_color"))

    zip_buffer = io.BytesIO()
    errors = []
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in files:
            if not file.filename:
                continue
            try:
                result_bytes, ext = process_image(file.read(), model_name, bg_color)
                stem = Path(file.filename).stem
                zf.writestr(f"{stem}{ext}", result_bytes)
            except Exception as e:  # noqa: BLE001 - skip bad image, keep going
                errors.append(f"{file.filename}: {e}")

    zip_buffer.seek(0)
    if zip_buffer.getbuffer().nbytes == 0:
        return jsonify({"error": "No images could be processed", "details": errors}), 500

    return send_file(
        zip_buffer,
        mimetype="application/zip",
        as_attachment=True,
        download_name="backgrounds_removed.zip",
    )


if __name__ == "__main__":
    print("=" * 55)
    print("  Background Remover web app is starting...")
    print("  Open your browser at:  http://127.0.0.1:5000")
    print("  (Press CTRL+C here to stop the app)")
    print("=" * 55)
    app.run(host="127.0.0.1", port=5000, debug=False)
