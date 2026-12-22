"""One-off: turn the source photo into the small inputs build_assets.py reads.
Needs Pillow and the person mask from segment_person.swift (macOS Vision):
  swift tools/segment_person.swift photo.jpg mask.png
  python3 tools/prep_portrait.py photo.jpg mask.png
The source photo itself is not kept in this repo."""
import json, sys
from pathlib import Path
from PIL import Image, ImageFilter, ImageOps

GRID = 80  # halftone cells across the portrait circle
HERE = Path(__file__).parent

img = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert("RGB")
mask = Image.open(sys.argv[2]).convert("L").resize(img.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))

x0, y0, s = 530, 860, 560  # head and shoulders
box = (x0, y0, x0 + s, y0 + s)
alpha = mask.crop(box).resize((GRID, GRID), Image.LANCZOS)
gray = img.crop(box).convert("L").resize((GRID, GRID), Image.LANCZOS)
# stretch contrast over the person only, so the background does not flatten the face
inside = sorted(v for v, a in zip(gray.get_flattened_data(), alpha.get_flattened_data()) if a > 110)
lo, hi = inside[len(inside) // 20], inside[-len(inside) // 20]
gray = gray.point(lambda v: max(0, min(255, round((v - lo) * 255 / max(1, hi - lo)))))
# dark mode draws light as dot size, so the shaded side of the face would vanish:
# flatten the lighting first (divide by a blurred copy), keeping 30% of the original tones
face = img.crop(box).convert("L")
person = mask.crop(box).point(lambda v: 255 if v > 110 else 0)
vals = [v for v, a in zip(face.get_flattened_data(), person.get_flattened_data()) if a]
filled = Image.composite(face, Image.new("L", face.size, sum(vals) // len(vals)), person)
light = filled.filter(ImageFilter.GaussianBlur(20))
flat = Image.new("L", face.size)
flat.putdata([min(255, round(.3 * v + .7 * v / max(8, i) * 140)) for v, i in zip(filled.get_flattened_data(), light.get_flattened_data())])
dark = ImageOps.autocontrast(flat, cutoff=2, mask=person).resize((GRID, GRID), Image.LANCZOS)
grid = {"size": GRID, "lum": list(gray.get_flattened_data()), "lum_dark": list(dark.get_flattened_data()),
        "mask": list(alpha.get_flattened_data())}
(HERE / "portrait-grid.json").write_text(json.dumps(grid, separators=(",", ":")))

x0, y0, s = 615, 925, 400  # face, for the Solar System centre
img.crop((x0, y0, x0 + s, y0 + s)).resize((168, 168), Image.LANCZOS).save(HERE / "portrait-center.jpg", quality=72, optimize=True)
print("wrote portrait-grid.json and portrait-center.jpg")
