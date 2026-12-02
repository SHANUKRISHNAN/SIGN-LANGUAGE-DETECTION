import { useCallback, useEffect, useState } from "react";
import { AlertCircle, RefreshCw, Wifi } from "lucide-react";

import LanguageSelector from "../components/LanguageSelector";
import WebcamPanel from "../components/WebcamPanel";
import { useWebcam } from "../hooks/useWebcam";
import { getLanguages } from "../services/api";

export default function RecognitionPage() {
  const [languages, setLanguages] = useState([]);
  const [selectedLanguage, setSelectedLanguage] = useState("");
  const [loadingLanguages, setLoadingLanguages] = useState(true);
  const [languageError, setLanguageError] = useState("");

  // Keep one webcam hook instance for this page. Stage 4 will use this same
  // videoRef to run MediaPipe on the live video element.
  const webcam = useWebcam();

  const loadLanguages = useCallback(async () => {
    setLoadingLanguages(true);
    setLanguageError("");

    try {
      const result = await getLanguages();
      const availableLanguages = Array.isArray(result?.languages)
        ? result.languages
        : [];

      setLanguages(availableLanguages);
      setSelectedLanguage((current) => {
        if (availableLanguages.some((language) => language.code === current)) {
          return current;
        }
        return availableLanguages[0]?.code || "";
      });

      if (availableLanguages.length === 0) {
        setLanguageError("The backend did not return any supported languages.");
      }
    } catch (requestError) {
      setLanguages([]);
      setSelectedLanguage("");
      setLanguageError(
        requestError.message || "Could not load supported languages."
      );
    } finally {
      setLoadingLanguages(false);
    }
  }, []);

  useEffect(() => {
    loadLanguages();
  }, [loadLanguages]);

  const selectedLanguageName = languages.find(
    (language) => language.code === selectedLanguage
  )?.name;

  return (
    <div className="page page--narrow">
      <div className="page-heading">
        <span className="eyebrow">LIVE SIGN WORKSPACE</span>
        <h1>Sign recognition</h1>
        <p>
          Select a sign language and check your camera preview. Hand detection
          and sign predictions will be connected in the next stages.
        </p>
      </div>

      <section className="panel language-panel">
        <div className="panel__heading">
          <div>
            <span className="eyebrow">STEP 1</span>
            <h2>Choose a language</h2>
          </div>
          <span className="tag tag--success">
            <Wifi size={13} /> API-driven
          </span>
        </div>

        <LanguageSelector
          languages={languages}
          value={selectedLanguage}
          onChange={setSelectedLanguage}
          loading={loadingLanguages}
          disabled={Boolean(languageError)}
        />

        {loadingLanguages && (
          <p className="inline-message" role="status">
            Loading language options from the backend...
          </p>
        )}

        {languageError && (
          <div className="alert alert--error" role="alert">
            <AlertCircle size={18} />
            <div>
              <strong>Unable to load languages</strong>
              <p>{languageError}</p>
              <button
                className="text-button"
                type="button"
                onClick={loadLanguages}
                disabled={loadingLanguages}
              >
                <RefreshCw size={14} /> Try again
              </button>
            </div>
          </div>
        )}

        {!loadingLanguages && !languageError && selectedLanguageName && (
          <div className="selection-confirmation" role="status">
            Selected language: <strong>{selectedLanguageName}</strong>
          </div>
        )}
      </section>

      <WebcamPanel webcam={webcam} />

      <div className="notice recognition-stage-note">
        <strong>Stage 3 complete goal</strong>
        <p>
          Confirm that the camera starts, displays a live preview, switches
          devices when available, and stops when you leave this page. MediaPipe
          hand landmarks are added in Stage 4.
        </p>
      </div>
    </div>
  );
}