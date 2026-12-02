# ml/src/sign_recognition/features/normalization.py

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

FEATURE_COUNT = 131
MAX_ABS_FEATURE = 8.0
PALM_MCP_INDICES = (5, 9, 13, 17)
LANDMARK_COUNT = 21
COORDINATES = ("x", "y", "z")
EPSILON = 1e-8


def _create_feature_names() -> list[str]:
    names: list[str] = []

    for hand_side in ("left", "right"):
        for landmark_index in range(LANDMARK_COUNT):
            landmark_id = f"{landmark_index:02d}"
            for coordinate in COORDINATES:
                names.append(
                    f"{hand_side}_landmark_{landmark_id}_{coordinate}"
                )

    names.extend(
        [
            "left_hand_present",
            "right_hand_present",
            "left_handedness_score",
            "right_handedness_score",
            "inter_wrist_distance",
        ]
    )
    return names


FEATURE_NAMES = tuple(_create_feature_names())


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return min(maximum, max(minimum, value))


def _canonical_side(label: Any, input_image_mirrored: bool) -> str | None:
    normalized = str(label or "").strip().lower()

    if normalized not in {"left", "right"}:
        return None

    if not input_image_mirrored:
        return normalized

    return "right" if normalized == "left" else "left"


def _valid_hand(hand: Any) -> bool:
    if not isinstance(hand, Mapping):
        return False

    landmarks = hand.get("landmarks")
    if not isinstance(landmarks, Sequence) or isinstance(landmarks, (str, bytes)):
        return False
    if len(landmarks) != LANDMARK_COUNT:
        return False

    for point in landmarks:
        if not isinstance(point, Mapping):
            return False
        if not all(_is_number(point.get(axis)) for axis in ("x", "y", "z")):
            return False

    return True


def _point_in_pixels(
    point: Mapping[str, Any], image_width: float, image_height: float
) -> tuple[float, float, float]:
    return (
        float(point["x"]) * image_width,
        float(point["y"]) * image_height,
        float(point["z"]) * image_width,
    )


def _distance_3d(
    first: tuple[float, float, float],
    second: tuple[float, float, float],
) -> float:
    return math.sqrt(
        (first[0] - second[0]) ** 2
        + (first[1] - second[1]) ** 2
        + (first[2] - second[2]) ** 2
    )


def _handedness_score(hand: Mapping[str, Any]) -> float:
    score = hand.get("handednessScore")
    if not _is_number(score):
        return 0.0
    return _clamp(float(score), 0.0, 1.0)


def _assign_hands_to_slots(
    hands: Sequence[Mapping[str, Any]], input_image_mirrored: bool
) -> tuple[dict[str, dict[str, Any] | None], list[str]]:
    slots: dict[str, dict[str, Any] | None] = {"left": None, "right": None}
    warnings: list[str] = []
    fallback_hands: list[Mapping[str, Any]] = []

    for hand in list(hands)[:2]:
        if not _valid_hand(hand):
            warnings.append(
                "A detected hand did not contain 21 finite landmarks and was ignored."
            )
            continue

        side = _canonical_side(hand.get("handedness"), input_image_mirrored)

        if side is not None and slots[side] is None:
            slots[side] = {
                "hand": hand,
                "handedness_score": _handedness_score(hand),
            }
        else:
            fallback_hands.append(hand)

    for hand in fallback_hands:
        empty_side = "left" if slots["left"] is None else (
            "right" if slots["right"] is None else None
        )
        if empty_side is None:
            break

        slots[empty_side] = {
            "hand": hand,
            "handedness_score": 0.0,
        }
        warnings.append(
            "Handedness was unknown or duplicated; a fallback hand slot was used."
        )

    return slots, warnings


def _get_palm_scale(
    slots: Mapping[str, dict[str, Any] | None],
    image_width: float,
    image_height: float,
) -> float | None:
    distances: list[float] = []

    for side in ("left", "right"):
        slot = slots[side]
        if slot is None:
            continue

        landmarks = slot["hand"]["landmarks"]
        wrist = _point_in_pixels(landmarks[0], image_width, image_height)

        for mcp_index in PALM_MCP_INDICES:
            mcp = _point_in_pixels(
                landmarks[mcp_index], image_width, image_height
            )
            distance = _distance_3d(wrist, mcp)
            if math.isfinite(distance) and distance > EPSILON:
                distances.append(distance)

    if not distances:
        return None

    mean_distance = sum(distances) / len(distances)
    return mean_distance if mean_distance > EPSILON else None


