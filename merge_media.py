#!/usr/bin/env python3
"""Merge Snapchat `-overlay.png` files onto their matching `-main` photos/videos.

Each subdirectory of the input folder is expected to contain a pair of files:

    <name>-main.jpg   (or .jpeg/.png/.webp/.mp4/.mov/.m4v)
    <name>-overlay.png

The PNG is alpha-composited on top of the main image, or burned into the main
video, and the result is written to the output folder.

Usage:
    python merge_media.py
    python merge_media.py --input downloads --output outputs
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v"}

MAIN_SUFFIX = "-main"
OVERLAY_SUFFIX = "-overlay"


@dataclass(frozen=True)
class Pair:
    main: Path
    overlay: Path

    @property
    def key(self) -> str:
        return self.main.stem[: -len(MAIN_SUFFIX)]

    @property
    def is_video(self) -> bool:
        return self.main.suffix.lower() in VIDEO_EXTENSIONS


def find_pairs(directory: Path) -> tuple[list[Pair], list[str]]:
    """Return the media pairs in `directory` plus any warnings."""
    warnings: list[str] = []
    overlays: dict[str, Path] = {}
    mains: dict[str, Path] = {}

    for path in sorted(directory.iterdir()):
        if not path.is_file():
            continue
        stem_lower = path.stem.lower()

        if stem_lower.endswith(OVERLAY_SUFFIX) and path.suffix.lower() == ".png":
            key = path.stem[: -len(OVERLAY_SUFFIX)]
            overlays[key] = path
        elif stem_lower.endswith(MAIN_SUFFIX) and (
            path.suffix.lower() in IMAGE_EXTENSIONS
            or path.suffix.lower() in VIDEO_EXTENSIONS
        ):
            key = path.stem[: -len(MAIN_SUFFIX)]
            if key in mains:
                warnings.append(
                    f"multiple main files for '{key}' in {directory}, using {path.name}"
                )
            mains[key] = path

    pairs: list[Pair] = []
    for key in sorted(mains):
        if key in overlays:
            pairs.append(Pair(main=mains[key], overlay=overlays[key]))
        else:
            warnings.append(f"no overlay found for {mains[key].name} in {directory}")

    for key in sorted(set(overlays) - set(mains)):
        warnings.append(f"no main file found for {overlays[key].name} in {directory}")

    return pairs, warnings


def _flatten_on_white(image: Image.Image) -> Image.Image:
    """Composite an image with transparency onto a white background."""
    if image.mode not in {"RGBA", "LA", "PA"} and "transparency" not in image.info:
        return image.convert("RGB")
    rgba = image.convert("RGBA")
    background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    return Image.alpha_composite(background, rgba).convert("RGB")


def merge_image(main_path: Path, overlay_path: Path, output_path: Path) -> None:
    """Alpha-composite the overlay PNG onto the main image and save as JPEG."""
    with Image.open(main_path) as main_image:
        main_image = ImageOps.exif_transpose(main_image)
        base = _flatten_on_white(main_image)

    with Image.open(overlay_path) as overlay_image:
        overlay = overlay_image.convert("RGBA")
        if overlay.size != base.size:
            overlay = overlay.resize(base.size, Image.Resampling.LANCZOS)

    merged = base.convert("RGBA")
    merged.alpha_composite(overlay)

    tmp_path = output_path.with_name(f"{output_path.stem}.part{output_path.suffix}")
    merged.convert("RGB").save(tmp_path, format="JPEG", quality=95, optimize=True)
    tmp_path.replace(output_path)


def _ffmpeg_executable() -> str:
    try:
        import imageio_ffmpeg
    except ImportError as error:
        raise RuntimeError(
            "video support requires the 'imageio-ffmpeg' package: "
            "run `pip install -r requirements.txt`"
        ) from error

    return imageio_ffmpeg.get_ffmpeg_exe()


def merge_video(main_path: Path, overlay_path: Path, output_path: Path) -> None:
    """Burn the overlay PNG into every frame of the main video."""
    ffmpeg = _ffmpeg_executable()

    tmp_path = output_path.with_name(f"{output_path.stem}.part{output_path.suffix}")
    filter_graph = (
        "[1:v]format=rgba[overlay];"
        "[overlay][0:v]scale2ref=w=iw:h=ih[scaled][base];"
        "[base][scaled]overlay=0:0:format=auto[vout]"
    )
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(main_path),
        "-i",
        str(overlay_path),
        "-filter_complex",
        filter_graph,
        "-map",
        "[vout]",
        "-map",
        "0:a?",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(tmp_path),
    ]

    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)
    except OSError as error:
        raise RuntimeError(f"could not run ffmpeg: {error}") from error

    if result.returncode != 0:
        tmp_path.unlink(missing_ok=True)
        details = (result.stderr or result.stdout).strip().splitlines()
        raise RuntimeError("ffmpeg failed" + (f": {details[-1]}" if details else ""))

    tmp_path.replace(output_path)


def output_path_for(pair: Pair, output_dir: Path, used: set[str]) -> Path:
    """Choose a collision-free output path for a pair."""
    extension = ".mp4" if pair.is_video else ".jpg"
    name = pair.key + extension
    candidate = output_dir / name

    if name.lower() in used:
        parent = pair.main.parent.name
        name = f"{pair.key}-{parent}{extension}"
        candidate = output_dir / name
        counter = 2
        while name.lower() in used:
            name = f"{pair.key}-{parent}-{counter}{extension}"
            candidate = output_dir / name
            counter += 1

    used.add(name.lower())
    return candidate


def iter_pair_directories(input_dir: Path) -> Iterable[Path]:
    for entry in sorted(input_dir.iterdir()):
        if entry.is_dir() and not entry.name.startswith("."):
            yield entry


def main(argv: list[str] | None = None) -> int:
    project_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description=(
            "Merge each folder's '-overlay.png' onto its '-main' image "
            "or video and write the result to the outputs directory."
        )
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=project_dir / "downloads",
        help="folder containing the per-post subdirectories (default: ./downloads)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=project_dir / "outputs",
        help="folder to write merged media into (default: ./outputs)",
    )
    args = parser.parse_args(argv)

    input_dir: Path = args.input
    output_dir: Path = args.output

    if not input_dir.is_dir():
        parser.error(f"input directory does not exist: {input_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)

    used_names: set[str] = set()
    processed = 0
    failed = 0

    for directory in iter_pair_directories(input_dir):
        pairs, warnings = find_pairs(directory)
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)

        if not pairs:
            print(f"skip {directory.name}: no matching pairs")
            continue

        for pair in pairs:
            destination = output_path_for(pair, output_dir, used_names)
            kind = "video" if pair.is_video else "image"
            print(f"merging {kind} {directory.name}/{pair.key} ...", end=" ")

            try:
                if pair.is_video:
                    merge_video(pair.main, pair.overlay, destination)
                else:
                    merge_image(pair.main, pair.overlay, destination)
            except Exception as error:  # noqa: BLE001 - report and continue
                failed += 1
                print("FAILED")
                print(f"  {error}", file=sys.stderr)
            else:
                processed += 1
                print(f"-> {destination.relative_to(output_dir.parent)}")

    print(f"\ndone: {processed} merged, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
