from __future__ import annotations

from pathlib import Path

import pandas as pd

from .io import read_csv, write_csv
from .paths import WorkbenchPaths


def _load_inventory(paths: WorkbenchPaths) -> pd.DataFrame:
    reviewed = read_csv(paths.symbols / "reviewed_inventory.csv")
    if not reviewed.empty:
        return reviewed
    provisional = read_csv(paths.symbols / "provisional_clusters.csv")
    if provisional.empty:
        raise RuntimeError("No clusters found. Run `poneglyph cluster` first.")
    reviewed = provisional[["glyph_id", "image_id", "crop_path", "symbol_id", "review_status", "is_noise"]].copy()
    reviewed["reviewed_symbol_id"] = reviewed["symbol_id"]
    reviewed["review_note"] = ""
    write_csv(reviewed, paths.symbols / "reviewed_inventory.csv")
    return reviewed


def _save_review(
    paths: WorkbenchPaths,
    glyph_id: str,
    reviewed_symbol_id: str,
    is_noise: bool,
    review_note: str,
) -> pd.DataFrame:
    inventory = _load_inventory(paths)
    mask = inventory["glyph_id"] == glyph_id
    if not mask.any():
        raise ValueError(f"Unknown glyph_id: {glyph_id}")
    inventory.loc[mask, "reviewed_symbol_id"] = reviewed_symbol_id
    inventory.loc[mask, "is_noise"] = bool(is_noise)
    inventory.loc[mask, "review_status"] = "reviewed"
    inventory.loc[mask, "review_note"] = review_note
    write_csv(inventory, paths.symbols / "reviewed_inventory.csv")
    return inventory


def launch_review_ui(paths: WorkbenchPaths, host: str = "127.0.0.1", port: int = 7860) -> None:
    try:
        import gradio as gr
    except Exception as exc:  # pragma: no cover - optional dependency
        raise RuntimeError("Gradio is required for the review UI. Install with `py -m pip install -e .[ui]`.") from exc

    inventory = _load_inventory(paths)
    if inventory.empty:
        raise RuntimeError("No glyph inventory available.")

    def glyph_options(symbol_filter: str = "") -> list[str]:
        work = _load_inventory(paths)
        if symbol_filter:
            work = work[
                work["reviewed_symbol_id"].astype(str).str.contains(symbol_filter, case=False, na=False)
                | work["symbol_id"].astype(str).str.contains(symbol_filter, case=False, na=False)
            ]
        return work["glyph_id"].head(500).tolist()

    def load_glyph(glyph_id: str):
        work = _load_inventory(paths)
        row = work[work["glyph_id"] == glyph_id].iloc[0]
        return (
            Path(row["crop_path"]),
            row["symbol_id"],
            row["reviewed_symbol_id"],
            bool(row["is_noise"]),
            row.get("review_note", ""),
            work[work["reviewed_symbol_id"] == row["reviewed_symbol_id"]].head(25),
        )

    def apply_review(glyph_id: str, reviewed_symbol_id: str, is_noise: bool, review_note: str):
        work = _save_review(paths, glyph_id, reviewed_symbol_id, is_noise, review_note)
        row = work[work["glyph_id"] == glyph_id].iloc[0]
        return f"Saved {glyph_id} as {row['reviewed_symbol_id']} (noise={bool(row['is_noise'])})."

    with gr.Blocks(title="Poneglyph Glyph Review") as app:
        gr.Markdown("# Poneglyph Glyph Review\nReview glyph clusters, merge IDs, and mark noise.")
        with gr.Row():
            symbol_filter = gr.Textbox(label="Filter symbol", value="")
            refresh = gr.Button("Refresh")
        glyph_id = gr.Dropdown(choices=glyph_options(), label="Glyph")
        with gr.Row():
            image = gr.Image(label="Glyph crop", type="filepath")
            neighbors = gr.Dataframe(label="Same reviewed symbol sample")
        with gr.Row():
            original_symbol = gr.Textbox(label="Original cluster", interactive=False)
            reviewed_symbol = gr.Textbox(label="Reviewed symbol")
            noise = gr.Checkbox(label="Noise")
        note = gr.Textbox(label="Review note")
        save = gr.Button("Save Review")
        status = gr.Textbox(label="Status", interactive=False)

        refresh.click(lambda value: gr.Dropdown(choices=glyph_options(value)), inputs=symbol_filter, outputs=glyph_id)
        glyph_id.change(load_glyph, inputs=glyph_id, outputs=[image, original_symbol, reviewed_symbol, noise, note, neighbors])
        save.click(apply_review, inputs=[glyph_id, reviewed_symbol, noise, note], outputs=status)

    app.launch(server_name=host, server_port=port)