def _get_shared_wrist_origin(
    slots: Mapping[str, dict[str, Any] | None],
    image_width: float,
    image_height: float,
) -> tuple[float, float] | None:
    wrists: list[tuple[float, float, float]] = []

    for side in ("left", "right"):
        slot = slots[side]
        if slot is None:
            continue
        wrist = _point_in_pixels(
            slot["hand"]["landmarks"][0], image_width, image_height
        )
        wrists.append(wrist)

    if not wrists:
        return None

    return (
        sum(wrist[0] for wrist in wrists) / len(wrists),
        sum(wrist[1] for wrist in wrists) / len(wrists),
    )


def _append_hand_coordinates(
    features: list[float],
    slot: dict[str, Any] | None,
    origin: tuple[float, float],
    scale: float,
    image_width: float,
    image_height: float,
) -> None:
    if slot is None:
        features.extend([0.0] * (LANDMARK_COUNT * 3))
        return

    for landmark in slot["hand"]["landmarks"]:
        x, y, z = _point_in_pixels(landmark, image_width, image_height)
        features.extend(
            [
                _clamp((x - origin[0]) / scale, -MAX_ABS_FEATURE, MAX_ABS_FEATURE),
                _clamp((y - origin[1]) / scale, -MAX_ABS_FEATURE, MAX_ABS_FEATURE),
                _clamp(z / scale, -MAX_ABS_FEATURE, MAX_ABS_FEATURE),
            ]
        )


def _invalid_result(reason: str, warnings: list[str] | None = None) -> dict[str, Any]:
    return {
        "features": [0.0] * FEATURE_COUNT,
        "feature_names": FEATURE_NAMES,
        "feature_count": FEATURE_COUNT,
        "hand_count": 0,
        "is_valid": False,
        "reason": reason,
        "warnings": warnings or [],
        "scale": None,
    }


def build_landmark_feature_vector(
    hands: Sequence[Mapping[str, Any]] | None,
    image_width: float,
    image_height: float,
    *,
    input_image_mirrored: bool = False,
) -> dict[str, Any]:
    """Build the project's fixed 131-feature vector from MediaPipe hands.

    A hand object must contain `landmarks` (21 dictionaries with x/y/z),
    `handedness` (Left/Right/Unknown), and optionally `handednessScore`.
    The returned result uses snake_case keys to follow Python conventions.
    """

    if not _is_number(image_width) or float(image_width) <= 0:
        return _invalid_result("Video image width is not available.")
    if not _is_number(image_height) or float(image_height) <= 0:
        return _invalid_result("Video image height is not available.")
    if not isinstance(hands, Sequence) or isinstance(hands, (str, bytes)) or len(hands) == 0:
        return _invalid_result("No hand detected.")

    width = float(image_width)
    height = float(image_height)
    slots, warnings = _assign_hands_to_slots(hands, input_image_mirrored)
    hand_count = int(slots["left"] is not None) + int(slots["right"] is not None)

    if hand_count == 0:
        return _invalid_result("No valid 21-landmark hand was detected.", warnings)

    scale = _get_palm_scale(slots, width, height)
    if scale is None or scale <= EPSILON:
        return _invalid_result("Unable to calculate a reliable palm scale.", warnings)

    origin = _get_shared_wrist_origin(slots, width, height)
    if origin is None:
        return _invalid_result("Unable to calculate the wrist origin.", warnings)

    features: list[float] = []
    _append_hand_coordinates(features, slots["left"], origin, scale, width, height)
    _append_hand_coordinates(features, slots["right"], origin, scale, width, height)

    features.extend(
        [
            float(slots["left"] is not None),
            float(slots["right"] is not None),
            slots["left"]["handedness_score"] if slots["left"] else 0.0,
            slots["right"]["handedness_score"] if slots["right"] else 0.0,
        ]
    )

    inter_wrist_distance = 0.0
    if slots["left"] is not None and slots["right"] is not None:
        left_wrist = _point_in_pixels(
            slots["left"]["hand"]["landmarks"][0], width, height
        )
        right_wrist = _point_in_pixels(
            slots["right"]["hand"]["landmarks"][0], width, height
        )
        inter_wrist_distance = math.hypot(
            left_wrist[0] - right_wrist[0],
            left_wrist[1] - right_wrist[1],
        ) / scale

    features.append(_clamp(inter_wrist_distance, 0.0, MAX_ABS_FEATURE))

    if len(features) != FEATURE_COUNT:
        return _invalid_result(
            f"Internal feature-count error: expected {FEATURE_COUNT}, received {len(features)}.",
            warnings,
        )
    if not all(math.isfinite(value) for value in features):
        return _invalid_result(
            "The generated feature vector contains a non-finite value.", warnings
        )

    return {
        "features": features,
        "feature_names": FEATURE_NAMES,
        "feature_count": len(features),
        "hand_count": hand_count,
        "is_valid": True,
        "reason": "Feature vector generated successfully.",
        "warnings": warnings,
        "scale": scale,
    }