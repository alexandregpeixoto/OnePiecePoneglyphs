# Poneglyph Workbench Research Report

## Disclaimer
Poneglyphs are fictional. This report is speculative unless a claim is explicitly tied to official material.

## Dataset
- Images cataloged: 40
- Local images: 17
- Web/Fandom images: 23
- Near-duplicate rows: 8
- Glyph candidates: 11674
- Provisional clusters: 120
- Reviewed glyphs: 0

## Top Symbols
| rank | symbol_id | count | frequency |
| --- | --- | --- | --- |
| 1 | PON_0001 | 795 | 0.06810005139626521 |
| 2 | PON_0002 | 523 | 0.04480041117012164 |
| 3 | PON_0003 | 504 | 0.0431728627719719 |
| 4 | PON_0004 | 495 | 0.042401918793900976 |
| 5 | PON_0005 | 349 | 0.029895494260750385 |
| 6 | PON_0006 | 303 | 0.025955113928387872 |
| 7 | PON_0007 | 277 | 0.02372794243618297 |
| 8 | PON_0008 | 275 | 0.023556621552167208 |
| 9 | PON_0009 | 251 | 0.02150077094397807 |
| 10 | PON_0010 | 221 | 0.01893095768374165 |
| 11 | PON_0011 | 204 | 0.017474730169607676 |
| 12 | PON_0012 | 204 | 0.017474730169607676 |
| 13 | PON_0013 | 184 | 0.01576152132945006 |
| 14 | PON_0014 | 183 | 0.01567586088744218 |
| 15 | PON_0015 | 172 | 0.01473359602535549 |
| 16 | PON_0016 | 166 | 0.014219633373308206 |
| 17 | PON_0017 | 160 | 0.013705670721260922 |
| 18 | PON_0018 | 160 | 0.013705670721260922 |
| 19 | PON_0019 | 152 | 0.013020387185197876 |
| 20 | PON_0020 | 149 | 0.012763405859174234 |

## Top N-Grams
| n | ngram | count |
| --- | --- | --- |
| 2 | PON_0001 PON_0001 | 83 |
| 2 | PON_0001 PON_0002 | 47 |
| 2 | PON_0002 PON_0002 | 46 |
| 2 | PON_0001 PON_0003 | 45 |
| 2 | PON_0004 PON_0004 | 43 |
| 2 | PON_0003 PON_0002 | 42 |
| 2 | PON_0001 PON_0004 | 42 |
| 2 | PON_0002 PON_0001 | 40 |
| 2 | PON_0003 PON_0001 | 36 |
| 2 | PON_0002 PON_0005 | 34 |
| 2 | PON_0003 PON_0003 | 33 |
| 2 | PON_0005 PON_0001 | 30 |
| 2 | PON_0008 PON_0001 | 28 |
| 2 | PON_0001 PON_0007 | 26 |
| 2 | PON_0002 PON_0003 | 26 |
| 2 | PON_0003 PON_0006 | 25 |
| 2 | PON_0001 PON_0005 | 25 |
| 2 | PON_0001 PON_0008 | 24 |
| 2 | PON_0001 PON_0006 | 24 |
| 2 | PON_0001 PON_0009 | 22 |

## Japanese-First Anchors
| anchor_id | filename_contains | canon_status | japanese_text | romanization | english_gloss | notes | anchor_tokens |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ANCHOR_ROGER_SKYPIEA_001 | Roger_s_Message_on_Skypiea_s_Poneglyph | context_supported_official_phrase_not_glyph_deciphered | 我ここに至り この文を最果てへと導く 海賊 ゴール・D・ロジャー | Ware koko ni itari, kono bun o saihate e to michibiku. Kaizoku, Goru Di Roja. | I have come here and will lead this passage to the very end. Pirate Gol D. Roger. | Use as a Japanese-first alignment target. Do not treat this as a solved glyph-by-glyph decipherment. | 我/ここに/至り/この文/を/最果て/へと/導く/海賊/ゴール・D・ロジャー |

## Decoder Status
- Decoded sequence rows: 160
- Candidate mapping suggestions: 20

## Top Decoder Scores
| image_id | sequence_id | direction | symbol_count | mapped_count | coverage | repeat_structure_score | decoder_score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LOCAL_0001 | LOCAL_0001_ltr | ltr | 276 | 0 | 0.0 | 0.25 | 0.0 |
| LOCAL_0002 | LOCAL_0002_ltr | ltr | 776 | 0 | 0.0 | 0.1198453608247422 | 0.0 |
| LOCAL_0003 | LOCAL_0003_ltr | ltr | 422 | 0 | 0.0 | 0.2251184834123223 | 0.0 |
| LOCAL_0004 | LOCAL_0004_ltr | ltr | 373 | 0 | 0.0 | 0.2520107238605897 | 0.0 |
| LOCAL_0005 | LOCAL_0005_ltr | ltr | 118 | 0 | 0.0 | 0.347457627118644 | 0.0 |
| LOCAL_0006 | LOCAL_0006_ltr | ltr | 250 | 0 | 0.0 | 0.26 | 0.0 |
| LOCAL_0007 | LOCAL_0007_ltr | ltr | 104 | 0 | 0.0 | 0.5 | 0.0 |
| LOCAL_0008 | LOCAL_0008_ltr | ltr | 138 | 0 | 0.0 | 0.3260869565217391 | 0.0 |
| LOCAL_0009 | LOCAL_0009_ltr | ltr | 73 | 0 | 0.0 | 0.5342465753424658 | 0.0 |
| LOCAL_0010 | LOCAL_0010_ltr | ltr | 86 | 0 | 0.0 | 0.5465116279069767 | 0.0 |

## Recommended Next Experiments
1. Review 300-800 glyph instances in the UI and mark noise aggressively.
2. Manually segment Roger's Skypiea message into visible glyph groups.
3. Align those groups against Japanese morphemes before testing English hypotheses.
4. Promote only visually defensible decoder suggestions to manual/reviewed mappings.
5. Re-run clustering after merge/split decisions and compare n-gram stability.