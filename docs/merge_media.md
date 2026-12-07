# Merging Snapchat media

`merge_media.py` combines each Snapchat post's overlay with its underlying photo or video.
The `downloads/` folder is a flat collection of files named `YYYY-MM-DD_<id>-main.<ext>` and `YYYY-MM-DD_<id>-overlay.png`.
The script pastes the transparent PNG on top of the main media and writes date-named results to `outputs/`.

## Requirements

- Python 3.10 or newer.
- [uv](https://docs.astral.sh/uv/) for dependency management.
- No system FFmpeg install is required because video support uses the bundled binary from `imageio-ffmpeg`.

## Install

Install the dependencies declared in `pyproject.toml`:

```sh
uv sync
```

## Usage

Run the script from the project root:

```sh
uv run python merge_media.py
```

Use explicit folders when the defaults do not fit:

```sh
uv run python merge_media.py --input downloads --output outputs
```

Only output files that have an overlay:

```sh
uv run python merge_media.py --pairs-only
```

The script is safe to rerun.
Existing output files with the same names are replaced.

## Input layout

All files live directly in the input folder:

```text
downloads/
  2016-08-17_8b65a1b1-f2a0-450c-a573-a6354f74c15e-main.mp4
  2016-08-17_8b65a1b1-f2a0-450c-a573-a6354f74c15e-overlay.png
  2016-09-01_63a5c3b4-828d-4d4a-b4d0-3ce47098feec-main.jpg
  2016-09-01_63a5c3b4-828d-4d4a-b4d0-3ce47098feec-overlay.png
```

Supported main formats are `.jpg`, `.jpeg`, `.png`, `.webp`, `.mp4`, `.mov`, and `.m4v`.
Overlays must be `.png` files whose names end in `-overlay.png`.

Both kinds of file must start with a `YYYY-MM-DD_` date prefix, so the part before `-main` or `-overlay` looks like `2016-09-01_63a5c3b4`.
Files that do not follow this pattern are ignored with a warning, which keeps unrelated exports and sidecar files out of the output.
Files and folders whose names start with `.` are skipped silently.
The input folder is read flat, so any subfolders are ignored.

Files are paired when the part before `-main` and `-overlay` matches.
For example, `2016-09-01_63a5c3b4-main.jpg` pairs with `2016-09-01_63a5c3b4-overlay.png`.
Matching ignores case.

Main files without an overlay are copied through unchanged by default.
Use `--pairs-only` to skip them.
Overlays without a main file are always skipped with a warning.

## Output naming

Each result is named after the date from its source filename, for example `2016-09-01.jpg`.
When several files share the same date, the first keeps the plain date and later files get `-1`, `-2`, and so on:

```text
2016-09-01.jpg
2016-09-01-1.jpg
2016-09-01-2.mp4
```

The counter is shared across extensions, so every item for a date gets a unique name.
Ordering is deterministic and sorted by date, then by the `YYYY-MM-DD_<id>` key.

## How the merge works

### Images

1. The main image is loaded and its EXIF orientation is applied.
2. Transparent areas of the main image are flattened onto white.
3. The overlay is resized to the main image dimensions with Lanczos resampling.
4. The overlay is alpha-composited over the main image.
5. The result is saved as JPEG at quality 95.

### Videos

1. The overlay is scaled to match the decoded video dimensions.
2. The scaled overlay is composited over every video frame with FFmpeg.
3. The video is re-encoded to H.264 and the audio to AAC for broad compatibility.

### Unpaired files

Main files without an overlay are copied byte-for-byte into `outputs/` with their original extension, lowercased.
Paired images are saved as JPEG and paired videos are saved as MP4.

## Options

| Option         | Default     | Description                                          |
| -------------- | ----------- | ---------------------------------------------------- |
| `--input`      | `downloads` | Folder containing the flat export files.             |
| `--output`     | `outputs`   | Folder that receives the merged files.               |
| `--pairs-only` | off         | Skip main files that do not have a matching overlay. |

## Warnings and failures

The script warns about unsupported file types, unrecognised filenames, duplicate IDs, and overlays without a main file.
When duplicate IDs or overlays exist, the last file in sorted order wins and a warning is printed.
It prints one summary line for main files that have no overlay.
Results are written to a temporary `.part` file and renamed into place, so a partially written file never appears under its final name.
It continues after a failed file.
The exit code is `1` when at least one merge or copy fails, which makes the script suitable for automation.
