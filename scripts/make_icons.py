#!/usr/bin/env python3
"""Generate PROJ.ico and PROJ.icns application icons from the logo."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "PROJ" / "static" / "PROJ" / "logo.png"
OUT_DIR = ROOT / "packaging" / "icons"


def make_square(size: int = 1024) -> Image.Image:
    logo = Image.open(LOGO).convert("RGBA")
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    target = int(size * 0.88)
    logo.thumbnail((target, target), Image.Resampling.LANCZOS)
    x = (size - logo.width) // 2
    y = (size - logo.height) // 2
    canvas.alpha_composite(logo, (x, y))
    return canvas


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img = make_square(1024)
    ico_path = OUT_DIR / "PROJ.ico"
    icns_path = OUT_DIR / "PROJ.icns"
    img.save(ico_path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    img.save(icns_path, format="ICNS")
    print(f"Wrote {ico_path} and {icns_path}")


if __name__ == "__main__":
    main()
