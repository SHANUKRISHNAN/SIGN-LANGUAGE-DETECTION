import { useEffect, useRef, useState } from "react";
import { FilesetResolver, HandLandmarker } from "@mediapipe/tasks-vision";

const MEDIAPIPE_WASM_URL =
  "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.2.3/wasm";

const HAND_LANDMARKER_MODEL_URL =
  `${import.meta.env.BASE_URL}mediapipe/hand_landmarker.task`;

// Do not run inference for every display refresh. This limits inference to
// approximately 15 frames per second on the main thread.
const MIN_INFERENCE_INTERVAL_MS = 66;

function getHandednessCategory(result, handIndex) {
  // Support both field spellings found in MediaPipe Web result examples.
  const handednessGroups = result.handednesses ?? result.handedness ?? [];
  const firstCategory = handednessGroups[handIndex]?.[0];

  return {
    label:
      firstCategory?.categoryName ??
      firstCategory?.displayName ??
      "Unknown",
    score:
      typeof firstCategory?.score === "number"
        ? firstCategory.score
        : null,
  };
}

export function useHandLandmarker(videoRef, enabled) {
  const [hands, setHands] = useState([]);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const landmarkerRef = useRef(null);
  const animationFrameRef = useRef(null);

  useEffect(() => {
    if (!enabled) {
      setHands([]);
      setError("");
      setStatus("idle");
      return undefined;
    }

    let cancelled = false;
    let localLandmarker = null;
    let lastVideoTime = -1;
    let lastInferenceTime = 0;

    const createLandmarker = async () => {
      const vision = await FilesetResolver.forVisionTasks(MEDIAPIPE_WASM_URL);

      const commonOptions = {
        runningMode: "VIDEO",
        numHands: 2,
        minHandDetectionConfidence: 0.55,
        minHandPresenceConfidence: 0.55,
        minTrackingConfidence: 0.5,
      };

      // Prefer GPU. If browser/device GPU initialisation fails, retry on CPU.
      try {
        return await HandLandmarker.createFromOptions(vision, {
          ...commonOptions,
          baseOptions: {
            modelAssetPath: HAND_LANDMARKER_MODEL_URL,
            delegate: "GPU",
          },
        });
      } catch (gpuError) {
        console.warn(
          "MediaPipe GPU initialisation failed; retrying with CPU.",
          gpuError
        );

        return HandLandmarker.createFromOptions(vision, {
          ...commonOptions,
          baseOptions: {
            modelAssetPath: HAND_LANDMARKER_MODEL_URL,
            delegate: "CPU",
          },
        });
      }
    };

    const processVideoFrame = () => {
      if (cancelled) {
        return;
      }

      const videoElement = videoRef?.current;

      if (
        videoElement &&
        videoElement.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA &&
        videoElement.videoWidth > 0 &&
        videoElement.videoHeight > 0 &&
        localLandmarker
      ) {
        const now = performance.now();
        const hasNewVideoFrame = videoElement.currentTime !== lastVideoTime;
        const intervalPassed =
          now - lastInferenceTime >= MIN_INFERENCE_INTERVAL_MS;

        if (hasNewVideoFrame && intervalPassed) {
          lastVideoTime = videoElement.currentTime;
          lastInferenceTime = now;

          try {
            const result = localLandmarker.detectForVideo(videoElement, now);
            const detectedHands = (result.landmarks ?? []).map(
              (landmarks, handIndex) => {
                const handedness = getHandednessCategory(result, handIndex);

                return {
                  landmarks,
                  worldLandmarks: result.worldLandmarks?.[handIndex] ?? [],
                  handedness: handedness.label,
                  handednessScore: handedness.score,
                };
              }
            );

            setHands(detectedHands);
            setStatus(detectedHands.length > 0 ? "detecting" : "no-hand");
          } catch (detectionError) {
            console.error("MediaPipe frame detection failed:", detectionError);
            setError(detectionError.message || "Hand detection failed.");
            setStatus("error");
            cancelled = true;

            if (localLandmarker) {
              localLandmarker.close();
              localLandmarker = null;
            }
            landmarkerRef.current = null;
            return;
          }
        }
      }

      animationFrameRef.current = requestAnimationFrame(processVideoFrame);
    };

    const initialise = async () => {
      setHands([]);
      setError("");
      setStatus("loading");

      try {
        localLandmarker = await createLandmarker();

        // The React component may have unmounted while model files were loading.
        if (cancelled) {
          localLandmarker.close();
          localLandmarker = null;
          return;
        }

        landmarkerRef.current = localLandmarker;
        setStatus("ready");
        animationFrameRef.current = requestAnimationFrame(processVideoFrame);
      } catch (initialisationError) {
        if (!cancelled) {
          console.error("Could not initialise MediaPipe:", initialisationError);
          setError(
            initialisationError.message ||
              "Could not load the MediaPipe hand-landmarker model."
          );
          setStatus("error");
        }
      }
    };

    initialise();

    return () => {
      cancelled = true;

      if (animationFrameRef.current !== null) {
        cancelAnimationFrame(animationFrameRef.current);
        animationFrameRef.current = null;
      }

      if (localLandmarker) {
        localLandmarker.close();
        localLandmarker = null;
      }

      landmarkerRef.current = null;
    };
  }, [videoRef, enabled]);

  return {
    hands,
    handCount: hands.length,
    status,
    error,
  };
}