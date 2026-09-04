#!/usr/bin/env python3
import sys

# Importing the human layer patches the base finalizer with Persian-normalized
# titles, optional priority filtering, and specialized neutral metadata for
# hardware/spray products. The chunk wrapper then only splits the target list.
import k21_image_metadata_finalizer_human  # noqa: F401
import k21_image_metadata_finalizer as finalizer


def main():
    if len(sys.argv) < 5:
        raise SystemExit('usage: k21_image_metadata_finalizer_chunk.py chunk_index chunk_count out.json summary1.json [summary2.json ...]')
    chunk_index = int(sys.argv[1])
    chunk_count = int(sys.argv[2])
    out = sys.argv[3]
    summaries = sys.argv[4:]
    if chunk_count < 1 or chunk_index < 0 or chunk_index >= chunk_count:
        raise SystemExit('invalid chunk coordinates')

    original_load_targets = finalizer.load_targets

    def load_chunk(paths):
        targets = original_load_targets(paths)
        selected = [item for pos, item in enumerate(targets) if pos % chunk_count == chunk_index]
        if not selected:
            raise RuntimeError(f'empty image-finalizer chunk {chunk_index}/{chunk_count}')
        return selected

    finalizer.load_targets = load_chunk
    sys.argv = [sys.argv[0], out] + summaries
    finalizer.main()


if __name__ == '__main__':
    main()
