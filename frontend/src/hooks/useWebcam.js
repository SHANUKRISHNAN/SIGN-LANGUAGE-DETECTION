import { useCallback, useEffect, useRef, useState } from "react";

function getCameraErrorMessage(error) {
  const errorName = error?.name || "";

  switch (errorName) {
    case "NotAllowedError":
    case "PermissionDeniedError":
      return "Camera permission was denied. Allow camera access in your browser's site settings, then try again.";

    case "NotFoundError":
    case "DevicesNotFoundError":
      return "No camera was found. Connect a webcam or check that your device has a camera.";

    case "NotReadableError":
    case "TrackStartError":
      return "The camera could not be opened. It may already be in use by another application. Close other camera apps and try again.";

    case "OverconstrainedError":
      return "The selected camera is unavailable or does not support the requested settings. Choose another camera.";

    case "SecurityError":
      return "Camera access is blocked by the browser. Use localhost or an HTTPS website and check browser permissions.";

    case "AbortError":
      return "The browser could not start the camera. Please try again.";

    default:
      return error?.message || "An unexpected camera error occurred.";
  }
}

function stopMediaStream(mediaStream) {
  if (!mediaStream) return;

  mediaStream.getTracks().forEach((track) => {
    try {
      track.stop();
    } catch (error) {
      // A track may already have stopped. Continue releasing the other tracks.
      console.warn("Could not stop a media track:", error);
    }
  });
}

export function useWebcam() {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const requestIdRef = useRef(0);
  const mountedRef = useRef(false);

  const [stream, setStream] = useState(null);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const [cameras, setCameras] = useState([]);
  const [selectedCameraId, setSelectedCameraId] = useState("");

  const isSupported =
    typeof navigator !== "undefined" &&
    Boolean(navigator.mediaDevices?.getUserMedia);

  const refreshCameraList = useCallback(async () => {
    if (
      typeof navigator === "undefined" ||
      !navigator.mediaDevices?.enumerateDevices
    ) {
      return [];
    }

    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const videoDevices = devices.filter(
        (device) => device.kind === "videoinput"
      );

      if (mountedRef.current) {
        setCameras(videoDevices);
      }

      return videoDevices;
    } catch (listError) {
      console.warn("Could not enumerate camera devices:", listError);
      return [];
    }
  }, []);

  const stopCamera = useCallback(() => {
    // Invalidate any getUserMedia request that is still pending.
    requestIdRef.current += 1;

    const currentStream = streamRef.current;
    streamRef.current = null;

    stopMediaStream(currentStream);

    if (
      videoRef.current &&
      videoRef.current.srcObject === currentStream
    ) {
      videoRef.current.srcObject = null;
    }

    if (mountedRef.current) {
      setStream(null);
      setStatus("idle");
      setError("");
    }
  }, []);

  const startCamera = useCallback(
    async (requestedCameraId = selectedCameraId) => {
      const requestId = requestIdRef.current + 1;
      requestIdRef.current = requestId;

      if (!isSupported) {
        setStatus("error");
        setError(
          "This browser does not provide camera access. Use a recent version of Chrome or Edge on localhost or HTTPS."
        );
        return;
      }

      setStatus("requesting");
      setError("");

      let candidateStream = null;

      try {
        const videoConstraints = {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          frameRate: { ideal: 30, max: 30 },
        };

        // Use an exact camera ID only when the user selected a device.
        if (requestedCameraId) {
          videoConstraints.deviceId = { exact: requestedCameraId };
        }

        candidateStream = await navigator.mediaDevices.getUserMedia({
          audio: false,
          video: videoConstraints,
        });

        // If Stop was clicked or a newer camera request started while the
        // browser permission prompt was open, immediately release this stream.
        if (requestId !== requestIdRef.current || !mountedRef.current) {
          stopMediaStream(candidateStream);
          return;
        }

        const videoElement = videoRef.current;

        if (!videoElement) {
          throw new Error(
            "The video preview element is not available. Reopen the Recognition page and try again."
          );
        }

        // Attach and start the new stream before releasing the previous one.
        // This avoids an unnecessary blank preview when switching cameras.
        videoElement.srcObject = candidateStream;

        try {
          await videoElement.play();
        } catch (playError) {
          if (videoElement.srcObject === candidateStream) {
            videoElement.srcObject = null;
          }
          throw playError;
        }

        if (requestId !== requestIdRef.current || !mountedRef.current) {
          if (videoElement.srcObject === candidateStream) {
            videoElement.srcObject = null;
          }
          stopMediaStream(candidateStream);
          return;
        }

        const previousStream = streamRef.current;
        streamRef.current = candidateStream;

        setStream(candidateStream);
        setStatus("active");
        setError("");

        // Release the previous camera only after the new preview is ready.
        if (previousStream && previousStream !== candidateStream) {
          stopMediaStream(previousStream);
        }

        const videoTrack = candidateStream.getVideoTracks()[0];
        const trackSettings = videoTrack?.getSettings?.() || {};
        const activeDeviceId = trackSettings.deviceId || requestedCameraId;

        if (activeDeviceId) {
          setSelectedCameraId(activeDeviceId);
        }

        // If the user unplugs the webcam or the OS ends the camera stream,
        // update the interface instead of leaving it marked as active.
        videoTrack?.addEventListener(
          "ended",
          () => {
            if (streamRef.current !== candidateStream) return;

            streamRef.current = null;

            if (videoRef.current?.srcObject === candidateStream) {
              videoRef.current.srcObject = null;
            }

            if (mountedRef.current) {
              setStream(null);
              setStatus("idle");
              setError("The camera stream ended. Reconnect the camera and start it again.");
            }
          },
          { once: true }
        );

        await refreshCameraList();
      } catch (cameraError) {
        if (candidateStream) {
          stopMediaStream(candidateStream);
        }

        // Ignore errors from requests that have already been cancelled.
        if (requestId !== requestIdRef.current || !mountedRef.current) {
          return;
        }

        const message = getCameraErrorMessage(cameraError);
        const existingStream = streamRef.current;

        if (existingStream) {
          // When switching cameras fails, keep the old camera alive and visible.
          if (videoRef.current) {
            videoRef.current.srcObject = existingStream;
          }

          const existingTrack = existingStream.getVideoTracks()[0];
          const existingDeviceId = existingTrack?.getSettings?.().deviceId;

          if (existingDeviceId) {
            setSelectedCameraId(existingDeviceId);
          }

          setStatus("active");
          setError(`Could not switch camera. The previous camera is still active. ${message}`);
        } else {
          setStatus("error");
          setError(message);
        }
      }
    },
    [isSupported, refreshCameraList, selectedCameraId]
  );

  useEffect(() => {
    mountedRef.current = true;

    // Enumerating devices does not open the camera or ask for permission.
    // Camera names may remain hidden until the user grants permission.
    refreshCameraList();

    return () => {
      mountedRef.current = false;
      requestIdRef.current += 1;

      const currentStream = streamRef.current;
      streamRef.current = null;
      stopMediaStream(currentStream);

      if (videoRef.current) {
        videoRef.current.srcObject = null;
      }
    };
  }, [refreshCameraList]);

  return {
    videoRef,
    stream,
    status,
    error,
    cameras,
    selectedCameraId,
    setSelectedCameraId,
    isSupported,
    startCamera,
    stopCamera,
    refreshCameraList,
  };
}