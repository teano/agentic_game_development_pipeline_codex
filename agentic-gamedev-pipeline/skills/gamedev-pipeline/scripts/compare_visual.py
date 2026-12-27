#!/usr/bin/env python3
"""Prepare a native-scale review pair from two local stills. No acceptance verdict.

Example
  python compare_visual.py target.png observed.png review.png --data fields.json

Optional UTF-8 data (use existing matching IDs and conditions)
  {"reference":{"action":{"text":"Save","bounds":[10,20,90,44]}},
   "actual":{"action":{"text":"Saved","bounds":[12,20,90,44]}}}

Supply text, bounds or both. Bounds use [x,y,width,height] in oriented image
pixels from the top left. Deltas are actual minus reference for equal sizes.
Missing keys indicate gaps in the supplied data. Text is compared literally.
With no structured bounds, --measure returns unpaired edge regions, not IDs.
Repeat --layer PATH for transparent source stills. Regions use four-way
connectivity at alpha >= --min-alpha, before compositing. Each outer row or
column reports [pixel count, median R, median G, median B] for that region.
Coordinates are local to the source. Inspect the final result for visibility.
--sample X Y W H compares a matched interior on equal-size frames after
matting. Exclude text, edges and intentional detail. Per axis, step is the
maximum absolute RGB channel change between neighbors. Bend is the maximum
absolute second difference. Values are in decoded 8-bit channel units, not
perceptual scores. No color profile conversion or automatic verdict.
The JSON summary goes to stdout. Exit 0 means the artifacts were prepared.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys

try:
    from PIL import Image, ImageDraw, ImageOps
except ImportError:
    raise SystemExit("Pillow unavailable. Inspect the two originals directly.")

HEADER = 28
GAP = 12
MIN_COLUMN = 168
MAX_PIXELS = 32_000_000  # allocation guard for the complete output, not a QA threshold


def load_frame(path: Path, matte: str | None, pixel_limit=MAX_PIXELS):
    data = path.read_bytes()
    with Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "WEBP", "BMP", "GIF", "TIFF")) as src:
        if getattr(src, "n_frames", 1) != 1:
            raise ValueError(f"{path}: select the intended still from the sequence first")
        if src.width * src.height > pixel_limit:
            raise ValueError(f"{path}: inspect the original separately (large image)")
        oriented = ImageOps.exif_transpose(src)
        rgba = oriented.convert("RGBA")
        meta = dict(file=path.name, sha256=hashlib.sha256(data).hexdigest(),
                    size=list(oriented.size), profile_present=bool(src.info.get("icc_profile")))
        if matte is None:
            return rgba, meta
        frame = Image.new("RGB", oriented.size, matte)
        frame.paste(rgba, mask=rgba.getchannel("A"))
        return frame, meta


def render_pair(left, right):
    offset = max(left.width, MIN_COLUMN) + GAP
    width = offset + max(right.width, MIN_COLUMN)
    height = HEADER + max(left.height, right.height)
    if width * height > MAX_PIXELS:
        raise ValueError("Pair too large. Inspect originals separately without rescaling.")
    pair = Image.new("RGB", (width, height), "#1B2736")
    draw = ImageDraw.Draw(pair)
    for x, name, frame in [(0, "REFERENCE", left), (offset, "ACTUAL", right)]:
        caption = f"{name}   {frame.width} x {frame.height}"
        draw.text((x + 6, 8), caption, fill="white")
        pair.paste(frame, (x, HEADER))
    return pair, [[0, HEADER], [offset, HEADER]]


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"Duplicate key {key!r}")
        result[key] = value
    return result


def read_elements(path):
    raw = sys.stdin.buffer.read() if str(path) == "-" else path.read_bytes()
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or set(data) != {"reference", "actual"}:
        raise ValueError("Data must contain reference and actual maps")
    for group in data.values():
        if not isinstance(group, dict):
            raise ValueError("Expected an object keyed by element ID")
        for key, fields in group.items():
            if (not key.strip() or not isinstance(fields, dict) or not fields
                    or fields.keys() - {"text", "bounds"}):
                raise ValueError(f"Invalid record for {key!r}. Supply text or bounds.")
            if "text" in fields and not isinstance(fields["text"], str):
                raise ValueError(f"{key}: text must be a string")
            if "bounds" in fields:
                box = fields["bounds"]
                if (not isinstance(box, list) or len(box) != 4
                        or not all(type(v) in (int, float) and math.isfinite(v) for v in box)
                        or box[2] < 0 or box[3] < 0):
                    raise ValueError(f"{key}: expected finite [x,y,width,height]")
    return data["reference"], data["actual"], hashlib.sha256(raw).hexdigest()


def compare_elements(reference, actual, same_size):
    """Report source facts only. IDs are supplied by the caller, never inferred."""
    result = {}
    for key in sorted(reference.keys() | actual.keys()):
        a, b = reference.get(key, {}), actual.get(key, {})
        changes = {}
        for field in sorted(a.keys() | b.keys()):
            if field not in a or field not in b:
                changes[field] = {"missing_in_data": "actual" if field in a else "reference"}
            elif field == "text":
                changes[field] = ("equal" if a[field] == b[field] else
                                  {"reference": a[field], "actual": b[field]})
            else:
                bounds = {"reference": a[field], "actual": b[field]}
                if same_size:
                    bounds["delta"] = [y - x for x, y in zip(a[field], b[field])]
                changes[field] = bounds
        result[key] = changes
    return result


def estimate(frame, limit):
    """Find visible edge groups without assuming a palette, layer or object identity."""
    try:
        import cv2
        import numpy as np
    except (ImportError, OSError):
        return None
    pixels = np.asarray(frame)
    edges = cv2.Canny(pixels, 40, 100)
    joined = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((3, 5), np.uint8))
    # Contours include nested shapes such as controls inside a panel.
    contours, _ = cv2.findContours(joined, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    boxes = set()
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        if min(w, h) >= 6 and w * h >= 120 and (w, h) != frame.size:
            boxes.add((x, y, w, h))
    selected = []
    for box in sorted(boxes, key=lambda b: (-b[2] * b[3], b[1], b[0], b[2])):
        if any(max(abs(i - j) for i, j in zip(box, prior)) <= 2 for prior in selected):
            continue
        selected.append(box)
        if len(selected) == limit:
            break
    return sorted(selected, key=lambda b: (b[1], b[0]))


def layer_regions(path, limit, min_alpha):
    # Bound component table memory even for a checkerboard of isolated pixels.
    frame, meta = load_frame(path, None, pixel_limit=2_000_000)
    lo, hi = frame.getchannel("A").getextrema()
    meta["min_alpha"] = min_alpha
    if hi < min_alpha:
        return dict(meta, components=0, regions=[])
    if lo >= min_alpha:
        return dict(meta, unavailable="Fully opaque at this alpha cutoff")
    try:
        import cv2
        import numpy as np
    except (ImportError, OSError):
        return dict(meta, unavailable="Layer measurements require OpenCV and NumPy")

    raw = np.asarray(frame)
    mask = (raw[:, :, 3] >= min_alpha).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=4)
    selected = np.argsort(-stats[1:, cv2.CC_STAT_AREA], kind="stable")[:limit] + 1
    regions = []
    for label in selected:
        x, y, w, h, area = map(int, stats[label])
        rows = labels[y:y+h, x:x+w]
        rgb = raw[y:y+h, x:x+w, :3]
        edges = {}
        for name, line, colors in (
            ("top", rows[0], rgb[0]), ("bottom", rows[-1], rgb[-1]),
            ("left", rows[:, 0], rgb[:, 0]), ("right", rows[:, -1], rgb[:, -1]),
        ):
            pixels = colors[line == label]
            edges[name] = [len(pixels), *np.median(pixels, axis=0).tolist()]
        regions.append(dict(bounds=[x, y, w, h], area=area, edges=edges))
    return dict(meta, components=count - 1, regions=regions)


def sample_interior(frame, box):
    """Scan both directions with constant auxiliary memory."""
    x, y, w, h = box
    if min(x, y) < 0 or min(w, h) < 3 or x+w > frame.width or y+h > frame.height:
        raise ValueError("Sample must be inside both frames and at least 3 by 3 pixels")
    if w*h > 1_000_000:
        raise ValueError("Use a smaller representative sample (up to 1 MP)")
    pixels = frame.load()

    def axis(lines, length, dx, dy):
        steps = bends = equal = peak = 0
        for line in range(lines):
            px, py = x + line*dy, y + line*dx
            previous = pixels[px, py]
            before = None
            for _ in range(1, length):
                px += dx
                py += dy
                current = pixels[px, py]
                step = max(abs(a-b) for a, b in zip(previous, current))
                steps += step
                peak = max(peak, step)
                equal += step == 0
                if before is not None:
                    bends += max(abs(a-2*b+c) for a, b, c in zip(before, previous, current))
                before, previous = previous, current
        pairs = lines * (length - 1)
        return dict(mean_step=steps/pairs, maximum_step=peak,
                    equal_fraction=equal/pairs, mean_bend=bends/(lines*(length-2)))

    return dict(horizontal=axis(h, w, 1, 0), vertical=axis(w, h, 0, 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reference", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("output", type=Path, help="new PNG in an authorized evidence directory")
    parser.add_argument("--data", type=Path, help="UTF-8 JSON with element maps, or - for stdin")
    parser.add_argument("--sample", type=int, nargs=4, metavar=("X", "Y", "W", "H"),
                        help="matched interior bounds, up to 1 MP, minimum 3x3")
    parser.add_argument("--measure", action="store_true", help="estimate pixel regions if data lacks bounds")
    parser.add_argument("--layer", type=Path, action="append", help="source layer to inspect (up to 2 MP)")
    parser.add_argument("--min-alpha", type=int, default=1, help="layer opacity cutoff (1-255)")
    parser.add_argument("--limit", type=int, default=12, help="maximum regions per image (1-50)")
    parser.add_argument("--matte", default="#FFFFFF", help="shared #RRGGBB background for transparency")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png" or not re.fullmatch(r"#[a-fA-F0-9]{6}", args.matte):
        parser.error("Use a .png output and a #RRGGBB matte")
    if not 1 <= args.min_alpha <= 255:
        parser.error("--min-alpha must be 1 through 255")
    if not 1 <= args.limit <= 50:
        parser.error("--limit must be 1 through 50")
    try:
        left, ref = load_frame(args.reference, args.matte)
        right, actual = load_frame(args.actual, args.matte)
        same = left.size == right.size
        report = dict(reference=ref, actual=actual, matte=args.matte, same_size=same)
        if not same:
            report["note"] = "Different sizes. Native scale, no geometry deltas."
        if ref["profile_present"] or actual["profile_present"]:
            report["color_note"] = "Embedded profiles not converted. Use originals for color judgments."
        a, b = {}, {}
        if args.data:
            a, b, report["data_sha256"] = read_elements(args.data)
            report["elements"] = compare_elements(a, b, same)
        if args.sample:
            if not same:
                raise ValueError("Sample requires equal-size matched frames")
            report["sample"] = dict(bounds=args.sample, reference=sample_interior(left, args.sample),
                                    actual=sample_interior(right, args.sample))
        if args.measure:
            have_bounds = any("bounds" in item for group in (a, b) for item in group.values())
            if have_bounds:
                report["pixel_estimates"] = "Skipped in favor of supplied bounds"
            else:
                boxes = estimate(left, args.limit)
                report["pixel_estimates"] = (
                    "Unavailable: use original frames or supply bounds (requires OpenCV and NumPy)"
                    if boxes is None else dict(reference=boxes, actual=estimate(right, args.limit)))
        if args.layer:
            report["layers"] = [layer_regions(path, args.limit, args.min_alpha) for path in args.layer]
        pair, report["origins"] = render_pair(left, right)
        summary = json.dumps(report, ensure_ascii=False, allow_nan=False).encode("utf-8", "backslashreplace")
        with args.output.open("xb") as output:
            pair.save(output, format="PNG", compress_level=2)
        sys.stdout.buffer.write(summary + b"\n")
    except (OSError, ValueError, OverflowError, Image.DecompressionBombError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
