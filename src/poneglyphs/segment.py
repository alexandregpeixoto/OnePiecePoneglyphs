from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from .io import read_csv, write_csv, write_jsonl
from .paths import WorkbenchPaths


def _cv2():
    try:
        import cv2

        return cv2
    except Exception as exc:  # pragma: no cover - depends on local env
        raise RuntimeError("OpenCV is required for segmentation. Install opencv-python.") from exc


def load_rgb(path: Path, max_side: int | None = 1400) -> np.ndarray:
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        if max_side and max(image.size) > max_side:
            image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        return np.asarray(image)


def preprocess_image(rgb: np.ndarray) -> dict[str, np.ndarray]:
    cv2 = _cv2()
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    contrast = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    denoised = cv2.fastNlMeansDenoising(
        contrast,
        None,
        h=7,
        templateWindowSize=7,
        searchWindowSize=21,
    )
    binary = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        35,
        7,
    )
    if float((binary > 0).mean()) > 0.45:
        binary = 255 - binary
    binary = cv2.morphologyEx(
        binary,
        cv2.MORPH_OPEN,
        cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2)),
        iterations=1,
    )
    return {"gray": gray, "contrast": contrast, "denoised": denoised, "binary": binary}


def _group_positions(values: np.ndarray, eps: float) -> list[int]:
    if len(values) == 0:
        return []
    order = np.argsort(values)
    labels = np.zeros(len(values), dtype=int)
    current = 1
    previous = float(values[order[0]])
    labels[order[0]] = current
    for index in order[1:]:
        value = float(values[index])
        if abs(value - previous) > eps:
            current += 1
        labels[index] = current
        previous = value
    return labels.tolist()


def assign_lines(glyphs: pd.DataFrame) -> pd.DataFrame:
    if glyphs.empty:
        return glyphs
    out = glyphs.copy()
    eps = max(10.0, float(out["height"].median()) * 1.25)
    out["line_no"] = _group_positions(out["center_y"].to_numpy(dtype=float), eps)
    parts = []
    for line_no, group in out.groupby("line_no", sort=True):
        group = group.sort_values("center_x").copy()
        group["order_idx"] = np.arange(1, len(group) + 1)
        parts.append(group)
    return pd.concat(parts, ignore_index=True).sort_values(["line_no", "order_idx"]).reset_index(drop=True)


def connected_component_glyphs(image_id: str, binary: np.ndarray) -> pd.DataFrame:
    cv2 = _cv2()
    height, width = binary.shape[:2]
    work = (binary > 0).astype(np.uint8)
    work = cv2.morphologyEx(
        work,
        cv2.MORPH_CLOSE,
        cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)),
        iterations=1,
    )
    count, _labels, stats, centroids = cv2.connectedComponentsWithStats(work, connectivity=8)
    rows = []
    max_area = height * width * 0.035
    for label_index in range(1, count):
        x, y, box_width, box_height, area = stats[label_index]
        aspect = box_width / max(1, box_height)
        if area < 22 or area > max_area:
            continue
        if box_width < 3 or box_height < 3:
            continue
        if aspect > 14 or aspect < 1 / 14:
            continue
        center_x, center_y = centroids[label_index]
        rows.append(
            {
                "image_id": image_id,
                "glyph_id": f"{image_id}_G{len(rows) + 1:04d}",
                "x": int(x),
                "y": int(y),
                "width": int(box_width),
                "height": int(box_height),
                "area": int(area),
                "center_x": float(center_x),
                "center_y": float(center_y),
                "aspect": float(aspect),
                "source": "opencv_connected_components",
                "review_status": "unreviewed",
                "is_noise": False,
            }
        )
    return assign_lines(pd.DataFrame(rows))


def _save_crop(crop: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(crop).save(path)


def segment_catalog(paths: WorkbenchPaths, engine: str = "opencv", max_side: int = 1400) -> pd.DataFrame:
    if engine not in {"opencv", "auto", "sam2"}:
        raise ValueError("engine must be one of: opencv, auto, sam2")
    if engine == "sam2":
        raise RuntimeError(
            "SAM2 execution is not bundled. Use `poneglyph env --gpu` for setup checks, "
            "then run SAM2 externally or add SAM2 masks to data/segments/image_masks.jsonl. "
            "The CLI currently provides OpenCV fallback segmentation."
        )

    paths.ensure_dirs()
    catalog = read_csv(paths.catalog / "images.csv")
    if catalog.empty:
        raise RuntimeError("No catalog found. Run `poneglyph catalog` first.")

    glyph_rows: list[dict] = []
    mask_records: list[dict] = []
    for _, image_row in catalog[catalog["include"].astype(bool)].iterrows():
        image_id = str(image_row["image_id"])
        rgb = load_rgb(Path(image_row["path"]), max_side=max_side)
        processed = preprocess_image(rgb)
        binary = processed["binary"]
        glyphs = connected_component_glyphs(image_id, binary)
        mask_records.append(
            {
                "image_id": image_id,
                "source": "opencv_threshold",
                "width": int(binary.shape[1]),
                "height": int(binary.shape[0]),
                "foreground_ratio": float((binary > 0).mean()),
                "glyph_count": int(len(glyphs)),
            }
        )
        for _, glyph in glyphs.iterrows():
            x = int(glyph["x"])
            y = int(glyph["y"])
            width = int(glyph["width"])
            height = int(glyph["height"])
            crop_rel = Path("crops") / f"{glyph['glyph_id']}.png"
            crop_abs = paths.glyphs / crop_rel
            _save_crop(binary[y : y + height, x : x + width], crop_abs)
            row = glyph.to_dict()
            row["crop_path"] = str(paths.glyphs / crop_rel)
            glyph_rows.append(row)

    glyph_df = pd.DataFrame(glyph_rows)
    write_csv(glyph_df, paths.glyphs / "glyph_instances.csv")
    write_jsonl(mask_records, paths.segments / "image_masks.jsonl")
    return glyph_df
