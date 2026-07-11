# Workbench Workflow

## Core Loop

Run from the project root:

```powershell
$env:PYTHONPATH='src'
py -m poneglyphs.cli env --gpu
py -m poneglyphs.cli init
py -m poneglyphs.cli catalog
py -m poneglyphs.cli segment
py -m poneglyphs.cli embed
py -m poneglyphs.cli cluster
py -m poneglyphs.cli decode
py -m poneglyphs.cli report
```

This regenerates the durable workbench data under `data/`.

## Review Loop

Install the UI extra, then launch:

```powershell
py -m pip install -e .[ui]
$env:PYTHONPATH='src'
py -m poneglyphs.cli ui
```

Review decisions are saved to:

```text
data/symbols/reviewed_inventory.csv
```

The first research milestone is not a translation. It is a trusted inventory:

- mark non-glyph noise
- merge equivalent visual clusters
- split clusters that mix different signs
- review at least 300 glyph instances
- prioritize Roger's Skypiea message as the first anchor image

## Japanese-First Decoding

The default anchor is stored in:

```text
data/translations/japanese_anchors.csv
```

The current anchor text is:

```text
我ここに至り この文を最果てへと導く
海賊 ゴール・D・ロジャー
```

Use this as an alignment target only. It is not proof of a solved Poneglyph script.

## Glyph-to-Language Decoder Loop

Run the conservative decoder:

```powershell
$env:PYTHONPATH='src'
py -m poneglyphs.cli decode
```

Generated files:

```text
data/decoding/symbol_sequences.csv
data/decoding/anchor_alignments.csv
data/decoding/mapping_suggestions.csv
data/decoding/symbol_mappings.csv
data/decoding/decoded_sequences.csv
data/decoding/decoding_scores.csv
data/decoding/decoder_report.md
```

Default behavior:

- `symbol_sequences.csv` contains directional symbol readings for each image.
- `anchor_alignments.csv` contains weak uniform alignments against known contextual text.
- `mapping_suggestions.csv` contains candidate symbol-to-token mappings.
- `symbol_mappings.csv` is the editable mapping table.
- `decoded_sequences.csv` uses only mappings with status `manual`, `reviewed`, or `accepted`.

To preview machine suggestions without promoting them:

```powershell
$env:PYTHONPATH='src'
py -m poneglyphs.cli decode --include-suggestions
```

Promotion workflow:

1. Inspect the symbol crop examples for a suggested `symbol_id`.
2. Confirm that the source image context supports the proposed target value.
3. Copy or edit the row in `symbol_mappings.csv`.
4. Set `status` to `manual`, `reviewed`, or `accepted`.
5. Re-run `decode` and compare `decoded_sequences.csv` plus `decoding_scores.csv`.
