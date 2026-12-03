export const FEATURE_COUNT = 131;

// Names must match Stage 5's exact feature ordering.
export const COORDINATE_FEATURE_NAMES = [
  ...Array.from({ length: 21 }, (_, i) => `left_${i}_x`),
  ...Array.from({ length: 21 }, (_, i) => `left_${i}_y`),
  ...Array.from({ length: 21 }, (_, i) => `left_${i}_z`),
  ...Array.from({ length: 21 }, (_, i) => `right_${i}_x`),
  ...Array.from({ length: 21 }, (_, i) => `right_${i}_y`),
  ...Array.from({ length: 21 }, (_, i) => `right_${i}_z`),
];

export const EXTRA_FEATURE_NAMES = [
  "left_present",
  "right_present",
  "left_handedness_confidence",
  "right_handedness_confidence",
  "inter_wrist_distance",
];

export const FEATURE_NAMES = [
  ...COORDINATE_FEATURE_NAMES,
  ...EXTRA_FEATURE_NAMES,
];

export function extractFeatureArray(result) {
  if (Array.isArray(result)) return result;
  if (result && Array.isArray(result.features)) return result.features;
  return null;
}

export function validateFeatureVector(result) {
  const features = extractFeatureArray(result);
  const errors = [];

  if (!features) {
    return {
      valid: false,
      errors: ["Stage 5 normalizer did not return a feature array."],
      features: null,
    };
  }

  if (features.length !== FEATURE_COUNT) {
    errors.push(`Expected ${FEATURE_COUNT} features; received ${features.length}.`);
  }

  if (!features.every((v) => typeof v === "number" && Number.isFinite(v))) {
    errors.push("All features must be finite JavaScript numbers.");
  }

  if (errors.length) return { valid: false, errors, features };

  if (![0, 1].includes(features[126])) {
    errors.push("left_present (feature 127) must be 0 or 1.");
  }
  if (![0, 1].includes(features[127])) {
    errors.push("right_present (feature 128) must be 0 or 1.");
  }

  for (const index of [128, 129]) {
    if (features[index] < 0 || features[index] > 1) {
      errors.push(`Feature ${index + 1} confidence must be between 0 and 1.`);
    }
  }

  if (features[130] < 0) {
    errors.push("Inter-wrist distance cannot be negative.");
  }

  if (features[126] === 0 && features[127] === 0) {
    errors.push("No hand detected. Move a hand into the camera view.");
  }

  return { valid: errors.length === 0, errors, features };
}

export function validateCollectionMetadata({ language, label, signerId, sessionId }) {
  const errors = [];

  if (!["asl", "isl"].includes(language)) errors.push("Choose ASL or ISL.");
  if (!label || !/^[a-z0-9][a-z0-9_-]*$/i.test(label)) {
    errors.push("Choose a valid sign label.");
  }
  if (!signerId?.trim()) errors.push("Enter a pseudonymous signer ID.");
  if (!sessionId?.trim()) errors.push("A session ID is required.");

  return { valid: errors.length === 0, errors };
}