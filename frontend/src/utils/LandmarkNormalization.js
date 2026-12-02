// frontend/src/utils/landmarkNormalization.js

export const FEATURE_COUNT = 131;
export const MAX_ABS_FEATURE = 8;
export const PALM_MCP_INDICES = [5, 9, 13, 17];

const LANDMARK_COUNT = 21;
const COORDINATES = ["x", "y", "z"];
const EPSILON = 1e-8;

function createFeatureNames() {
  const names = [];

  for (const handSide of ["left", "right"]) {
    for (let landmarkIndex = 0; landmarkIndex < LANDMARK_COUNT; landmarkIndex += 1) {
      const id = String(landmarkIndex).padStart(2, "0");

      for (const coordinate of COORDINATES) {
        names.push(`${handSide}_landmark_${id}_${coordinate}`);
      }
    }
  }

  names.push(
    "left_hand_present",
    "right_hand_present",
    "left_handedness_score",
    "right_handedness_score",
    "inter_wrist_distance"
  );

  return names;
}

export const FEATURE_NAMES = Object.freeze(createFeatureNames());

function isFiniteNumber(value) {
  return typeof value === "number" && Number.isFinite(value);
}

function clamp(value, minimum, maximum) {
  return Math.min(maximum, Math.max(minimum, value));
}

function clampFeature(value) {
  return clamp(value, -MAX_ABS_FEATURE, MAX_ABS_FEATURE);
}

function getCanonicalSide(label, inputImageMirrored) {
  const normalized = String(label ?? "").trim().toLowerCase();

  if (normalized !== "left" && normalized !== "right") {
    return null;
  }

  if (!inputImageMirrored) {
    return normalized;
  }

  return normalized === "left" ? "right" : "left";
}

function isValidHand(hand) {
  if (!hand || !Array.isArray(hand.landmarks)) {
    return false;
  }

  if (hand.landmarks.length !== LANDMARK_COUNT) {
    return false;
  }

  return hand.landmarks.every(
    (point) =>
      point &&
      isFiniteNumber(point.x) &&
      isFiniteNumber(point.y) &&
      isFiniteNumber(point.z)
  );
}

function getPointInPixels(point, imageWidth, imageHeight) {
  return {
    x: point.x * imageWidth,
    y: point.y * imageHeight,
    // MediaPipe's image-landmark z uses approximately the x-coordinate scale.
    z: point.z * imageWidth,
  };
}

function distance3D(first, second) {
  const dx = first.x - second.x;
  const dy = first.y - second.y;
  const dz = first.z - second.z;
  return Math.sqrt(dx * dx + dy * dy + dz * dz);
}

function getHandednessScore(hand) {
  if (!isFiniteNumber(hand.handednessScore)) {
    return 0;
  }

  return clamp(hand.handednessScore, 0, 1);
}

function assignHandsToSlots(hands, inputImageMirrored) {
  const slots = {
    left: null,
    right: null,
  };
  const warnings = [];
  const fallbackHands = [];

  for (const hand of hands.slice(0, 2)) {
    if (!isValidHand(hand)) {
      warnings.push("A detected hand did not contain 21 finite landmarks and was ignored.");
      continue;
    }

    const side = getCanonicalSide(hand.handedness, inputImageMirrored);

    if (side && slots[side] === null) {
      slots[side] = {
        hand,
        handednessScore: getHandednessScore(hand),
      };
    } else {
      fallbackHands.push(hand);
    }
  }

  for (const hand of fallbackHands) {
    const emptySide = slots.left === null ? "left" : slots.right === null ? "right" : null;

    if (!emptySide) {
      break;
    }

    slots[emptySide] = {
      hand,
      // The fallback slot may not match the actual side; do not claim confidence.
      handednessScore: 0,
    };
    warnings.push(
      "Handedness was unknown or duplicated; a fallback hand slot was used."
    );
  }

  return { slots, warnings };
}

function getPalmScale(slots, imageWidth, imageHeight) {
  const distances = [];

  for (const side of ["left", "right"]) {
    const slot = slots[side];
    if (!slot) continue;

    const landmarks = slot.hand.landmarks;
    const wrist = getPointInPixels(landmarks[0], imageWidth, imageHeight);

    for (const mcpIndex of PALM_MCP_INDICES) {
      const mcp = getPointInPixels(landmarks[mcpIndex], imageWidth, imageHeight);
      const distance = distance3D(wrist, mcp);

      if (Number.isFinite(distance) && distance > EPSILON) {
        distances.push(distance);
      }
    }
  }

  if (distances.length === 0) {
    return null;
  }

  const meanDistance = distances.reduce((sum, value) => sum + value, 0) / distances.length;
  return meanDistance > EPSILON ? meanDistance : null;
}

