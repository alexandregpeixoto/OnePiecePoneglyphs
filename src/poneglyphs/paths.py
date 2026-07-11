from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".avif",
    ".bmp",
    ".tif",
    ".tiff",
}


@dataclass(frozen=True)
class WorkbenchPaths:
    root: Path
    local_images: Path
    web_images: Path
    data: Path
    catalog: Path
    segments: Path
    glyphs: Path
    crops: Path
    symbols: Path
    transcriptions: Path
    translations: Path
    decoding: Path
    reports: Path

    @classmethod
    def from_root(cls, root: Path | str = ".") -> "WorkbenchPaths":
        root = Path(root).resolve()
        data = root / "data"
        glyphs = data / "glyphs"
        return cls(
            root=root,
            local_images=root / "images",
            web_images=root / "web_images" / "fandom_poneglyph",
            data=data,
            catalog=data / "catalog",
            segments=data / "segments",
            glyphs=glyphs,
            crops=glyphs / "crops",
            symbols=data / "symbols",
            transcriptions=data / "transcriptions",
            translations=data / "translations",
            decoding=data / "decoding",
            reports=data / "reports",
        )

    def ensure_dirs(self) -> None:
        for path in [
            self.data,
            self.catalog,
            self.segments,
            self.glyphs,
            self.crops,
            self.symbols,
            self.transcriptions,
            self.translations,
            self.decoding,
            self.reports,
        ]:
            path.mkdir(parents=True, exist_ok=True)


def natural_key(path: Path | str) -> list[object]:
    import re

    name = Path(path).name.lower()
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", name)]


def iter_image_files(path: Path) -> list[Path]:
    if not path.exists():
        return []
    return sorted(
        [p for p in path.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS],
        key=natural_key,
    )
