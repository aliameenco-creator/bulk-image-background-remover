"""
Bulk Background Remover
=======================
Removes the background from hundreds of images using AI (rembg / U^2-Net).

Usage examples:
    # Process every image in the "input" folder, save results to "output"
    python remove_bg.py

    # Process a specific folder
    python remove_bg.py --input "C:\\path\\to\\photos" --output "C:\\path\\to\\results"

    # Process a single image
    python remove_bg.py --input "C:\\path\\to\\photo.jpg"

    # Put a solid white background instead of transparency
    python remove_bg.py --bg-color 255,255,255

Outputs are saved as PNG (so transparency is preserved).
"""

import argparse
import sys
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# Image extensions we know how to read.
SUPPORTED = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff", ".tif", ".gif"}


def parse_args():
    p = argparse.ArgumentParser(
        description="Remove the background from one image or a whole folder of images."
    )
    p.add_argument(
        "--input", "-i", default="input",
        help="Input folder OR a single image file. Default: ./input",
    )
    p.add_argument(
        "--output", "-o", default="output",
        help="Folder where results are saved. Default: ./output",
    )
    p.add_argument(
        "--bg-color", default=None,
        help="Optional solid background color as 'R,G,B' (e.g. 255,255,255 for white). "
             "If omitted, the background is made transparent.",
    )
    p.add_argument(
        "--model", default="u2net",
        help="rembg model name (u2net, u2netp, u2net_human_seg, isnet-general-use, ...). "
             "Default: u2net",
    )
    p.add_argument(
        "--workers", "-w", type=int, default=4,
        help="Number of images to process in parallel. Default: 4",
    )
    p.add_argument(
        "--overwrite", action="store_true",
        help="Re-process images even if the output already exists.",
    )
    return p.parse_args()


def collect_images(input_path: Path):
    """Return a list of image files to process."""
    if input_path.is_file():
        if input_path.suffix.lower() in SUPPORTED:
            return [input_path]
        sys.exit(f"'{input_path}' is not a supported image type.")
    if input_path.is_dir():
        files = [
            f for f in sorted(input_path.iterdir())
            if f.is_file() and f.suffix.lower() in SUPPORTED
        ]
        return files
    sys.exit(f"Input path does not exist: {input_path}")


def parse_bg_color(value):
    if value is None:
        return None
    try:
        parts = [int(x) for x in value.split(",")]
        if len(parts) == 3 and all(0 <= c <= 255 for c in parts):
            return tuple(parts) + (255,)  # add full alpha
    except ValueError:
        pass
    sys.exit(f"Invalid --bg-color '{value}'. Use 'R,G,B' like 255,255,255.")


def process_one(file: Path, out_dir: Path, session, bg_color, overwrite):
    """Process a single image. Returns (file, status_message)."""
    from rembg import remove
    from PIL import Image

    out_file = out_dir / (file.stem + ".png")
    if out_file.exists() and not overwrite:
        return file, "skipped (already done)"

    try:
        with Image.open(file) as img:
            img = img.convert("RGBA")
            result = remove(img, session=session)

        if bg_color is not None:
            background = Image.new("RGBA", result.size, bg_color)
            background.paste(result, (0, 0), result)
            result = background.convert("RGB")
            out_file = out_dir / (file.stem + ".jpg")

        result.save(out_file)
        return file, "done"
    except Exception as e:  # noqa: BLE001 - report any per-image failure, keep going
        return file, f"FAILED: {e}"


def main():
    args = parse_args()

    # Imported here so that --help works even before dependencies are installed.
    try:
        from rembg import new_session
    except ImportError:
        sys.exit(
            "Missing dependencies. Install them first with:\n"
            "    pip install -r requirements.txt"
        )

    input_path = Path(args.input)
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    bg_color = parse_bg_color(args.bg_color)

    images = collect_images(input_path)
    if not images:
        sys.exit(
            f"No images found in '{input_path}'.\n"
            f"Put your images there (supported: {', '.join(sorted(SUPPORTED))})."
        )

    print(f"Found {len(images)} image(s). Loading AI model '{args.model}'...")
    session = new_session(args.model)  # load model once, reuse for every image

    start = time.time()
    done = skipped = failed = 0

    print(f"Processing with {args.workers} worker(s)...\n")
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(process_one, f, out_dir, session, bg_color, args.overwrite): f
            for f in images
        }
        for i, future in enumerate(as_completed(futures), 1):
            file, status = future.result()
            if status == "done":
                done += 1
            elif status.startswith("skipped"):
                skipped += 1
            else:
                failed += 1
            print(f"[{i}/{len(images)}] {file.name} -> {status}")

    elapsed = time.time() - start
    print(
        f"\nFinished in {elapsed:.1f}s. "
        f"Done: {done}, Skipped: {skipped}, Failed: {failed}."
    )
    print(f"Results saved in: {out_dir.resolve()}")


if __name__ == "__main__":
    main()
