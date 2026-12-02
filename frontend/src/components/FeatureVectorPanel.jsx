// frontend/src/components/FeatureVectorPanel.jsx

export default function FeatureVectorPanel({ featureResult }) {
  const preview = featureResult?.features?.slice(0, 12) ?? [];

  return (
    <section className="feature-vector-panel" aria-live="polite">
      <div className="feature-vector-panel__header">
        <div>
          <h2>Landmark feature vector</h2>
          <p>Normalised features prepared for the machine-learning pipeline.</p>
        </div>

        <span
          className={`feature-vector-status ${
            featureResult?.isValid ? "feature-vector-status--valid" : "feature-vector-status--waiting"
          }`}
        >
          {featureResult?.isValid ? "Valid frame" : "Waiting for hands"}
        </span>
      </div>

      <div className="feature-vector-stats">
        <article>
          <span>Vector length</span>
          <strong>{featureResult?.featureCount ?? 131} / 131</strong>
        </article>
        <article>
          <span>Hands in vector</span>
          <strong>{featureResult?.handCount ?? 0} / 2</strong>
        </article>
        <article>
          <span>Usable for training</span>
          <strong>{featureResult?.isValid ? "Yes" : "No"}</strong>
        </article>
      </div>

      <p className="feature-vector-message">
        {featureResult?.reason ?? "Waiting for a valid hand detection."}
      </p>

      {featureResult?.warnings?.length > 0 && (
        <ul className="feature-vector-warnings">
          {featureResult.warnings.map((warning, index) => (
            <li key={`${index}-${warning}`}>{warning}</li>
          ))}
        </ul>
      )}

      <div className="feature-vector-preview">
        <div className="feature-vector-preview__title">
          <strong>First 12 feature values</strong>
          <span>Debug preview only</span>
        </div>
        <code>
          {preview.length > 0
            ? preview.map((value) => Number(value).toFixed(4)).join(", ")
            : "No feature values available"}
        </code>
      </div>

      <p className="feature-vector-note">
        A no-hand frame is represented internally by 131 zeros but is marked invalid.
        Do not save invalid frames as labelled examples.
      </p>
    </section>
  );
}