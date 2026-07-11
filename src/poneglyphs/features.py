from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from .io import read_csv, write_csv
from .paths import WorkbenchPaths


FEATURE_SIZE = 32


def _cv2_or_none():
    try:
        import cv2

        return cv2
    except Exception:
        return None


def normalize_crop(crop: np.ndarray, size: int = FEATURE_SIZE) -> np.ndarray:
    crop = (crop > 0).astype(np.uint8) * 255
    if crop.size == 0:
        return np.zeros((size, size), dtype=np.uint8)
    ys, xs = np.where(crop > 0)
    if len(xs) and len(ys):
        crop = crop[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    image = Image.fromarray(crop)
    image.thumbnail((size - 4, size - 4), Image.Resampling.LANCZOS)
    canvas = Image.new("L", (size, size), 0)
    canvas.paste(image, ((size - image.width) // 2, (size - image.height) // 2))
    return np.asarray(canvas)


def feature_vector(crop: np.ndarray) -> np.ndarray:
    norm = normalize_crop(crop)
    binary = (norm > 0).astype(np.float32)
    flat = binary.reshape(-1)
    row_profile = binary.mean(axis=1)
    col_profile = binary.mean(axis=0)

    ys, xs = np.where(binary > 0)
    stats = np.zeros(3, dtype=np.float32)
    if len(xs) and len(ys):
        box_width = xs.max() - xs.min() + 1
        box_height = ys.max() - ys.min() + 1
        stats = np.array(
            [
                binary.mean(),
                box_width / max(1, box_height),
                len(xs) / max(1, box_width * box_height),
            ],
            dtype=np.float32,
        )

    cv2 = _cv2_or_none()
    if cv2 is not None:
        hu = cv2.HuMoments(cv2.moments((norm > 0).astype(np.uint8))).ravel()
        hu = (-np.sign(hu) * np.log10(np.abs(hu) + 1e-12)).astype(np.float32)
    else:
        hu = np.zeros(7, dtype=np.float32)
    return np.concatenate([flat, row_profile, col_profile, stats, hu]).astype(np.float32)


def build_embeddings(paths: WorkbenchPaths) -> tuple[pd.DataFrame, np.ndarray]:
    glyphs = read_csv(paths.glyphs / "glyph_instances.csv")
    if glyphs.empty:
        raise RuntimeError("No glyph instances found. Run `poneglyph segment` first.")

    rows = []
    vectors = []
    for _, glyph in glyphs.iterrows():
        crop_path = Path(glyph["crop_path"])
        with Image.open(crop_path) as image:
            crop = np.asarray(image.convert("L"))
        vectors.append(feature_vector(crop))
        rows.append(
            {
                "glyph_id": glyph["glyph_id"],
                "image_id": glyph["image_id"],
                "crop_path": glyph["crop_path"],
                "review_status": glyph.get("review_status", "unreviewed"),
                "is_noise": bool(glyph.get("is_noise", False)),
            }
        )

    matrix = np.vstack(vectors).astype(np.float32)
    index = pd.DataFrame(rows)
    paths.glyphs.mkdir(parents=True, exist_ok=True)
    np.save(paths.glyphs / "embeddings.npy", matrix)
    write_csv(index, paths.glyphs / "embeddings_index.csv")
    return index, matrix
