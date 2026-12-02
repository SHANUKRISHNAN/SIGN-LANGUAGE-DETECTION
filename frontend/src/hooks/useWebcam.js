
import { useCallback, useEffect, useRef, useState } from "react";

function getCameraErrorMessage(error) {
  switch (error?.name) {
    case "NotAllowedError":
    case "PermissionDeniedError":
      return "Camera permission denied. Allow camera access in browser settings.";

    case "NotFoundError":
      return "No camera found. Connect a webcam and try again.";

    case "NotReadableError":
      return "Camera is being used by another application. Close other camera apps.";

    case "NotAllowedError":
      return "Allow camera access in your browser.";

    case "AbortError":
      return "The browser interrupted camera playback. Please try again.";

    default:
      return error?.message || "Unable to access the camera.";
  }
}

export function useWebcam() {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const requestIdRef = useRef(0);
  const mountedRef = useRef(false);
  const startingRef = useRef(false);

  const [isActive, setIsActive] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const stopWebcam = useCallback(() => {
    // Cancel any pending camera request.
    requestIdRef.current += 1;
    startingRef.current = false;

    const stream = streamRef.current;
    streamRef.current = null;

    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
    }

    const video = videoRef.current;

    if (video) {
      video.pause();
      video.srcObject = null;
    }

    if (mountedRef.current) {
      setIsActive(false);
      setIsLoading(false);
      setError("");
    }
  }, []);

  const startWebcam = useCallback(async () => {
    // Prevent repeated clicks from starting multiple requests.
    if (startingRef.current) return;

    startingRef.current = true;

    const requestId = ++requestIdRef.current;

    setIsLoading(true);
    setError("");

    let newStream = null;

    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          "Camera access is unavailable. Use localhost or HTTPS."
        );
      }

      // Release any previous camera stream.
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
      }

      const video = videoRef.current;

      if (!video) {
        throw new Error("Video preview element was not found.");
      }

      video.pause();
      video.srcObject = null;

      // Request camera permission.
      newStream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          facingMode: "user",
        },
      });

      // Ignore a request that was cancelled while permission was pending.
      if (requestId !== requestIdRef.current || !mountedRef.current) {
        newStream.getTracks().forEach((track) => track.stop());
        return;
      }

      // Attach the stream exactly once.
      video.srcObject = newStream;
      video.muted = true;
      video.playsInline = true;

      // Play only here. Do not call play() again from a stream useEffect.
      await video.play();

      if (requestId !== requestIdRef.current || !mountedRef.current) {
        newStream.getTracks().forEach((track) => track.stop());

        if (video.srcObject === newStream) {
          video.srcObject = null;
        }

        return;
      }

      streamRef.current = newStream;
      setIsActive(true);

    } catch (cameraError) {
      if (newStream) {
        newStream.getTracks().forEach((track) => track.stop());
      }

      if (requestId === requestIdRef.current && mountedRef.current) {
        if (videoRef.current) {
          videoRef.current.srcObject = null;
        }

        setIsActive(false);
        setError(getCameraErrorMessage(cameraError));
      }

    } finally {
      if (requestId === requestIdRef.current && mountedRef.current) {
        startingRef.current = false;
        setIsLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;

    return () => {
      mountedRef.current = false;
      requestIdRef.current += 1;
      startingRef.current = false;

      const stream = streamRef.current;
      streamRef.current = null;

      if (stream) {
        stream.getTracks().forEach((track) => track.stop());
      }

      if (videoRef.current) {
        videoRef.current.pause();
        videoRef.current.srcObject = null;
      }
    };
  }, []);

  return {
    videoRef,
    isActive,
    isLoading,
    error,
    startWebcam,
    stopWebcam,
  };
}
