import { useState } from "react";
import {
  Camera,
  CameraOff,
  CheckCircle2,
  RefreshCw,
  ShieldAlert,
  Video,
} from "lucide-react";

export default function WebcamPanel({ webcam }) {
  const {
    videoRef,
    status,
    error,
    cameras,
    selectedCameraId,
    setSelectedCameraId,
    isSupported,
    startCamera,
    stopCamera,
    refreshCameraList,
  } = webcam;

  const [mirrorPreview, setMirrorPreview] = useState(true);

  const isActive = status === "active";
  const isRequesting = status === "requesting";
  const canStop = isActive || isRequesting;

  const statusLabel = {
    idle: "Camera off",
    requesting: "Requesting permission",
    active: "Camera active",
    error: "Camera unavailable",
  }[status];

  function handleCameraChange(event) {
    const nextCameraId = event.target.value;
    setSelectedCameraId(nextCameraId);

    // When a camera is already active, switch immediately. When idle, only
    // remember the selected camera; the next Start action will use it.
    if (isActive) {
      startCamera(nextCameraId);
    }
  }

  return (
    <section className="panel webcam-panel" aria-labelledby="webcam-heading">
      <div className="webcam-panel__header">
        <div>
          <span className="eyebrow">STEP 2 · CAMERA INPUT</span>
          <h2 id="webcam-heading">Webcam preview</h2>
          <p>Allow camera access to display a live preview in this browser.</p>
        </div>

        <span className={`webcam-status webcam-status--${status}`} aria-live="polite">
          <span className="webcam-status__dot" />
          {statusLabel}
        </span>
      </div>

      <div className={`webcam-stage webcam-stage--${status}`}>
        <video
          ref={videoRef}
          className={`webcam-stage__video${mirrorPreview ? " webcam-stage__video--mirrored" : ""}`}
          autoPlay
          muted
          playsInline
          aria-label="Live webcam preview"
        />

        {!isActive && (
          <div className="webcam-stage__placeholder" role="status">
            <div className="webcam-stage__placeholder-icon">
              {isRequesting ? (
                <RefreshCw size={30} className="spin" />
              ) : status === "error" ? (
                <ShieldAlert size={32} />
              ) : (
                <CameraOff size={32} />
              )}
            </div>

            <strong>
              {isRequesting
                ? "Waiting for camera permission..."
                : status === "error"
                  ? "Camera could not be started"
                  : "Camera preview is off"}
            </strong>

            <span>
              {isRequesting
                ? "Respond to the browser's camera permission prompt."
                : status === "error"
                  ? "Review the message below and try again."
                  : "Select a camera and press Start camera when you are ready."}
            </span>
          </div>
        )}

        {isActive && (
          <div className="webcam-stage__live-label">
            <span className="webcam-stage__live-dot" /> LIVE
          </div>
        )}
      </div>

      <div className="webcam-controls">
        <label className="field-label webcam-controls__camera" htmlFor="webcam-device">
          <span className="field-label__heading">
            <Video size={16} /> Camera device
          </span>
          <select
            id="webcam-device"
            className="select-control"
            value={selectedCameraId}
            onChange={handleCameraChange}
            disabled={!isSupported || isRequesting}
          >
            <option value="">Default camera</option>
            {cameras.map((camera, index) => (
              <option key={camera.deviceId || `camera-${index}`} value={camera.deviceId}>
                {camera.label || `Camera ${index + 1}`}
              </option>
            ))}
          </select>
        </label>

        <label className="webcam-mirror-toggle">
          <input
            type="checkbox"
            checked={mirrorPreview}
            onChange={(event) => setMirrorPreview(event.target.checked)}
          />
          <span>Mirror preview</span>
        </label>

        <div className="webcam-controls__buttons">
          <button
            type="button"
            className="button button--primary"
            onClick={() => startCamera()}
            disabled={!isSupported || isActive || isRequesting}
          >
            {isRequesting ? (
              <RefreshCw size={16} className="spin" />
            ) : (
              <Camera size={16} />
            )}
            {status === "error" ? "Try again" : "Start camera"}
          </button>

          <button
            type="button"
            className="button button--secondary"
            onClick={stopCamera}
            disabled={!canStop}
          >
            <CameraOff size={16} />
            {isRequesting ? "Cancel" : "Stop camera"}
          </button>
        </div>
      </div>

      <div className="webcam-panel__footer">
        <button
          type="button"
          className="text-button"
          onClick={refreshCameraList}
          disabled={!isSupported || isRequesting}
        >
          <RefreshCw size={14} /> Refresh camera list
        </button>

        {isActive && (
          <span className="webcam-panel__ready">
            <CheckCircle2 size={15} /> Video stream ready
          </span>
        )}
      </div>

      {!isSupported && (
        <div className="alert alert--error webcam-alert" role="alert">
          <ShieldAlert size={18} />
          <div>
            <strong>Camera API is not available</strong>
            <p>
              Use a modern browser and open this project through localhost or an HTTPS address.
            </p>
          </div>
        </div>
      )}

      {error && (
        <div className="alert alert--error webcam-alert" role="alert">
          <ShieldAlert size={18} />
          <div>
            <strong>Camera message</strong>
            <p>{error}</p>
          </div>
        </div>
      )}

      <p className="webcam-privacy-note">
        Privacy: the video is displayed locally in your browser in Stage 3. It is not sent to the backend.
      </p>
    </section>
  );
}