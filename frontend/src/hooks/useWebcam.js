import { useCallback, useEffect, useRef, useState } from "react";

const DEFAULT_CONSTRAINTS = {
  audio: false,
  video: {
    width: { ideal: 1280 },
    height: { ideal: 720 },
    facingMode: "user",
  },
};

function getCameraErrorMessage(error) {
  if (error?.name === "NotAllowedError" || error?.name === "PermissionDeniedError") {
    return "Camera permission was denied. Allow camera access in your browser settings.";
  }

  if (error?.name === "NotFoundError" || error?.name === "DevicesNotFoundError") {
    return "No camera was found. Connect a webcam and try again.";
  }

  if (error?.name === "NotReadableError" || error?.name === "TrackStartError") {
    return "The camera is already being used by another application.";
  }

  if (error?.name === "OverconstrainedError") {
    return "The camera does not support the requested video settings.";
  }

  return error?.message || "Unable to access the camera.";
}

export function useWebcam() {
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const [stream, setStream] = useState(null);
  const [isActive, setIsActive] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const stopWebcam = useCallback(() => {
    const currentStream = streamRef.current;

    if (currentStream) {
      currentStream.getTracks().forEach((track) => track.stop());
    }

    streamRef.current = null;
    setStream(null);
    setIsActive(false);

    if (videoRef.current) {
      videoRef.current.pause();
      videoRef.current.srcObject = null;
    }
  }, []);

  const startWebcam = useCallback(async () => {
    setError("");
    setIsLoading(true);

    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error(
          "Camera access is unavailable. Open the app on localhost or use HTTPS."
        );
      }

      // Stop an earlier stream before requesting a new one.
      const previousStream = streamRef.current;
      if (previousStream) {
        previousStream.getTracks().forEach((track) => track.stop());
      }

      const mediaStream = await navigator.mediaDevices.getUserMedia(
        DEFAULT_CONSTRAINTS
      );

      streamRef.current = mediaStream;
      setStream(mediaStream);

      const videoElement = videoRef.current;
      if (videoElement) {
        videoElement.srcObject = mediaStream;
        await videoElement.play();
      }

      setIsActive(true);
    } catch (cameraError) {
      const failedStream = streamRef.current;
      if (failedStream) {
        failedStream.getTracks().forEach((track) => track.stop());
      }

      streamRef.current = null;
      setStream(null);

      if (videoRef.current) {
        videoRef.current.srcObject = null;
      }

      setError(getCameraErrorMessage(cameraError));
      setIsActive(false);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Attach the stream after React has committed the video element.
  useEffect(() => {
    const videoElement = videoRef.current;

    if (!videoElement || !stream) {
      return undefined;
    }

    videoElement.srcObject = stream;

    videoElement.play().catch((playError) => {
      setError(getCameraErrorMessage(playError));
      setIsActive(false);
    });

    return undefined;
  }, [stream]);

  // Stop camera tracks when the component using this hook unmounts.
  useEffect(() => {
    return () => {
      const currentStream = streamRef.current;
      if (currentStream) {
        currentStream.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  return {
    videoRef,
    stream,
    isActive,
    isLoading,
    error,
    startWebcam,
    stopWebcam,
  };
}