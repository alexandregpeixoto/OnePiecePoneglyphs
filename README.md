# Poneglyph Workbench

Local research tooling for investigating the fictional Poneglyph writing system from *One Piece*. The project is a speculative computer-vision and cryptanalysis workbench, not a claim of canonical decipherment.

## Quick Start

```powershell
py -m pip install -e .[ui,viz]
poneglyph env
poneglyph catalog
poneglyph segment
poneglyph embed
poneglyph cluster
poneglyph decode
poneglyph report
poneglyph ui
```

If CUDA/SAM2 is installed later, the same data layout can be used for GPU-assisted segmentation and review.

## Main Outputs

- `data/catalog/images.csv`
- `data/segments/image_masks.jsonl`
- `data/glyphs/glyph_instances.csv`
- `data/glyphs/crops/`
- `data/glyphs/embeddings.npy`
- `data/glyphs/embeddings_index.csv`
- `data/symbols/provisional_clusters.csv`
- `data/symbols/reviewed_inventory.csv`
- `data/translations/japanese_anchors.csv`
- `data/decoding/symbol_sequences.csv`
- `data/decoding/anchor_alignments.csv`
- `data/decoding/mapping_suggestions.csv`
- `data/decoding/symbol_mappings.csv`
- `data/decoding/decoded_sequences.csv`
- `data/decoding/decoding_scores.csv`
- `data/decoding/decoder_report.md`
- `data/reports/research_report.md`

## Glyph-to-Language Decoder

The decoder converts reviewed/provisional glyph clusters into symbol sequences, tests candidate reading directions, aligns known contextual anchor text, and generates weak mapping suggestions.

Default decoding is conservative:

```powershell
poneglyph decode
```

This uses only mappings in `data/decoding/symbol_mappings.csv` with status `manual`, `reviewed`, or `accepted`. Suggested mappings are written to `data/decoding/mapping_suggestions.csv`, but they are not used as translation output until promoted.

To preview weak candidates without accepting them:

```powershell
poneglyph decode --include-suggestions
```

Manual mappings can target Latin letters, syllables, words, Japanese tokens, or semantic labels by editing `data/decoding/symbol_mappings.csv`.

## First Translation Anchor

The first context-supported anchor is Roger's Skypiea message:

```text
我ここに至り この文を最果てへと導く
海賊 ゴール・D・ロジャー
```

English gloss:

```text
I have come here and will lead this passage to the very end.
Pirate Gol D. Roger.
```

This is used as a Japanese-first alignment target. It is not treated as a solved glyph-by-glyph decipherment.
