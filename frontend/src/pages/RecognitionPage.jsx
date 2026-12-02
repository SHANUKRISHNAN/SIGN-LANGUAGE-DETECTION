import { useEffect, useState } from "react";
import { AlertCircle, Camera, RefreshCw, Wifi } from "lucide-react";
import LanguageSelector from "../components/LanguageSelector";
import { getLanguages } from "../services/api";

export default function RecognitionPage() {
  const [languages, setLanguages] = useState([]);
  const [selectedLanguage, setSelectedLanguage] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadLanguages() {
    setLoading(true);
    setError("");

    try {
      const result = await getLanguages();
      const availableLanguages = Array.isArray(result?.languages)
        ? result.languages
        : [];

      setLanguages(availableLanguages);
      setSelectedLanguage((current) => {
        if (availableLanguages.some((item) => item.code === current)) {
          return current;
        }
        return availableLanguages[0]?.code || "";
      });

      if (availableLanguages.length === 0) {
        setError("The backend did not return any supported languages.");
      }
    } catch (requestError) {
      setLanguages([]);
      setSelectedLanguage("");
      setError(requestError.message || "Could not load languages.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadLanguages();
  }, []);

  const selectedLanguageName = languages.find(
    (language) => language.code === selectedLanguage
  )?.name;

  return (
    <div className="page page--narrow">
      <div className="page-heading">
        <span className="eyebrow">LIVE SIGN WORKSPACE</span>
        <h1>Sign recognition</h1>
        <p>
          Choose the sign language for the recognition session. Camera capture
          and model predictions will be connected in the next development stages.
        </p>
      </div>

      <section className="panel language-panel">
        <div className="panel__heading">
          <div>
            <span className="eyebrow">STEP 1</span>
            <h2>Choose a language</h2>
          </div>
          <span className="tag tag--success"><Wifi size={13} /> API-driven</span>
        </div>

        <LanguageSelector
          languages={languages}
          value={selectedLanguage}
          onChange={setSelectedLanguage}
          loading={loading}
          disabled={Boolean(error)}
        />

        {loading && (
          <p className="inline-message" role="status">Loading language options from the backend...</p>
        )}

        {error && (
          <div className="alert alert--error" role="alert">
            <AlertCircle size={18} />
            <div>
              <strong>Unable to load languages</strong>
              <p>{error}</p>
              <button className="text-button" type="button" onClick={loadLanguages}>
                <RefreshCw size={14} /> Try again
              </button>
            </div>
          </div>
        )}

        {!loading && !error && selectedLanguageName && (
          <div className="selection-confirmation" role="status">
            Selected language: <strong>{selectedLanguageName}</strong>
          </div>
        )}
      </section>

      <section className="panel camera-placeholder">
        <div className="camera-placeholder__icon"><Camera size={28} /></div>
        <span className="eyebrow">STEP 2 · NEXT STAGE</span>
        <h2>Camera workspace</h2>
        <p>
          The webcam preview, camera permission handling, and hand landmark
          overlay will be implemented in Stage 3 and Stage 4.
        </p>
        <span className="tag tag--muted">Not connected yet</span>
      </section>
    </div>
  );
}