import { useState } from "react";
import { useWebcam } from "../hooks/useWebcam";
import { useHandLandmarker } from "../hooks/useHandLandmarker";
import WebcamPanel from "../components/WebcamPanel";
import "../styles/hand-landmarker.css";

export default function RecognitionPage() {
  const [selectedLanguage, setSelectedLanguage] = useState("asl");

  const webcam = useWebcam();
  const handTracking = useHandLandmarker(webcam.videoRef, webcam.isActive);

  return (
    <main className="recognition-page">
      <header className="recognition-page__header">
        <p className="recognition-page__eyebrow">SIGN LANGUAGE RECOGNITION</p>
        <h1>Hand landmark detection</h1>
        <p>
          Start the webcam and show one or both hands. The application will
          track the hand keypoints in real time.
        </p>
      </header>

      <div className="recognition-language">
        <label htmlFor="recognition-language-select">
          Sign language selected for the project
        </label>
        <select
          id="recognition-language-select"
          value={selectedLanguage}
          onChange={(event) => setSelectedLanguage(event.target.value)}
        >
          <option value="asl">American Sign Language (ASL)</option>
          <option value="isl">Indian Sign Language (ISL)</option>
        </select>
        <p>
          This selection is stored for the next recognition stages. It does not
          change MediaPipe hand detection.
        </p>
      </div>

      <WebcamPanel
        videoRef={webcam.videoRef}
        isActive={webcam.isActive}
        isLoading={webcam.isLoading}
        cameraError={webcam.error}
        startWebcam={webcam.startWebcam}
        stopWebcam={webcam.stopWebcam}
        hands={handTracking.hands}
        handStatus={handTracking.status}
        handError={handTracking.error}
      />

      <section className="landmark-summary">
        <h2>Detection summary</h2>
        <div className="landmark-summary__grid">
          <article className="landmark-stat">
            <span className="landmark-stat__label">Selected language</span>
            <strong>{selectedLanguage.toUpperCase()}</strong>
          </article>

          <article className="landmark-stat">
            <span className="landmark-stat__label">Hands detected</span>
            <strong>{handTracking.handCount}</strong>
          </article>

          <article className="landmark-stat">
            <span className="landmark-stat__label">Landmarks per hand</span>
            <strong>21</strong>
          </article>
        </div>

        {handTracking.hands.length > 0 && (
          <div className="detected-hands">
            <h3>Detected hand details</h3>
            {handTracking.hands.map((hand, index) => (
              <div className="detected-hand" key={`${hand.handedness}-${index}`}>
                <span>
                  Hand {index + 1}: {hand.handedness}
                </span>
                <span>
                  {hand.handednessScore === null
                    ? "Confidence unavailable"
                    : `Handedness score: ${(hand.handednessScore * 100).toFixed(1)}%`}
                </span>
                <span>{hand.landmarks.length} landmarks received</span>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}