export default function PredictionCard({
  prediction,
  modelStatus,
  status,
  error,
}) {
  let statusMessage = "Show a hand to begin recognition.";

  if (status === "checking-model") {
    statusMessage = "Checking model availability...";
  } else if (status === "model-unavailable") {
    statusMessage =
      modelStatus?.message ||
      "No trained model is available. Complete Stage 7 training first.";
  } else if (status === "backend-error") {
    statusMessage = error || "Could not connect to the prediction API.";
  } else if (status === "waiting-for-hand") {
    statusMessage = "Waiting for a valid hand landmark vector...";
  } else if (status === "predicting") {
    statusMessage = "Analysing the current hand pose...";
  } else if (status === "error") {
    statusMessage = error || "Prediction failed.";
  } else if (status === "success") {
    statusMessage = "Prediction completed.";
  }

  const confidence =
    typeof prediction?.confidence === "number"
      ? `${(prediction.confidence * 100).toFixed(1)}%`
      : "Not provided";

  return (
    <section className="prediction-card" aria-live="polite">
      <div className="prediction-card__heading">
        <div>
          <p className="prediction-card__eyebrow">MODEL INFERENCE</p>
          <h2>Live sign prediction</h2>
        </div>

        <span
          className={`prediction-card__status prediction-card__status--${status}`}
        >
          {status.replaceAll("-", " ")}
        </span>
      </div>

      {prediction ? (
        <div className="prediction-card__result">
          <p className="prediction-card__label">Predicted sign</p>
          <strong className="prediction-card__letter">
            {prediction.predicted_sign}
          </strong>

          <div className="prediction-card__metrics">
            <div>
              <span>Confidence</span>
              <strong>{confidence}</strong>
            </div>
            <div>
              <span>Language</span>
              <strong>{prediction.language.toUpperCase()}</strong>
            </div>
            <div>
              <span>Model</span>
              <strong>{prediction.model_name}</strong>
            </div>
          </div>

          <p className="prediction-card__note">
            {prediction.confidence_note}
          </p>
        </div>
      ) : (
        <p className="prediction-card__message">{statusMessage}</p>
      )}
    </section>
  );
}