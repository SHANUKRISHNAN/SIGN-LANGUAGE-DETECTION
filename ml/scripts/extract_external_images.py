from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import cv2
import mediapipe as mp

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from sign_recognition.features.normalization import (  # noqa: E402
    FEATURE_COUNT,
    FEATURE_NAMES,
    build_landmark_feature_vector,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

METADATA_COLUMNS = [
    "sample_id", "language", "label", "signer_id", "session_id",
    "captured_at", "camera_width", "camera_height",
]
EXTRA_COLUMNS = [
    "left_present", "right_present",
    "left_handedness_confidence", "right_handedness_confidence",
    "inter_wrist_distance",
]
# Interleaved names from the actual Stage 5 implementation.
COORDINATE_COLUMNS = list(FEATURE_NAMES[:126])
CSV_COLUMNS = METADATA_COLUMNS + EXTRA_COLUMNS + COORDINATE_COLUMNS


def mediapipe_hands_to_stage5(result):
    hands = []
    if not result.multi_hand_landmarks:
        return hands

    handedness_groups = result.multi_handedness or []
    for index, hand_landmarks in enumerate(result.multi_hand_landmarks):
        category = "Unknown"
        score = 0.0

        if index < len(handedness_groups) and handedness_groups[index].classification:
            classification = handedness_groups[index].classification[0]
            category = classification.label
            score = float(classification.score)

        points = [
            {"x": float(point.x), "y": float(point.y), "z": float(point.z)}
            for point in hand_landmarks.landmark
        ]
        hands.append({
            "landmarks": points,
            "handedness": category,
            "handednessScore": score,
        })
    return hands


def iter_images(input_root: Path):
    for label_dir in sorted(p for p in input_root.iterdir() if p.is_dir()):
        label = label_dir.name.strip()
        for image_path in sorted(label_dir.rglob("*")):
            if image_path.is_file() and image_path.suffix.lower() in IMAGE_EXTENSIONS:
                yield label, image_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract Stage 5 131-feature vectors from class-folder images."
    )
    parser.add_argument("--language", choices=["asl", "isl"], required=True)
    parser.add_argument("--input", type=Path, required=True,
                        help="Folder whose immediate child folders are class labels.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-per-class", type=int, default=0,
                        help="0 means all images. Use a small number for a pilot.")
    parser.add_argument("--min-detection-confidence", type=float, default=0.5)
    args = parser.parse_args()

    if not args.input.is_dir():
        print(f"Input folder does not exist: {args.input}")
        return 2
    if args.max_per_class < 0:
        parser.error("--max-per-class must be zero or a positive integer.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    class_counts: dict[str, int] = {}
    skipped = 0
    written = 0

    hands_api = mp.solutions.hands
    with hands_api.Hands(
        static_image_mode=True,
        max_num_hands=2,
        model_complexity=1,
        min_detection_confidence=args.min_detection_confidence,
    ) as detector, args.output.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()

        for label, image_path in iter_images(args.input):
            if args.max_per_class and class_counts.get(label, 0) >= args.max_per_class:
                continue

            image = cv2.imread(str(image_path))
            if image is None:
                skipped += 1
                continue

            height, width = image.shape[:2]
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            result = detector.process(rgb)
            hands = mediapipe_hands_to_stage5(result)
            vector = build_landmark_feature_vector(
                hands, width, height, input_image_mirrored=False
            )

            if not vector.get("is_valid"):
                skipped += 1
                continue

            features = vector["features"]
            if len(features) != FEATURE_COUNT:
                skipped += 1
                continue

            # External image datasets generally do not provide a reliable
            # signer identity. Use a source-specific pseudo-signer, not a
            # fabricated human identity. See the split warning below.
            source_signer = f"external_{args.language}_{image_path.parent.name}"
            sample_id = f"{args.language}_{written:08d}"

            row = {
                "sample_id": sample_id,
                "language": args.language,
                "label": label,
                "signer_id": source_signer,
                "session_id": f"external_{image_path.parent.name}",
                "captured_at": "",
                "camera_width": width,
                "camera_height": height,
            }
            for index, name in enumerate(EXTRA_COLUMNS, start=126):
                row[name] = features[index]
            for index, name in enumerate(COORDINATE_COLUMNS):
                row[name] = features[index]

            writer.writerow(row)
            written += 1
            class_counts[label] = class_counts.get(label, 0) + 1

    print(f"Saved: {args.output}")
    print(f"Valid images converted: {written}")
    print(f"Images skipped (no hand / unreadable / invalid): {skipped}")
    print("Samples per class:")
    for label, count in sorted(class_counts.items()):
        print(f"  {label}: {count}")

    if written == 0:
        print("No valid hand samples were extracted.")
        return 1

    print(
        "\nWARNING: This external image conversion assigns a source-folder "
        "pseudo-signer because signer IDs are usually unavailable. "
        "It does not create a true signer-independent test set."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())