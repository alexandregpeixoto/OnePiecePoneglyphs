from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

import pandas as pd

from .anchors import ensure_default_anchors
from .io import read_csv, write_csv
from .paths import WorkbenchPaths


VALID_DIRECTIONS = ("ltr", "rtl", "ttb", "btt")

MAPPING_COLUMNS = [
    "mapping_id",
    "symbol_id",
    "target_type",
    "target_value",
    "language",
    "confidence",
    "source",
    "status",
    "notes",
]


@dataclass(frozen=True)
class DecodeConfig:
    direction: str = "auto"
    min_mapping_confidence: float = 0.0
    unknown_token: str = "?"
    include_suggestions: bool = False


def _bool_series(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.lower().isin({"true", "1", "yes"})


def load_inventory(paths: WorkbenchPaths) -> pd.DataFrame:
    reviewed = read_csv(paths.symbols / "reviewed_inventory.csv")
    if not reviewed.empty:
        symbol_column = "reviewed_symbol_id" if "reviewed_symbol_id" in reviewed.columns else "symbol_id"
        inventory = reviewed.copy()
        inventory["decode_symbol_id"] = inventory[symbol_column]
    else:
        provisional = read_csv(paths.symbols / "provisional_clusters.csv")
        if provisional.empty:
            raise RuntimeError("No symbol inventory found. Run `poneglyph cluster` first.")
        inventory = provisional.copy()
        inventory["decode_symbol_id"] = inventory["symbol_id"]

    glyphs = read_csv(paths.glyphs / "glyph_instances.csv")
    if not glyphs.empty:
        merge_cols = ["glyph_id", "line_no", "order_idx", "x", "y", "center_x", "center_y", "width", "height", "area"]
        available = [column for column in merge_cols if column in glyphs.columns]
        inventory = inventory.merge(glyphs[available], on="glyph_id", how="left", suffixes=("", "_glyph"))
    if "is_noise" in inventory.columns:
        inventory = inventory[~_bool_series(inventory["is_noise"])].copy()
    return inventory


def _sort_inventory(inventory: pd.DataFrame, direction: str) -> pd.DataFrame:
    direction = direction.lower()
    work = inventory.copy()
    if direction == "rtl":
        return work.sort_values(["image_id", "line_no", "center_x"], ascending=[True, True, False])
    if direction == "ttb":
        return work.sort_values(["image_id", "center_x", "center_y"], ascending=[True, True, True])
    if direction == "btt":
        return work.sort_values(["image_id", "center_x", "center_y"], ascending=[True, True, False])
    return work.sort_values(["image_id", "line_no", "order_idx"], ascending=[True, True, True])


def _directions(direction: str) -> list[str]:
    direction = str(direction).lower()
    if direction == "auto":
        return list(VALID_DIRECTIONS)
    if direction not in VALID_DIRECTIONS:
        raise ValueError(f"Unsupported direction: {direction}")
    return [direction]


def extract_symbol_sequences(paths: WorkbenchPaths, direction: str = "ltr", write: bool = True) -> pd.DataFrame:
    inventory = load_inventory(paths)
    if inventory.empty:
        return pd.DataFrame(columns=["image_id", "sequence_id", "direction", "symbol_count", "symbol_sequence"])
    sorted_inventory = _sort_inventory(inventory, direction)
    rows = []
    for image_id, group in sorted_inventory.groupby("image_id", sort=True):
        symbols = group["decode_symbol_id"].dropna().astype(str).tolist()
        rows.append(
            {
                "image_id": image_id,
                "sequence_id": f"{image_id}_{direction}",
                "direction": direction,
                "symbol_count": len(symbols),
                "unique_symbols": len(set(symbols)),
                "symbol_sequence": " ".join(symbols),
            }
        )
    sequences = pd.DataFrame(rows)
    if write:
        write_csv(sequences, paths.decoding / "symbol_sequences.csv")
    return sequences


def extract_directional_symbol_sequences(paths: WorkbenchPaths, directions: list[str]) -> pd.DataFrame:
    frames = [extract_symbol_sequences(paths, direction=direction, write=False) for direction in directions]
    sequences = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    write_csv(sequences, paths.decoding / "symbol_sequences.csv")
    return sequences


def ensure_mapping_table(paths: WorkbenchPaths) -> pd.DataFrame:
    paths.ensure_dirs()
    path = paths.decoding / "symbol_mappings.csv"
    if path.exists():
        mappings = pd.read_csv(path)
        for column in MAPPING_COLUMNS:
            if column not in mappings.columns:
                mappings[column] = ""
        return mappings[MAPPING_COLUMNS]
    mappings = pd.DataFrame(columns=MAPPING_COLUMNS)
    write_csv(mappings, path)
    return mappings


def japanese_anchor_tokens(text: str) -> list[str]:
    # Default tokenization is intentionally coarse and editable in japanese_anchors.csv.
    normalized = str(text).replace("\r", "\n")
    explicit = re.split(r"[|\n]+", normalized)
    if len([part for part in explicit if part.strip()]) > 2:
        return [part.strip() for part in explicit if part.strip()]
    pattern = r"ゴール・D・ロジャー|[一-龯々]+|[ぁ-んー]+|[ァ-ヶー・A-Za-z0-9]+|[。、,.]"
    tokens = re.findall(pattern, normalized)
    return [token for token in tokens if token.strip()]


def _image_matches_for_anchor(paths: WorkbenchPaths, filename_contains: str) -> pd.DataFrame:
    catalog = read_csv(paths.catalog / "images.csv")
    if catalog.empty:
        return pd.DataFrame()
    mask = catalog["filename"].astype(str).str.contains(str(filename_contains), case=False, regex=False)
    return catalog[mask].copy()


def _chunk_symbols(symbols: list[str], chunk_count: int) -> list[list[str]]:
    if chunk_count <= 0:
        return []
    if not symbols:
        return [[] for _ in range(chunk_count)]
    chunks = []
    total = len(symbols)
    for index in range(chunk_count):
        start = math.floor(index * total / chunk_count)
        end = math.floor((index + 1) * total / chunk_count)
        chunks.append(symbols[start:end])
    return chunks


def build_anchor_alignments(
    paths: WorkbenchPaths,
    direction: str = "ltr",
    sequences: pd.DataFrame | None = None,
    write: bool = True,
) -> pd.DataFrame:
    anchors = ensure_default_anchors(paths)
    if sequences is None:
        sequences = extract_symbol_sequences(paths, direction=direction, write=False)
    rows = []
    for _, anchor in anchors.iterrows():
        matches = _image_matches_for_anchor(paths, anchor.get("filename_contains", ""))
        tokens = (
            [part.strip() for part in str(anchor.get("anchor_tokens", "")).split("|") if part.strip()]
            if "anchor_tokens" in anchor and pd.notna(anchor.get("anchor_tokens"))
            else []
        )
        if not tokens:
            tokens = japanese_anchor_tokens(anchor.get("japanese_text", ""))
        for _, image in matches.iterrows():
            sequence_row = sequences[sequences["image_id"] == image["image_id"]]
            if sequence_row.empty:
                continue
            symbol_sequence = str(sequence_row.iloc[0]["symbol_sequence"]).split()
            chunks = _chunk_symbols(symbol_sequence, len(tokens))
            for idx, (token, chunk) in enumerate(zip(tokens, chunks), start=1):
                counts = Counter(chunk)
                dominant_symbol, dominant_count = counts.most_common(1)[0] if counts else ("", 0)
                rows.append(
                    {
                        "anchor_id": anchor["anchor_id"],
                        "image_id": image["image_id"],
                        "filename": image["filename"],
                        "direction": direction,
                        "token_index": idx,
                        "japanese_token": token,
                        "symbol_chunk": " ".join(chunk),
                        "chunk_symbol_count": len(chunk),
                        "dominant_symbol": dominant_symbol,
                        "dominant_symbol_share": dominant_count / max(1, len(chunk)),
                        "confidence": min(0.35, dominant_count / max(1, len(chunk)) * 0.35),
                        "status": "weak_anchor_alignment",
                        "notes": "Uniform alignment candidate; requires manual review before use as a mapping.",
                    }
                )
    alignments = pd.DataFrame(rows)
    if write:
        write_csv(alignments, paths.decoding / "anchor_alignments.csv")
    return alignments


def suggest_mappings_from_alignments(paths: WorkbenchPaths) -> pd.DataFrame:
    alignments = read_csv(paths.decoding / "anchor_alignments.csv")
    existing = ensure_mapping_table(paths)
    rows = []
    if not alignments.empty:
        grouped = (
            alignments[alignments["dominant_symbol"].fillna("").astype(str) != ""]
            .groupby(["dominant_symbol", "japanese_token"])
            .agg(
                support=("anchor_id", "size"),
                mean_confidence=("confidence", "mean"),
                example_image=("image_id", "first"),
                directions=("direction", lambda values: ",".join(sorted(set(map(str, values))))),
            )
            .reset_index()
            .sort_values(["support", "mean_confidence"], ascending=[False, False])
        )
        for index, row in grouped.iterrows():
            rows.append(
                {
                    "mapping_id": f"MAP_SUGGESTED_{index + 1:04d}",
                    "symbol_id": row["dominant_symbol"],
                    "target_type": "japanese_token",
                    "target_value": row["japanese_token"],
                    "language": "ja",
                    "confidence": round(float(row["mean_confidence"]), 4),
                    "source": f"anchor_alignment:{row['example_image']}:{row['directions']}",
                    "status": "suggested",
                    "notes": (
                        f"Support={row['support']}; directions={row['directions']}. Weak candidate; "
                        "promote to reviewed/manual only after visual validation."
                    ),
                }
            )
    suggestions = pd.DataFrame(rows, columns=MAPPING_COLUMNS)
    write_csv(suggestions, paths.decoding / "mapping_suggestions.csv")
    if existing.empty:
        combined = suggestions.copy()
    else:
        protected = existing[existing["status"].astype(str).str.lower() != "suggested"].copy()
        combined = pd.concat([protected, suggestions], ignore_index=True)
        combined = combined.drop_duplicates(subset=["symbol_id", "target_type", "target_value", "source"], keep="first")
    write_csv(combined[MAPPING_COLUMNS], paths.decoding / "symbol_mappings.csv")
    return suggestions


def _active_mapping(paths: WorkbenchPaths, min_confidence: float, include_suggestions: bool) -> dict[str, str]:
    mappings = ensure_mapping_table(paths)
    if mappings.empty:
        return {}
    work = mappings.copy()
    work["confidence"] = pd.to_numeric(work["confidence"], errors="coerce").fillna(0.0)
    work = work[work["confidence"] >= min_confidence]
    allowed_statuses = {"reviewed", "manual", "accepted"}
    if include_suggestions:
        allowed_statuses.add("suggested")
    work["normalized_status"] = work["status"].astype(str).str.lower().str.strip()
    work = work[work["normalized_status"].isin(allowed_statuses)]
    work = work[work["target_value"].fillna("").astype(str).str.strip() != ""]
    # Prefer reviewed/manual mappings over machine suggestions, then higher confidence.
    status_rank = {"reviewed": 0, "manual": 1, "accepted": 1, "suggested": 2}
    work["status_rank"] = work["normalized_status"].map(status_rank).fillna(9)
    work = work.sort_values(["symbol_id", "status_rank", "confidence"], ascending=[True, True, False])
    return work.drop_duplicates("symbol_id").set_index("symbol_id")["target_value"].to_dict()


def decode_sequences(
    paths: WorkbenchPaths,
    config: DecodeConfig,
    sequences: pd.DataFrame | None = None,
) -> pd.DataFrame:
    if sequences is None:
        sequences = extract_directional_symbol_sequences(paths, _directions(config.direction))
    mapping = _active_mapping(paths, config.min_mapping_confidence, config.include_suggestions)
    rows = []
    for _, row in sequences.iterrows():
        symbols = str(row["symbol_sequence"]).split()
        decoded_tokens = [mapping.get(symbol, config.unknown_token) for symbol in symbols]
        mapped = sum(1 for symbol in symbols if symbol in mapping)
        rows.append(
            {
                "image_id": row["image_id"],
                "sequence_id": row["sequence_id"],
                "direction": row["direction"],
                "symbol_count": len(symbols),
                "mapped_count": mapped,
                "coverage": mapped / max(1, len(symbols)),
                "active_mapping_count": len(mapping),
                "suggestions_enabled": config.include_suggestions,
                "decoded_text": " ".join(decoded_tokens),
                "symbol_sequence": " ".join(symbols),
            }
        )
    decoded = pd.DataFrame(rows)
    write_csv(decoded, paths.decoding / "decoded_sequences.csv")
    return decoded


def score_decodings(decoded: pd.DataFrame, unknown_token: str = "?") -> pd.DataFrame:
    if decoded.empty:
        return pd.DataFrame(
            columns=[
                "image_id",
                "sequence_id",
                "direction",
                "coverage",
                "repeat_structure_score",
                "decoder_score",
            ]
        )
    rows = []
    for _, row in decoded.iterrows():
        symbols = str(row["symbol_sequence"]).split()
        decoded_tokens = str(row["decoded_text"]).split()
        symbol_repeat_ratio = 1.0 - (len(set(symbols)) / max(1, len(symbols)))
        known_tokens = [token for token in decoded_tokens if token != unknown_token]
        known_repeat_ratio = 1.0 - (len(set(known_tokens)) / max(1, len(known_tokens))) if known_tokens else 0.0
        repeat_structure_score = 1.0 - min(1.0, abs(symbol_repeat_ratio - known_repeat_ratio))
        coverage = float(row["coverage"])
        rows.append(
            {
                "image_id": row["image_id"],
                "sequence_id": row["sequence_id"],
                "direction": row["direction"],
                "symbol_count": int(row["symbol_count"]),
                "mapped_count": int(row["mapped_count"]),
                "coverage": coverage,
                "repeat_structure_score": repeat_structure_score,
                "decoder_score": coverage * (0.75 + (repeat_structure_score * 0.25)),
            }
        )
    scores = pd.DataFrame(rows).sort_values("decoder_score", ascending=False)
    return scores


def _truncated(value: object, limit: int = 220) -> str:
    text = str(value)
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def run_decoder(paths: WorkbenchPaths, config: DecodeConfig) -> dict[str, pd.DataFrame]:
    paths.ensure_dirs()
    ensure_mapping_table(paths)
    directions = _directions(config.direction)
    sequences = extract_directional_symbol_sequences(paths, directions)
    alignment_frames = [
        build_anchor_alignments(
            paths,
            direction=direction,
            sequences=sequences[sequences["direction"] == direction].copy(),
            write=False,
        )
        for direction in directions
    ]
    alignments = pd.concat(alignment_frames, ignore_index=True) if alignment_frames else pd.DataFrame()
    write_csv(alignments, paths.decoding / "anchor_alignments.csv")
    suggestions = suggest_mappings_from_alignments(paths)
    decoded = decode_sequences(paths, config, sequences=sequences)
    scores = score_decodings(decoded, unknown_token=config.unknown_token)
    write_csv(scores, paths.decoding / "decoding_scores.csv")
    active_mapping_count = len(_active_mapping(paths, config.min_mapping_confidence, config.include_suggestions))

    report_lines = [
        "# Glyph-to-Language Decoder Report",
        "",
        "## Status",
        "This decoder is a candidate-generation layer. Suggested mappings are weak until reviewed.",
        "By default, only mappings with status `manual`, `reviewed`, or `accepted` are used for decoded text.",
        "",
        f"- Symbol sequences: {len(sequences)}",
        f"- Directions evaluated: {', '.join(directions)}",
        f"- Anchor alignment rows: {len(alignments)}",
        f"- Mapping suggestions: {len(suggestions)}",
        f"- Suggestions enabled for decoding: {config.include_suggestions}",
        f"- Active mappings used: {active_mapping_count}",
        f"- Decoded sequences: {len(decoded)}",
        f"- Minimum mapping confidence: {config.min_mapping_confidence}",
        "",
        "## Highest Coverage Decodings",
    ]
    if decoded.empty:
        report_lines.append("No decoded sequences available.")
    else:
        top = decoded.sort_values(["coverage", "mapped_count"], ascending=[False, False]).head(10).copy()
        top["decoded_text"] = top["decoded_text"].map(_truncated)
        report_lines.append(top[["image_id", "direction", "symbol_count", "mapped_count", "coverage", "decoded_text"]].to_string(index=False))
    report_lines.extend(["", "## Decoder Scores"])
    if scores.empty:
        report_lines.append("No scores available.")
    else:
        report_lines.append(scores.head(10).to_string(index=False))
    report_lines.extend(
        [
            "",
            "## Mapping Workflow",
            "1. Inspect `data/decoding/mapping_suggestions.csv` and glyph crops for the proposed symbol-token pairs.",
            "2. Copy trustworthy rows into `data/decoding/symbol_mappings.csv` with status `manual`, `reviewed`, or `accepted`.",
            "3. Re-run `poneglyph decode` for conservative output, or add `--include-suggestions` to preview weak candidates.",
        ]
    )
    report = "\n".join(report_lines)
    (paths.decoding / "decoder_report.md").write_text(report, encoding="utf-8")
    return {
        "sequences": sequences,
        "alignments": alignments,
        "suggestions": suggestions,
        "decoded": decoded,
        "scores": scores,
    }
