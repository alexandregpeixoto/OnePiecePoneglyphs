from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .anchors import ensure_default_anchors
from .catalog import catalog_command
from .cluster import cluster_embeddings
from .decoder import DecodeConfig, run_decoder
from .env import environment_table, install_hint
from .features import build_embeddings
from .paths import WorkbenchPaths
from .report import generate_report
from .review_ui import launch_review_ui
from .segment import segment_catalog


def _paths(args: argparse.Namespace) -> WorkbenchPaths:
    return WorkbenchPaths.from_root(Path(args.root))


def cmd_env(args: argparse.Namespace) -> int:
    table = environment_table(include_gpu=args.gpu)
    print(table.to_string(index=False))
    print()
    print(install_hint())
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    paths = _paths(args)
    paths.ensure_dirs()
    anchors = ensure_default_anchors(paths)
    print(f"Initialized workbench at {paths.root}")
    print(f"Japanese anchors: {len(anchors)}")
    return 0


def cmd_catalog(args: argparse.Namespace) -> int:
    paths = _paths(args)
    catalog, duplicates = catalog_command(paths)
    print(f"Cataloged images: {len(catalog)}")
    print(f"Near-duplicate rows: {len(duplicates)}")
    print(paths.catalog / "images.csv")
    return 0


def cmd_segment(args: argparse.Namespace) -> int:
    paths = _paths(args)
    glyphs = segment_catalog(paths, engine=args.engine, max_side=args.max_side)
    print(f"Glyph candidates: {len(glyphs)}")
    print(paths.glyphs / "glyph_instances.csv")
    return 0


def cmd_embed(args: argparse.Namespace) -> int:
    paths = _paths(args)
    index, matrix = build_embeddings(paths)
    print(f"Embeddings: {matrix.shape[0]} rows x {matrix.shape[1]} features")
    print(paths.glyphs / "embeddings.npy")
    print(paths.glyphs / "embeddings_index.csv")
    return 0


def cmd_cluster(args: argparse.Namespace) -> int:
    paths = _paths(args)
    clusters = cluster_embeddings(paths, method=args.method, target_symbols=args.target_symbols)
    print(f"Clustered glyphs: {len(clusters)}")
    print(f"Symbols: {clusters['symbol_id'].nunique() if not clusters.empty else 0}")
    print(paths.symbols / "provisional_clusters.csv")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    paths = _paths(args)
    ensure_default_anchors(paths)
    report = generate_report(paths)
    print(report)
    print()
    print(paths.reports / "research_report.md")
    return 0


def cmd_decode(args: argparse.Namespace) -> int:
    paths = _paths(args)
    config = DecodeConfig(
        direction=args.direction,
        min_mapping_confidence=args.min_confidence,
        unknown_token=args.unknown_token,
        include_suggestions=args.include_suggestions,
    )
    outputs = run_decoder(paths, config)
    print("Glyph-to-language decoder complete.")
    print(f"Symbol sequences: {len(outputs['sequences'])}")
    print(f"Anchor alignments: {len(outputs['alignments'])}")
    print(f"Mapping suggestions: {len(outputs['suggestions'])}")
    print(f"Decoded sequences: {len(outputs['decoded'])}")
    print(f"Decoder scores: {len(outputs['scores'])}")
    print(paths.decoding / "decoder_report.md")
    return 0


def cmd_ui(args: argparse.Namespace) -> int:
    paths = _paths(args)
    launch_review_ui(paths, host=args.host, port=args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="poneglyph", description="Poneglyph research workbench")
    parser.add_argument("--root", default=".", help="Project root. Defaults to current directory.")
    sub = parser.add_subparsers(dest="command", required=True)

    env_parser = sub.add_parser("env", help="Show environment and dependency status")
    env_parser.add_argument("--gpu", action="store_true", help="Include PyTorch/CUDA checks")
    env_parser.set_defaults(func=cmd_env)

    init_parser = sub.add_parser("init", help="Create data directories and default anchors")
    init_parser.set_defaults(func=cmd_init)

    catalog_parser = sub.add_parser("catalog", help="Catalog local and web images")
    catalog_parser.set_defaults(func=cmd_catalog)

    segment_parser = sub.add_parser("segment", help="Segment candidate glyphs")
    segment_parser.add_argument("--engine", choices=["auto", "opencv", "sam2"], default="opencv")
    segment_parser.add_argument("--max-side", type=int, default=1400)
    segment_parser.set_defaults(func=cmd_segment)

    embed_parser = sub.add_parser("embed", help="Build glyph feature embeddings")
    embed_parser.set_defaults(func=cmd_embed)

    cluster_parser = sub.add_parser("cluster", help="Cluster glyph embeddings")
    cluster_parser.add_argument("--method", choices=["kmeans", "agglomerative", "hdbscan"], default="kmeans")
    cluster_parser.add_argument("--target-symbols", type=int, default=None)
    cluster_parser.set_defaults(func=cmd_cluster)

    report_parser = sub.add_parser("report", help="Generate research report")
    report_parser.set_defaults(func=cmd_report)

    decode_parser = sub.add_parser("decode", help="Generate glyph-to-language candidate decodings")
    decode_parser.add_argument("--direction", choices=["auto", "ltr", "rtl", "ttb", "btt"], default="auto")
    decode_parser.add_argument("--min-confidence", type=float, default=0.0)
    decode_parser.add_argument("--unknown-token", default="?")
    decode_parser.add_argument(
        "--include-suggestions",
        action="store_true",
        help="Use weak suggested mappings in decoded output. Default uses only manual/reviewed/accepted mappings.",
    )
    decode_parser.set_defaults(func=cmd_decode)

    ui_parser = sub.add_parser("ui", help="Launch glyph review UI")
    ui_parser.add_argument("--host", default="127.0.0.1")
    ui_parser.add_argument("--port", type=int, default=7860)
    ui_parser.set_defaults(func=cmd_ui)

    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
