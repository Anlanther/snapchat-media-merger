# Snapchat Media Merger

Combines the transparent overlay PNG from each Snapchat post with its underlying photo or video.
It is intended for downloading Snapchat exports and producing clean, shareable media files.

## Documentation

Project documentation lives in [`docs/`](./docs/).
See the [documentation index](./docs/INDEX.md) for every document and a one-line summary of each.

## Run

Requires Python 3.10 or newer and [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run python merge_media.py
```

Merged files are written to `outputs/`.
