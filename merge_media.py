#!/usr/bin/env python3
"""Merge Snapchat `-overlay.png` files onto their matching `-main` photos/videos.

The input folder contains files named:

    YYYY-MM-DD_<id>-main.jpg   (or .jpeg/.png/.webp/.mp4/.mov/.m4v)
    YYYY-MM-DD_<id>-overlay.png

Files are paired when the part before `-main` and `-overlay` is identical.
The PNG is alpha-composited on top of the main image, or burned into the main
video, and the result is written to the output folder.

Outputs are named after the date only, for example `2016-09-01.jpg`.
Additional files for the same date get `-1`, `-2`, and so on:
`2016-09-01-1.jpg`, `2016-09-01-2.mp4`.

Main files without an overlay are copied through unchanged by default.
Use `--pairs-only` to output only files that have an overlay.

Usage:
    python merge_media.py
    python merge_media.py --input downloads --output outputs
    python merge_media.py --pairs-only
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v"}
SUPPORTED_EXTENSIONS = IMAGE_EXTENSIONS | VIDEO_EXTENSIONS

MAIN_SUFFIX = "-main"
OVERLAY_SUFFIX = "-overlay"
DATE_PATTERN = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})_.+$")


@dataclass(frozen=True)
class Media:
    key: str
    date: str
    main: Path
    overlay: Path | None

    @property
    def is_video(self) -> bool:
        return self.main.suffix.lower() in VIDEO_EXTENSIONS


def _parse_key(stem: str, suffix: str) -> tuple[str, str] | None:
    """Return the pair key and date for a matching filename stem."""
    if not stem.lower().endswith(suffix):
        return None

    key = stem[: -len(suffix)]
    match = DATE_PATTERN.match(key)
    if match is None:
        return None
    return key, match.group("date")


def find_media(input_dir: Path) -> tuple[list[Media], list[str]]:
    """Return all media in `input_dir` plus any warnings."""
    warnings: list[str] = []
    mains: dict[str, tuple[str, str, Path]] = {}
    overlays: dict[str, Path] = {}

    for path in sorted(input_dir.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue

        suffix = path.suffix.lower()
        if suffix == ".png" and path.stem.lower().endswith(OVERLAY_SUFFIX):
            parsed = _parse_key(path.stem, OVERLAY_SUFFIX)
            if parsed is None:
                warnings.append(f"ignoring unrecognised overlay name: {path.name}")
                continue
            key, _ = parsed
            lookup = key.casefold()
            if lookup in overlays:
                warnings.append(f"multiple overlays for '{key}', using {path.name}")
            overlays[lookup] = path
            continue

        if suffix not in SUPPORTED_EXTENSIONS:
            warnings.append(f"ignoring unsupported file: {path.name}")
            continue

        parsed = _parse_key(path.stem, MAIN_SUFFIX)
        if parsed is None:
            warnings.append(f"ignoring unrecognised main name: {path.name}")
            continue

        key, date = parsed
        lookup = key.casefold()
        if lookup in mains:
            warnings.append(f"multiple main files for '{key}', using {path.name}")
        mains[lookup] = (key, date, path)

    media: list[Media] = []
    for lookup in sorted(mains):
        key, date, main_path = mains[lookup]
        media.append(
            Media(
                key=key,
                date=date,
                main=main_path,
                overlay=overlays.get(lookup),
            )
        )

    for lookup in sorted(set(overlays) - set(mains)):
        warnings.append(f"no main file found for {overlays[lookup].name}")

    media.sort(key=lambda item: (item.date, item.key.casefold()))
    return media, warnings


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
            "video support requires the 'imageio-ffmpeg' package: run `uv sync`"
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


def copy_media(main_path: Path, output_path: Path) -> None:
    """Copy a main file without an overlay, preserving its bytes."""
    shutil.copy2(main_path, output_path)


def output_extension(media: Media) -> str:
    """Choose the output extension for a media item."""
    if media.overlay is None:
        return media.main.suffix.lower()
    return ".mp4" if media.is_video else ".jpg"


def next_output_path(
    media: Media, output_dir: Path, date_counts: dict[str, int]
) -> Path:
    """Choose a date-based, collision-free output path for a media item."""
    index = date_counts.get(media.date, 0)
    date_counts[media.date] = index + 1

    suffix = "" if index == 0 else f"-{index}"
    name = f"{media.date}{suffix}{output_extension(media)}"
    return output_dir / name


def main(argv: list[str] | None = None) -> int:
    project_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description=(
            "Merge each '-overlay.png' onto its matching '-main' image "
            "or video and write date-named results to the outputs directory."
        )
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=project_dir / "downloads",
        help="folder containing the flat export files (default: ./downloads)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=project_dir / "outputs",
        help="folder to write merged media into (default: ./outputs)",
    )
    parser.add_argument(
        "--pairs-only",
        action="store_true",
        help="skip main files that do not have a matching overlay",
    )
    args = parser.parse_args(argv)

    input_dir: Path = args.input
    output_dir: Path = args.output

    if not input_dir.is_dir():
        parser.error(f"input directory does not exist: {input_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)

    media, warnings = find_media(input_dir)
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)

    unpaired = sum(1 for item in media if item.overlay is None)
    if unpaired:
        action = "skipping" if args.pairs_only else "copying unchanged"
        print(f"note: {unpaired} main files have no overlay; {action}")

    merged = 0
    copied = 0
    skipped = 0
    failed = 0
    date_counts: dict[str, int] = {}

    for item in media:
        if item.overlay is None:
            if args.pairs_only:
                skipped += 1
                continue

            destination = next_output_path(item, output_dir, date_counts)
            print(f"copying {item.key} ...", end=" ")
            try:
                copy_media(item.main, destination)
            except Exception as error:  # noqa: BLE001 - report and continue
                failed += 1
                print("FAILED")
                print(f"  {error}", file=sys.stderr)
            else:
                copied += 1
                print(f"-> {destination.name}")
            continue

        destination = next_output_path(item, output_dir, date_counts)
        kind = "video" if item.is_video else "image"
        print(f"merging {kind} {item.key} ...", end=" ")
        try:
            if item.is_video:
                merge_video(item.main, item.overlay, destination)
            else:
                merge_image(item.main, item.overlay, destination)
        except Exception as error:  # noqa: BLE001 - report and continue
            failed += 1
            print("FAILED")
            print(f"  {error}", file=sys.stderr)
        else:
            merged += 1
            print(f"-> {destination.name}")

    print(
        f"\ndone: {merged} merged, {copied} copied, {skipped} skipped, {failed} failed"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
