import { useMemo, useState } from "react";

import { useWebcam } from "../hooks/useWebcam";
import { useHandLandmarker } from "../hooks/useHandLandmarker";
import { useSignPrediction } from "../hooks/useSignPrediction";

import WebcamPanel from "../components/WebcamPanel";
import FeatureVectorPanel from "../components/FeatureVectorPanel";
import PredictionCard from "../components/PredictionCard";

import { buildLandmarkFeatureVector } from "../utils/landmarkNormalization";

import "../styles/hand-landmarker.css";
import "../styles/feature-vector.css";
import "../styles/prediction.css";

export default function RecognitionPage() {
  const [selectedLanguage, setSelectedLanguage] = useState("asl");

  const webcam = useWebcam();
  const handTracking = useHandLandmarker(webcam.videoRef, webcam.isActive);

  const imageWidth = webcam.videoRef.current?.videoWidth ?? 0;
  const imageHeight = webcam.videoRef.current?.videoHeight ?? 0;

  const featureResult = useMemo(
    () =>
      buildLandmarkFeatureVector(
        handTracking.hands,
        imageWidth,
        imageHeight,
        {
          inputImageMirrored: false,
        }
      ),
    [handTracking.hands, imageWidth, imageHeight]
  );

  const inference = useSignPrediction(featureResult, selectedLanguage);

  return (
    <main className="recognition-page">
      <header className="recognition-page__header">
        <p className="recognition-page__eyebrow">
          SIGN LANGUAGE RECOGNITION
        </p>
        <h1>Live sign language recognition</h1>
        <p>
          Detect a hand pose, generate the standard 131-feature vector, and
          request a prediction from the selected language model.
        </p>
      </header>

      <div className="recognition-language">
        <label htmlFor="recognition-language-select">
          Select sign language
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
          Selected language:{" "}
          <strong>{selectedLanguage.toUpperCase()}</strong>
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

      <PredictionCard
        prediction={inference.prediction}
        modelStatus={inference.modelStatus}
        status={inference.status}
        error={inference.error}
      />

    </main>
  );
}