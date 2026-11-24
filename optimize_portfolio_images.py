"""
Optimize Portfolio Images for Web
=================================
Downscales full-resolution portfolio images to modern web/Retina standards
(max 2560px on longest dimension) and generates corresponding _small.webp thumbnails.

- Replaces heavy out-of-camera RAW/JPEG exports (10-50MB) with optimized web versions (300-800KB).
- Preserves correct EXIF orientation (handles vertical/portrait phone & camera shots).
- Automatically produces _small.webp thumbnails (max width 640px) if missing.
- Safe to re-run: skips images that are already optimized.
"""

import os
import sys
from PIL import Image, ImageOps

# ==========================================
# CONFIGURATION
# ==========================================
# Target folder relative to this script
PORTFOLIO_DIR = os.path.join("content", "photo-portfolio")

# Maximum dimension (longest edge in px) for full-screen / modal display.
# 2560px is the industry standard: covers 1440p (QHD) 1:1 and displays
# razor-sharp on 4K monitors and Retina displays (MacBook Pro, 4K iMac).
MAX_FULL_DIMENSION = 2560

# Compression quality for the web full-size images (80-85 is the sweet spot:
# indistinguishable from uncompressed, ~90% smaller file size).
JPEG_QUALITY = 84

# Thumbnail width for grid views
MAX_THUMB_WIDTH = 640
WEBP_QUALITY = 80

# Image extensions to process
VALID_EXTENSIONS = ('.jpg', '.jpeg', '.png')
# ==========================================

def optimize_image(filepath):
    """
    Optimizes a single full-size image in place and ensures its _small.webp thumbnail exists.
    Returns: (original_bytes, new_bytes, thumb_created_bool)
    """
    orig_size = os.path.getsize(filepath)
    new_size = orig_size
    thumb_created = False

    base_dir, filename = os.path.split(filepath)
    name, ext = os.path.splitext(filename)
    thumb_path = os.path.join(base_dir, f"{name}_small.webp")

    try:
        # Load the image completely into memory so the file handle is closed on Windows
        with Image.open(filepath) as raw_img:
            img = ImageOps.exif_transpose(raw_img)
            if img is None:
                img = raw_img.copy()
            else:
                img = img.copy()

        # Determine whether full-res image needs resizing or re-encoding
        longest_edge = max(img.width, img.height)
        needs_downscale = longest_edge > MAX_FULL_DIMENSION
        # If it's already under 2560px but still over 1.5MB (uncompressed camera export), re-compress
        needs_recompress = orig_size > 1.5 * 1024 * 1024

        if needs_downscale or needs_recompress:
            # Downscale longest edge to MAX_FULL_DIMENSION if needed
            if needs_downscale:
                img.thumbnail((MAX_FULL_DIMENSION, MAX_FULL_DIMENSION), Image.Resampling.LANCZOS)

            # Ensure RGB mode for JPEG saving
            save_img = img
            if save_img.mode in ("RGBA", "P"):
                save_img = save_img.convert("RGB")
            elif save_img.mode != "RGB":
                save_img = save_img.convert("RGB")

            # Save back to temporary file first, then replace to avoid corruption
            temp_path = filepath + ".tmp"
            save_img.save(
                temp_path,
                format="JPEG",
                quality=JPEG_QUALITY,
                optimize=True,
                progressive=True
            )

            temp_size = os.path.getsize(temp_path)
            # Only replace if new file is actually smaller or downscaled
            if temp_size < orig_size or needs_downscale:
                os.replace(temp_path, filepath)
                new_size = temp_size
            else:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

        # Generate _small.webp thumbnail if missing or empty
        if not os.path.exists(thumb_path) or os.path.getsize(thumb_path) == 0:
            thumb_img = img.copy()
            if thumb_img.mode in ("RGBA", "P"):
                thumb_img = thumb_img.convert("RGBA")
            elif thumb_img.mode != "RGB":
                thumb_img = thumb_img.convert("RGB")

            if thumb_img.width > MAX_THUMB_WIDTH:
                ratio = MAX_THUMB_WIDTH / float(thumb_img.width)
                new_h = int(float(thumb_img.height) * ratio)
                thumb_img = thumb_img.resize((MAX_THUMB_WIDTH, new_h), Image.Resampling.LANCZOS)

            thumb_img.save(thumb_path, "WEBP", quality=WEBP_QUALITY)
            thumb_created = True

    except Exception as e:
        print(f"  [ERROR] Failed to process {filename}: {e}")
        # Clean up tmp file if left behind
        temp_path = filepath + ".tmp"
        if os.path.exists(temp_path):
            try: os.remove(temp_path)
            except: pass
        return orig_size, orig_size, False

    return orig_size, new_size, thumb_created

def run_optimization(target_dir):
    if not os.path.exists(target_dir):
        print(f"Error: Folder '{target_dir}' does not exist.")
        return

    print("=" * 65)
    print(" Portfolio Image Optimizer (Web & Retina Standard)")
    print(f" Target Directory: {target_dir}")
    print(f" Max Dimension:    {MAX_FULL_DIMENSION}px")
    print(f" JPEG Quality:     {JPEG_QUALITY}")
    print(f" Thumbnail:        {MAX_THUMB_WIDTH}px (WebP)")
    print("=" * 65)

    all_files = [
        f for f in sorted(os.listdir(target_dir))
        if f.lower().endswith(VALID_EXTENSIONS) and not f.endswith("_small.webp")
    ]

    total_orig_bytes = 0
    total_new_bytes = 0
    thumbs_made = 0
    modified_count = 0

    for f in all_files:
        full_path = os.path.join(target_dir, f)
        orig_b, new_b, thumb_made = optimize_image(full_path)
        total_orig_bytes += orig_b
        total_new_bytes += new_b
        if thumb_made:
            thumbs_made += 1

        if orig_b != new_b:
            modified_count += 1
            saved_pct = ((orig_b - new_b) / orig_b) * 100
            print(f"  ✓ {f:32} {orig_b / (1024*1024):5.1f} MB -> {new_b / (1024*1024):5.2f} MB (-{saved_pct:.0f}%)")
        else:
            print(f"  • {f:32} {orig_b / (1024*1024):5.2f} MB (already optimal)")

    saved_total_mb = (total_orig_bytes - total_new_bytes) / (1024 * 1024)
    orig_total_mb = total_orig_bytes / (1024 * 1024)
    new_total_mb = total_new_bytes / (1024 * 1024)
    pct_saved = ((total_orig_bytes - total_new_bytes) / total_orig_bytes * 100) if total_orig_bytes else 0

    print("=" * 65)
    print(" SUMMARY:")
    print(f" Processed:           {len(all_files)} images")
    print(f" Optimized full-res:  {modified_count} images")
    print(f" Created thumbnails:  {thumbs_made} new _small.webp files")
    print(f" Total folder size:   {orig_total_mb:.1f} MB -> {new_total_mb:.1f} MB")
    print(f" Space saved:         {saved_total_mb:.1f} MB (-{pct_saved:.1f}%)")
    print("=" * 65)

if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(script_dir, PORTFOLIO_DIR)
    run_optimization(target)
