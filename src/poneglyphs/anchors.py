from __future__ import annotations

import pandas as pd

from .io import write_csv
from .paths import WorkbenchPaths


DEFAULT_JAPANESE_ANCHORS = [
    {
        "anchor_id": "ANCHOR_ROGER_SKYPIEA_001",
        "filename_contains": "Roger_s_Message_on_Skypiea_s_Poneglyph",
        "canon_status": "context_supported_official_phrase_not_glyph_deciphered",
        "japanese_text": "我ここに至り この文を最果てへと導く\n海賊 ゴール・D・ロジャー",
        "romanization": "Ware koko ni itari, kono bun o saihate e to michibiku.\nKaizoku, Goru Di Roja.",
        "english_gloss": "I have come here and will lead this passage to the very end.\nPirate Gol D. Roger.",
        "anchor_tokens": "我|ここに|至り|この文|を|最果て|へと|導く|海賊|ゴール・D・ロジャー",
        "notes": (
            "Use as a Japanese-first alignment target. Do not treat this as a solved "
            "glyph-by-glyph decipherment."
        ),
    }
]


def ensure_default_anchors(paths: WorkbenchPaths) -> pd.DataFrame:
    paths.ensure_dirs()
    path = paths.translations / "japanese_anchors.csv"
    if path.exists():
        anchors = pd.read_csv(path)
        changed = False
        for column in DEFAULT_JAPANESE_ANCHORS[0]:
            if column not in anchors.columns:
                anchors[column] = ""
                changed = True
        for default in DEFAULT_JAPANESE_ANCHORS:
            mask = anchors["anchor_id"] == default["anchor_id"]
            if mask.any():
                for column, value in default.items():
                    if not str(anchors.loc[mask, column].iloc[0]).strip():
                        anchors.loc[mask, column] = value
                        changed = True
        if changed:
            write_csv(anchors, path)
        return anchors
    anchors = pd.DataFrame(DEFAULT_JAPANESE_ANCHORS)
    write_csv(anchors, path)
    return anchors