function getSharedWristOrigin(slots, imageWidth, imageHeight) {
  const wrists = [];

  for (const side of ["left", "right"]) {
    const slot = slots[side];
    if (!slot) continue;

    wrists.push(
      getPointInPixels(slot.hand.landmarks[0], imageWidth, imageHeight)
    );
  }

  if (wrists.length === 0) {
    return null;
  }

  return {
    x: wrists.reduce((sum, wrist) => sum + wrist.x, 0) / wrists.length,
    y: wrists.reduce((sum, wrist) => sum + wrist.y, 0) / wrists.length,
  };
}

function appendHandCoordinates(features, slot, origin, scale, imageWidth, imageHeight) {
  if (!slot) {
    for (let index = 0; index < LANDMARK_COUNT * 3; index += 1) {
      features.push(0);
    }
    return;
  }

  for (const landmark of slot.hand.landmarks) {
    const point = getPointInPixels(landmark, imageWidth, imageHeight);

    features.push(
      clampFeature((point.x - origin.x) / scale),
      clampFeature((point.y - origin.y) / scale),
      clampFeature(point.z / scale)
    );
  }
}

function createInvalidResult(reason, warnings = []) {
  return {
    features: Array(FEATURE_COUNT).fill(0),
    featureNames: FEATURE_NAMES,
    featureCount: FEATURE_COUNT,
    handCount: 0,
    isValid: false,
    reason,
    warnings,
    scale: null,
  };
}

/**
 * Convert Stage 4 MediaPipe hand detections into the project's 131-feature vector.
 *
 * @param {Array} hands Stage 4 useHandLandmarker().hands value.
 * @param {number} imageWidth HTMLVideoElement.videoWidth.
 * @param {number} imageHeight HTMLVideoElement.videoHeight.
 * @param {{ inputImageMirrored?: boolean }} options Set true only if the actual
 *        pixels passed to MediaPipe were horizontally flipped. A CSS preview
 *        transform does not count as mirrored model input.
 */
export function buildLandmarkFeatureVector(
  hands,
  imageWidth,
  imageHeight,
  options = {}
) {
  if (!Number.isFinite(imageWidth) || imageWidth <= 0) {
    return createInvalidResult("Video image width is not available.");
  }

  if (!Number.isFinite(imageHeight) || imageHeight <= 0) {
    return createInvalidResult("Video image height is not available.");
  }

  if (!Array.isArray(hands) || hands.length === 0) {
    return createInvalidResult("No hand detected.");
  }

  const inputImageMirrored = options.inputImageMirrored === true;
  const { slots, warnings } = assignHandsToSlots(hands, inputImageMirrored);
  const validHandCount = Number(Boolean(slots.left)) + Number(Boolean(slots.right));

  if (validHandCount === 0) {
    return createInvalidResult("No valid 21-landmark hand was detected.", warnings);
  }

  const scale = getPalmScale(slots, imageWidth, imageHeight);
  if (!scale || scale <= EPSILON) {
    return createInvalidResult("Unable to calculate a reliable palm scale.", warnings);
  }

  const origin = getSharedWristOrigin(slots, imageWidth, imageHeight);
  if (!origin) {
    return createInvalidResult("Unable to calculate the wrist origin.", warnings);
  }

  const features = [];

  appendHandCoordinates(features, slots.left, origin, scale, imageWidth, imageHeight);
  appendHandCoordinates(features, slots.right, origin, scale, imageWidth, imageHeight);

  features.push(Number(Boolean(slots.left)));
  features.push(Number(Boolean(slots.right)));
  features.push(slots.left?.handednessScore ?? 0);
  features.push(slots.right?.handednessScore ?? 0);

  let interWristDistance = 0;
  if (slots.left && slots.right) {
    const leftWrist = getPointInPixels(
      slots.left.hand.landmarks[0],
      imageWidth,
      imageHeight
    );
    const rightWrist = getPointInPixels(
      slots.right.hand.landmarks[0],
      imageWidth,
      imageHeight
    );

    interWristDistance =
      Math.hypot(leftWrist.x - rightWrist.x, leftWrist.y - rightWrist.y) / scale;
  }
  features.push(clamp(interWristDistance, 0, MAX_ABS_FEATURE));

  if (features.length !== FEATURE_COUNT) {
    return createInvalidResult(
      `Internal feature-count error: expected ${FEATURE_COUNT}, received ${features.length}.`,
      warnings
    );
  }

  if (!features.every(Number.isFinite)) {
    return createInvalidResult("The generated feature vector contains a non-finite value.", warnings);
  }

  return {
    features,
    featureNames: FEATURE_NAMES,
    featureCount: features.length,
    handCount: validHandCount,
    isValid: true,
    reason: "Feature vector generated successfully.",
    warnings,
    scale,
  };
}