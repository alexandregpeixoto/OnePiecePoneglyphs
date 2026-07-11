from __future__ import annotations

from pathlib import Path

import pandas as pd
from PIL import Image, ImageOps

from .io import dhash, hamming_hex, read_source_metadata, sha1_file, write_csv
from .paths import WorkbenchPaths, iter_image_files


def _image_metadata(path: Path, collection: str, image_id: str, source: dict[str, str]) -> dict:
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        width, height, mode, fmt = image.width, image.height, image.mode, image.format
    return {
        "image_id": image_id,
        "collection": collection,
        "filename": path.name,
        "path": str(path),
        "width": width,
        "height": height,
        "mode": mode,
        "format": fmt,
        "bytes": path.stat().st_size,
        "sha1": sha1_file(path),
        "dhash": dhash(path),
        "source_title": source.get("title", ""),
        "source_page": source.get("source_page", ""),
        "image_url": source.get("image_url", ""),
        "source_collection": source.get("source_collection", ""),
        "classification": source.get("classification", "local user-provided dataset"),
        "include": True,
        "review_status": "unreviewed",
        "notes": "",
    }


def build_catalog(paths: WorkbenchPaths) -> pd.DataFrame:
    rows = []
    web_meta = read_source_metadata(paths.web_images / "fandom_poneglyph_sources.csv")
    sources = [
        ("LOCAL", "local_original", paths.local_images, {}),
        ("WEB", "web_fandom", paths.web_images, web_meta),
    ]
    counter = 0
    for prefix, collection, folder, source_lookup in sources:
        for image_path in iter_image_files(folder):
            counter += 1
            image_id = f"{prefix}_{counter:04d}" if prefix == "WEB" else f"LOCAL_{counter:04d}"
            source = source_lookup.get(image_path.name, {})
            rows.append(_image_metadata(image_path, collection, image_id, source))
    return pd.DataFrame(rows)


def find_near_duplicates(catalog: pd.DataFrame, max_hamming: int = 4) -> pd.DataFrame:
    if catalog.empty:
        return pd.DataFrame(columns=["duplicate_group", "image_id", "collection", "filename", "path", "dhash"])

    parent = list(range(len(catalog)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        root_left = find(left)
        root_right = find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    for left in range(len(catalog)):
        for right in range(left + 1, len(catalog)):
            exact = catalog.loc[left, "sha1"] == catalog.loc[right, "sha1"]
            perceptual = hamming_hex(catalog.loc[left, "dhash"], catalog.loc[right, "dhash"]) <= max_hamming
            if exact or perceptual:
                union(left, right)

    groups: dict[int, list[int]] = {}
    for index in range(len(catalog)):
        groups.setdefault(find(index), []).append(index)

    rows = []
    duplicate_groups = [indices for indices in groups.values() if len(indices) > 1]
    for group_index, indices in enumerate(duplicate_groups, start=1):
        group_id = f"DUP_{group_index:03d}"
        for _, row in catalog.iloc[indices].iterrows():
            rows.append(
                {
                    "duplicate_group": group_id,
                    "image_id": row["image_id"],
                    "collection": row["collection"],
                    "filename": row["filename"],
                    "path": row["path"],
                    "dhash": row["dhash"],
                }
            )
    return pd.DataFrame(rows)


def catalog_command(paths: WorkbenchPaths) -> tuple[pd.DataFrame, pd.DataFrame]:
    paths.ensure_dirs()
    catalog = build_catalog(paths)
    duplicates = find_near_duplicates(catalog)
    write_csv(catalog, paths.catalog / "images.csv")
    write_csv(duplicates, paths.catalog / "near_duplicates.csv")
    return catalog, duplicates
