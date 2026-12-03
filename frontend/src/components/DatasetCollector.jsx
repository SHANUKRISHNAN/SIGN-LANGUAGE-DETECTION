import { useMemo, useState } from "react";
import CollectionProgress from "./CollectionProgress";
import {
  validateFeatureVector,
  validateCollectionMetadata,
} from "../utils/datasetValidation";
import { downloadCsv } from "../utils/datasetCsv";

const SIGN_LABELS = {
  asl: [
    "a", "b", "c", "d", "e", "f", "g", "h", "i", "j",
    "k", "l", "m", "n", "o", "p", "q", "r", "s", "t",
    "u", "v", "w", "x", "y",
  ],
  isl: [
    // Starter examples only. Replace with a vocabulary reviewed
    // against reliable ISL references before collecting data.
    "hello", "thank_you", "yes", "no", "please",
    "sorry", "help", "water", "food", "home",
  ],
};

function makeId() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
  return `sample-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function newSessionId() {
  return `session-${new Date().toISOString().replace(/[:.]/g, "-")}`;
}

/**
 * normalizedFeatures: Stage 5 array or {features: array}
 * videoElement: HTMLVideoElement, used only for video dimensions
 * isHandDetected: optional display status
 * onSamplesChange: optional callback
 */
export default function DatasetCollector({
  normalizedFeatures,
  videoElement,
  isHandDetected,
  onSamplesChange,
}) {
  const [language, setLanguage] = useState("asl");
  const [label, setLabel] = useState("");
  const [signerId, setSignerId] = useState("");
  const [sessionId, setSessionId] = useState(newSessionId);
  const [targetCount, setTargetCount] = useState(50);
  const [samples, setSamples] = useState([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const featureCheck = useMemo(
    () => validateFeatureVector(normalizedFeatures),
    [normalizedFeatures]
  );

  const labels = SIGN_LABELS[language];
  const currentLabelCount = samples.filter(
    (s) => s.language === language && s.label === label
  ).length;

  function commitSamples(next) {
    setSamples(next);
    onSamplesChange?.(next);
  }

  function captureSample() {
    setError("");
    setMessage("");

    const meta = validateCollectionMetadata({
      language, label, signerId, sessionId,
    });
    const checked = validateFeatureVector(normalizedFeatures);

    if (!meta.valid) {
      setError(meta.errors.join(" "));
      return;
    }
    if (!checked.valid) {
      setError(checked.errors.join(" "));
      return;
    }

    const sample = {
      sample_id: makeId(),
      language,
      label,
      signer_id: signerId.trim(),
      session_id: sessionId,
      captured_at: new Date().toISOString(),
      camera_width: videoElement?.videoWidth || "",
      camera_height: videoElement?.videoHeight || "",
      features: [...checked.features],
    };

    const next = [...samples, sample];
    commitSamples(next);
    setMessage(`Sample ${next.length} captured.`);
  }

  function undoLast() {
    if (!samples.length) return;
    commitSamples(samples.slice(0, -1));
    setMessage("Last sample removed.");
    setError("");
  }

  function clearAll() {
    if (!samples.length) return;
    if (!window.confirm("Delete all samples currently collected on this page?")) return;
    commitSamples([]);
    setMessage("All samples cleared.");
    setError("");
  }

  function exportCsv() {
    try {
      const selected = samples.filter((s) => s.language === language);
      if (!selected.length) {
        setError(`No ${language.toUpperCase()} samples to export.`);
        return;
      }
      const date = new Date().toISOString().slice(0, 10);
      downloadCsv(selected, `${language}_dataset_${date}.csv`);
      setMessage(`${selected.length} samples exported.`);
      setError("");
    } catch (err) {
      setError(err.message || "CSV export failed.");
    }
  }

  function startNewSession() {
    setSessionId(newSessionId());
    setMessage("New session created. Existing samples are retained.");
  }

  const metadataCheck = validateCollectionMetadata({
    language, label, signerId, sessionId,
  });
  const canCapture = featureCheck.valid && metadataCheck.valid;

  return (
    <section className="dataset-collector">
      <header className="dataset-collector__header">
        <div>
          <p className="eyebrow">Stage 6 · Dataset preparation</p>
          <h2>Collect labelled samples</h2>
          <p>Form the selected sign, wait for a valid detection, then capture.</p>
        </div>
        <span className={`collector-status ${canCapture ? "is-ready" : "is-waiting"}`}>
          {canCapture ? "Ready to capture" : "Waiting for valid input"}
        </span>
      </header>

      <div className="dataset-collector__grid">
        <label>
          Sign language
          <select
            value={language}
            onChange={(e) => {
              setLanguage(e.target.value);
              setLabel("");
              setMessage("");
              setError("");
            }}
          >
            <option value="asl">American Sign Language (ASL)</option>
            <option value="isl">Indian Sign Language (ISL)</option>
          </select>
        </label>

        <label>
          Sign label
          <select value={label} onChange={(e) => setLabel(e.target.value)}>
            <option value="">Select a sign</option>
            {labels.map((item) => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>

        <label>
          Signer ID (use a pseudonym)
          <input
            value={signerId}
            onChange={(e) => setSignerId(e.target.value)}
            placeholder="signer_001"
            maxLength={40}
          />
        </label>

        <label>
          Target samples for this label
          <input
            type="number"
            min="1"
            max="1000"
            value={targetCount}
            onChange={(e) => setTargetCount(
              Math.min(1000, Math.max(1, Number(e.target.value) || 1))
            )}
          />
        </label>
      </div>

      <div className="collector-session">
        <span><strong>Session:</strong> {sessionId}</span>
        <button type="button" className="button button--secondary" onClick={startNewSession}>
          New session
        </button>
      </div>

      <div className="collector-detection">
        <span className={`detection-dot ${featureCheck.valid ? "is-active" : ""}`} />
        <span>
          {featureCheck.valid
            ? "Valid 131-feature vector received"
            : "Waiting for a valid 131-feature vector"}
        </span>
        {typeof isHandDetected === "boolean" && (
          <span>{isHandDetected ? "Hand detected" : "No hand detected"}</span>
        )}
      </div>

      {!featureCheck.valid && (
        <ul className="collector-errors">
          {featureCheck.errors.map((item) => <li key={item}>{item}</li>)}
        </ul>
      )}

      <div className="collector-actions">
        <button className="button button--primary" type="button"
          onClick={captureSample} disabled={!canCapture}>
          Capture sample
        </button>
        <button className="button button--secondary" type="button"
          onClick={undoLast} disabled={!samples.length}>
          Undo last
        </button>
        <button className="button button--secondary" type="button"
          onClick={exportCsv} disabled={!samples.length}>
          Export CSV
        </button>
        <button className="button button--danger" type="button"
          onClick={clearAll} disabled={!samples.length}>
          Clear samples
        </button>
      </div>

      <CollectionProgress
        currentCount={currentLabelCount}
        targetCount={targetCount}
      />

      <div className="collector-summary">
        <div><strong>{samples.length}</strong><span>Total samples on this page</span></div>
        <div><strong>{currentLabelCount}</strong><span>Samples for selected label</span></div>
      </div>

      {message && <p className="collector-message" role="status">{message}</p>}
      {error && <p className="collector-error" role="alert">{error}</p>}

      <p className="collector-note">
        Samples remain in browser memory until exported. Export frequently;
        refreshing or closing this page discards unexported samples.
      </p>
    </section>
  );
}