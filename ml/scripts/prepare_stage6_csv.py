from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from sign_recognition.data.dataset import prepare_language_csvs  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Combine Stage 6 exports into a canonical Stage 7 CSV."
    )
    parser.add_argument("--language", choices=["asl", "isl"], required=True)
    parser.add_argument("--input", type=Path, required=True,
                        help="Folder containing Stage 6 CSV exports.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    try:
        frame = prepare_language_csvs(args.input, args.output, args.language)
    except Exception as exc:
        print(f"PREPARATION FAILED: {exc}")
        return 1

    print(f"Prepared {len(frame)} samples for {args.language.upper()}.")
    print(f"Labels: {frame['label'].nunique()}")
    print(f"Signers: {frame['signer_id'].nunique()}")
    print(f"Saved: {args.output}")
    print(frame.groupby("label").size().to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())