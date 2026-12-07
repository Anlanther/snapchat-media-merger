# Snapchat Media Merger

Combines the transparent overlay PNG from each Snapchat post with its underlying photo or video.
It is intended for downloading Snapchat exports and producing clean, date-named media files in `outputs/`.

## Documentation

Project documentation lives in [`docs/`](./docs/).
See the [documentation index](./docs/index.md) for every document and a one-line summary of each.

## Run

Requires Python 3.10 or newer and [uv](https://docs.astral.sh/uv/).
No system FFmpeg install is needed because video support uses the binary bundled with `imageio-ffmpeg`.

Put the flat Snapchat export files in `downloads/`, then install and run:

```sh
uv sync
uv run python merge_media.py
```

Merged files are written to `outputs/`, named after the post date as `YYYY-MM-DD.jpg` or `YYYY-MM-DD.mp4` with `-1`, `-2`, and so on for later posts on the same day.
Posts without an overlay are copied through unchanged; add `--pairs-only` to skip them.

See [`docs/merge_media.md`](./docs/merge_media.md) for the full file naming rules, options, and merge behavior.
