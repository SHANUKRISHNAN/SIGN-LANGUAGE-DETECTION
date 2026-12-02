import HandLandmarkOverlay from "./HandLandmarkOverlay";

const STATUS_LABELS = {
  idle: "Hand detection is off",
  loading: "Loading hand-detection model...",
  ready: "Model ready — show your hand",
  detecting: "Hand detected",
  "no-hand": "No hand detected — move your hand into view",
  error: "Hand detection error",
};

export default function WebcamPanel({
  videoRef,
  isActive,
  isLoading,
  cameraError,
  startWebcam,
  stopWebcam,
  hands,
  handStatus,
  handError,
}) {
  const statusText = STATUS_LABELS[handStatus] ?? "Waiting for camera";

  return (
    <section className="webcam-panel">
      <div className="webcam-panel__header">
        <div>
          <h2>Live hand tracking</h2>
          <p>Position one or both hands inside the camera frame.</p>
        </div>

        <span
          className={`tracking-indicator tracking-indicator--${handStatus}`}
          aria-live="polite"
        >
          <span className="tracking-indicator__dot" />
          {statusText}
        </span>
      </div>

      <div className="webcam-frame webcam-frame--mirrored">
        <video
          ref={videoRef}
          className="webcam-video"
          autoPlay
          playsInline
          muted
        />

        {isActive && (
          <HandLandmarkOverlay videoRef={videoRef} hands={hands} />
        )}

        {!isActive && (
          <div className="webcam-placeholder">
            <span className="webcam-placeholder__icon" aria-hidden="true">
              ◎
            </span>
            <p>Camera preview will appear here</p>
          </div>
        )}

        {isActive && (
          <div className="webcam-count" aria-live="polite">
            {hands.length} {hands.length === 1 ? "hand" : "hands"}
          </div>
        )}
      </div>

      <div className="webcam-controls">
        {!isActive ? (
          <button
            type="button"
            className="camera-button camera-button--start"
            onClick={startWebcam}
            disabled={isLoading}
          >
            {isLoading ? "Starting camera..." : "Start camera"}
          </button>
        ) : (
          <button
            type="button"
            className="camera-button camera-button--stop"
            onClick={stopWebcam}
          >
            Stop camera
          </button>
        )}
      </div>

      {cameraError && (
        <p className="camera-error" role="alert">
          {cameraError}
        </p>
      )}

      {handError && (
        <p className="camera-error" role="alert">
          {handError}
        </p>
      )}
    </section>
  );
}