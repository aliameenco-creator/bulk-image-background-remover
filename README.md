# Bulk Background Remover

A Python automation that removes the background from hundreds of images at once
using AI (the `rembg` library, powered by the U²-Net model).

Two ways to use it:
- **Web app** (`app.py`) — drag & drop in your browser, see previews, download results.
- **Command line** (`remove_bg.py`) — point it at a folder for unattended batch jobs.

Both run 100% on your computer. No API keys, no cloud, no cost.

## 🌐 Web app (easiest)

After the one-time setup below, run:

```powershell
python app.py
```

Then open **http://127.0.0.1:5000** in your browser. Drag in one or hundreds of
images, click **Remove backgrounds**, and download each result or grab them all
as a ZIP. Options in the page let you pick the AI model or swap transparency for
a solid background color. Press `CTRL+C` in the terminal to stop the app.

## 1. One-time setup

Open PowerShell in this folder and run:

```powershell
# (recommended) create an isolated environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# install dependencies
pip install -r requirements.txt
```

> The first time you run the script it downloads the AI model (~170 MB). That
> happens once; after that it works offline.

## 2. Usage

Put your images in the `input` folder, then run:

```powershell
python remove_bg.py
```

Results (transparent PNGs) appear in the `output` folder.

### Other options

```powershell
# Use a specific source/destination folder
python remove_bg.py --input "C:\path\to\photos" --output "C:\path\to\results"

# Process a single image
python remove_bg.py --input "C:\path\to\photo.jpg"

# Replace the background with a solid color (e.g. white) instead of transparency
python remove_bg.py --bg-color 255,255,255

# Speed: process more images at once (use ~ your CPU core count)
python remove_bg.py --workers 8

# Re-process images even if already done
python remove_bg.py --overwrite
```

Run `python remove_bg.py --help` to see every option.

## Notes

- Supported inputs: jpg, jpeg, png, bmp, webp, tiff, gif
- Transparent results are always saved as `.png` (PNG supports transparency).
- For photos of people specifically, try `--model u2net_human_seg` for sharper edges.
