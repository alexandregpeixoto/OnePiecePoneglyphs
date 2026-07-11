from __future__ import annotations

from collections import Counter

import pandas as pd

from .anchors import ensure_default_anchors
from .io import read_csv, write_csv
from .paths import WorkbenchPaths


def _markdown_table(df: pd.DataFrame, max_rows: int = 20) -> str:
    if df.empty:
        return "No rows available."
    shown = df.head(max_rows).copy()
    columns = [str(column) for column in shown.columns]
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for _, row in shown.iterrows():
        values = [str(row[column]).replace("\n", " ").replace("|", "/") for column in shown.columns]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def _sequence_groups(paths: WorkbenchPaths, inventory: pd.DataFrame) -> list[tuple[tuple[str, int], list[str]]]:
    if inventory.empty:
        return []
    symbol_column = "reviewed_symbol_id" if "reviewed_symbol_id" in inventory.columns else "symbol_id"
    work = inventory.copy()
    if "is_noise" in work.columns:
        work = work[~work["is_noise"].astype(bool)]
    if "line_no" not in work.columns or "order_idx" not in work.columns:
        glyphs = read_csv(paths.glyphs / "glyph_instances.csv")
        if not glyphs.empty:
            work = work.merge(glyphs[["glyph_id", "line_no", "order_idx"]], on="glyph_id", how="left")
    groups = []
    for key, group in work.sort_values(["image_id", "line_no", "order_idx"]).groupby(["image_id", "line_no"]):
        symbols = group[symbol_column].dropna().astype(str).tolist()
        if symbols:
            groups.append((key, symbols))
    return groups


def build_frequency_tables(paths: WorkbenchPaths) -> tuple[pd.DataFrame, pd.DataFrame]:
    inventory = read_csv(paths.symbols / "reviewed_inventory.csv")
    if inventory.empty:
        inventory = read_csv(paths.symbols / "provisional_clusters.csv")
    if inventory.empty:
        raise RuntimeError("No symbols found. Run `poneglyph cluster` first.")

    symbol_column = "reviewed_symbol_id" if "reviewed_symbol_id" in inventory.columns else "symbol_id"
    work = inventory.copy()
    if "is_noise" in work.columns:
        work = work[~work["is_noise"].astype(bool)]

    frequency = work[symbol_column].value_counts().rename_axis("symbol_id").reset_index(name="count")
    frequency["frequency"] = frequency["count"] / max(1, frequency["count"].sum())
    frequency.insert(0, "rank", range(1, len(frequency) + 1))

    ngrams = Counter()
    for _key, sequence in _sequence_groups(paths, inventory):
        for n in (2, 3, 4):
            if len(sequence) < n:
                continue
            for gram in zip(*[sequence[i:] for i in range(n)]):
                ngrams[(n, " ".join(gram))] += 1
    ngram_df = pd.DataFrame(
        [{"n": n, "ngram": gram, "count": count} for (n, gram), count in ngrams.most_common()]
    )
    write_csv(frequency, paths.reports / "symbol_frequency.csv")
    write_csv(ngram_df, paths.reports / "ngram_frequency.csv")
    return frequency, ngram_df


def generate_report(paths: WorkbenchPaths) -> str:
    paths.ensure_dirs()
    catalog = read_csv(paths.catalog / "images.csv")
    duplicates = read_csv(paths.catalog / "near_duplicates.csv")
    glyphs = read_csv(paths.glyphs / "glyph_instances.csv")
    clusters = read_csv(paths.symbols / "provisional_clusters.csv")
    reviewed = read_csv(paths.symbols / "reviewed_inventory.csv")
    decoded = read_csv(paths.decoding / "decoded_sequences.csv")
    scores = read_csv(paths.decoding / "decoding_scores.csv")
    suggestions = read_csv(paths.decoding / "mapping_suggestions.csv")
    anchors = ensure_default_anchors(paths)
    frequency, ngrams = build_frequency_tables(paths)

    reviewed_count = 0
    if not reviewed.empty and "review_status" in reviewed.columns:
        reviewed_count = int((reviewed["review_status"] == "reviewed").sum())

    lines = [
        "# Poneglyph Workbench Research Report",
        "",
        "## Disclaimer",
        "Poneglyphs are fictional. This report is speculative unless a claim is explicitly tied to official material.",
        "",
        "## Dataset",
        f"- Images cataloged: {len(catalog)}",
        f"- Local images: {int((catalog['collection'] == 'local_original').sum()) if not catalog.empty else 0}",
        f"- Web/Fandom images: {int((catalog['collection'] == 'web_fandom').sum()) if not catalog.empty else 0}",
        f"- Near-duplicate rows: {len(duplicates)}",
        f"- Glyph candidates: {len(glyphs)}",
        f"- Provisional clusters: {clusters['symbol_id'].nunique() if not clusters.empty else 0}",
        f"- Reviewed glyphs: {reviewed_count}",
        "",
        "## Top Symbols",
        _markdown_table(frequency, max_rows=20),
        "",
        "## Top N-Grams",
        _markdown_table(ngrams, max_rows=20),
        "",
        "## Japanese-First Anchors",
        _markdown_table(anchors, max_rows=10),
        "",
        "## Decoder Status",
        f"- Decoded sequence rows: {len(decoded)}",
        f"- Candidate mapping suggestions: {len(suggestions)}",
        "",
        "## Top Decoder Scores",
        _markdown_table(scores, max_rows=10),
        "",
        "## Recommended Next Experiments",
        "1. Review 300-800 glyph instances in the UI and mark noise aggressively.",
        "2. Manually segment Roger's Skypiea message into visible glyph groups.",
        "3. Align those groups against Japanese morphemes before testing English hypotheses.",
        "4. Promote only visually defensible decoder suggestions to manual/reviewed mappings.",
        "5. Re-run clustering after merge/split decisions and compare n-gram stability.",
    ]
    report = "\n".join(lines)
    report_path = paths.reports / "research_report.md"
    report_path.write_text(report, encoding="utf-8")
    return report
