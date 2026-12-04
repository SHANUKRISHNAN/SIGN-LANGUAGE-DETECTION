import { useEffect, useState } from "react";
import { getModelStatus, predictSign } from "../services/api";

const REQUEST_DELAY_MS = 350;

export function useSignPrediction(featureResult, language) {
  const [prediction, setPrediction] = useState(null);
  const [modelStatus, setModelStatus] = useState(null);
  const [status, setStatus] = useState("waiting");
  const [error, setError] = useState("");

  // Check model availability when the selected language changes.
  useEffect(() => {
    let cancelled = false;

    setPrediction(null);
    setModelStatus(null);
    setError("");
    setStatus("checking-model");

    getModelStatus(language)
      .then((result) => {
        if (cancelled) return;

        setModelStatus(result);
        setStatus(result.model_available ? "waiting" : "model-unavailable");
      })
      .catch((requestError) => {
        if (cancelled) return;

        setError(requestError.message);
        setStatus("backend-error");
      });

    return () => {
      cancelled = true;
    };
  }, [language]);

  // Send the latest valid vector to the selected language's model.
  useEffect(() => {
    if (!featureResult?.isValid) {
      setPrediction(null);
      if (modelStatus?.model_available) {
        setStatus("waiting-for-hand");
      }
      return undefined;
    }

    if (!modelStatus?.model_available) {
      return undefined;
    }

    const controller = new AbortController();

    setPrediction(null);
    setError("");
    setStatus("predicting");

    const timeoutId = window.setTimeout(() => {
      predictSign(language, featureResult.features, controller.signal)
        .then((result) => {
          if (controller.signal.aborted) return;
          setPrediction(result);
          setStatus("success");
        })
        .catch((requestError) => {
          if (controller.signal.aborted) return;

          setPrediction(null);
          setError(requestError.message);
          setStatus(
            requestError.status === 503 ? "model-unavailable" : "error"
          );
        });
    }, REQUEST_DELAY_MS);

    return () => {
      window.clearTimeout(timeoutId);
      controller.abort();
    };
  }, [featureResult, language, modelStatus]);

  return {
    prediction,
    modelStatus,
    status,
    error,
  };
}