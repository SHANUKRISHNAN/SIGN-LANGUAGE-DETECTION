// frontend/src/pages/RecognitionPage.jsx

import { useMemo, useState } from "react";
import { useWebcam } from "../hooks/useWebcam";
import { useHandLandmarker } from "../hooks/useHandLandmarker";
import WebcamPanel from "../components/WebcamPanel";
import FeatureVectorPanel from "../components/FeatureVectorPanel";
import { buildLandmarkFeatureVector } from "../utils/landmarkNormalization";
import "../styles/hand-landmarker.css";
import "../styles/feature-vector.css";
import DatasetCollector from "../components/DatasetCollector";

export default function RecognitionPage() {
  const [selectedLanguage, setSelectedLanguage] = useState("asl");

  const webcam = useWebcam();
  const handTracking = useHandLandmarker(webcam.videoRef, webcam.isActive);

  // The hook updates hands as video frames are processed. Rebuild the vector
  // whenever the detected landmarks or camera dimensions change.
  const imageWidth = webcam.videoRef.current?.videoWidth ?? 0;
  const imageHeight = webcam.videoRef.current?.videoHeight ?? 0;

  const featureResult = useMemo(
    () =>
      buildLandmarkFeatureVector(
        handTracking.hands,
        imageWidth,
        imageHeight,
        {
          // Stage 4 sends the original video pixels to MediaPipe. The CSS mirror
          // affects only the displayed preview, not the model input.
          inputImageMirrored: false,
        }
      ),
    [handTracking.hands, imageWidth, imageHeight]
  );

  return (
    <main className="recognition-page">
      <header className="recognition-page__header">
        <p className="recognition-page__eyebrow">SIGN LANGUAGE RECOGNITION</p>
        <h1>Hand landmark feature engineering</h1>
        <p>
          Detect hands, normalise their landmarks, and prepare a consistent
          feature vector for the ASL/ISL machine-learning models.
        </p>
      </header>

      <div className="recognition-language">
        <label htmlFor="recognition-language-select">Select sign language</label>
        <select
          id="recognition-language-select"
          value={selectedLanguage}
          onChange={(event) => setSelectedLanguage(event.target.value)}
        >
          <option value="asl">American Sign Language (ASL)</option>
          <option value="isl">Indian Sign Language (ISL)</option>
        </select>
        <p>
          Selected language: <strong>{selectedLanguage.toUpperCase()}</strong>.
          This will be used for dataset labels and model selection in later stages.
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
      </section>

      <FeatureVectorPanel featureResult={featureResult} />
    </main>
  );
}