# Merging Snapchat media

`merge_media.py` combines each Snapchat post's overlay with its underlying photo or video.
Every subfolder under `downloads/` is expected to contain a `-main` file and a matching `-overlay.png`.
The script pastes the transparent PNG on top of the main media and writes the result to `outputs/`.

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

The script is safe to rerun.
Existing output files with the same names are replaced.

## Input layout

Each subfolder is processed independently:

```text
downloads/
  0a290e3f-.../
    4be17afb-...-main.mp4
    4be17afb-...-overlay.png
  0a49a200-.../
    28124B42-...-main.jpg
    28124B42-...-overlay.png
```

Supported main formats are `.jpg`, `.jpeg`, `.png`, `.webp`, `.mp4`, `.mov`, and `.m4v`.
Overlays must be `.png` files whose names end in `-overlay.png`.

Files are paired by the part of the name before `-main` and `-overlay`.
For example, `hello-main.jpg` pairs with `hello-overlay.png`.

## Output

Results are written flat into `outputs/`.

- Names drop the `-main` suffix, for example `4be17afb-...-main.mp4` becomes `4be17afb-....mp4`.
- If two folders would produce the same filename, the folder name is appended to later outputs.
- Photos are saved as JPEG at quality 95.
- Videos keep their original resolution and frame rate, are encoded as H.264 with AAC audio, and include the overlay in every frame.

## How the merge works

### Images

1. The main image is loaded and its EXIF orientation is applied.
2. Transparent areas of the main image are flattened onto white.
3. The overlay is resized to the main image dimensions with Lanczos resampling.
4. The overlay is alpha-composited over the main image.

### Videos

1. The overlay is scaled to match the decoded video dimensions.
2. The scaled overlay is composited over every video frame with FFmpeg.
3. The video is re-encoded to H.264 and the audio to AAC for broad compatibility.

## Options

| Option     | Default     | Description                                |
| ---------- | ----------- | ------------------------------------------ |
| `--input`  | `downloads` | Folder containing the per-post subfolders. |
| `--output` | `outputs`   | Folder that receives the merged files.     |

## Warnings and failures

The script prints a warning when a main file has no overlay or an overlay has no main file.
It skips folders without any valid pairs and continues after a failed file.
The exit code is `1` when at least one merge fails, which makes the script suitable for automation.
