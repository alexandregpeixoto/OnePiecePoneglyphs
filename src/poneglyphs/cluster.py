from __future__ import annotations

import math
from collections import Counter

import numpy as np
import pandas as pd

from .io import read_csv, write_csv
from .paths import WorkbenchPaths


def _cluster_labels(matrix: np.ndarray, method: str, target_symbols: int | None) -> np.ndarray:
    if len(matrix) == 0:
        return np.array([], dtype=int)
    if len(matrix) == 1:
        return np.array([0], dtype=int)

    from sklearn.cluster import AgglomerativeClustering, KMeans
    from sklearn.preprocessing import StandardScaler

    scaled = StandardScaler().fit_transform(matrix)
    if method == "hdbscan":
        try:
            import hdbscan

            return hdbscan.HDBSCAN(min_cluster_size=5, min_samples=2).fit_predict(scaled)
        except Exception:
            method = "kmeans"

    if method == "agglomerative":
        clusters = target_symbols or max(20, min(120, int(round(math.sqrt(len(matrix)) * 1.4))))
        clusters = max(1, min(int(clusters), len(matrix)))
        return AgglomerativeClustering(n_clusters=clusters).fit_predict(scaled)

    clusters = target_symbols or max(20, min(120, int(round(math.sqrt(len(matrix)) * 1.4))))
    clusters = max(1, min(int(clusters), len(matrix)))
    return KMeans(n_clusters=clusters, random_state=42, n_init=10).fit_predict(scaled)


def cluster_embeddings(
    paths: WorkbenchPaths,
    method: str = "kmeans",
    target_symbols: int | None = None,
) -> pd.DataFrame:
    if method not in {"kmeans", "agglomerative", "hdbscan"}:
        raise ValueError("method must be one of: kmeans, agglomerative, hdbscan")
    index = read_csv(paths.glyphs / "embeddings_index.csv")
    matrix_path = paths.glyphs / "embeddings.npy"
    if index.empty or not matrix_path.exists():
        raise RuntimeError("No embeddings found. Run `poneglyph embed` first.")

    matrix = np.load(matrix_path)
    labels = _cluster_labels(matrix, method=method, target_symbols=target_symbols)
    counts = Counter(labels)
    ordered_labels = [label for label, _count in counts.most_common()]
    symbol_lookup = {label: f"PON_{i + 1:04d}" for i, label in enumerate(ordered_labels)}

    clusters = index.copy()
    clusters["cluster_label"] = labels
    clusters["symbol_id"] = [symbol_lookup[label] for label in labels]
    clusters["cluster_method"] = method
    clusters["review_status"] = clusters.get("review_status", "unreviewed")
    clusters["is_noise"] = clusters.get("is_noise", False)
    write_csv(clusters, paths.symbols / "provisional_clusters.csv")

    reviewed_path = paths.symbols / "reviewed_inventory.csv"
    if not reviewed_path.exists():
        reviewed = clusters[
            ["glyph_id", "image_id", "crop_path", "symbol_id", "review_status", "is_noise"]
        ].copy()
        reviewed["reviewed_symbol_id"] = reviewed["symbol_id"]
        reviewed["review_note"] = ""
        write_csv(reviewed, reviewed_path)
    return clusters
