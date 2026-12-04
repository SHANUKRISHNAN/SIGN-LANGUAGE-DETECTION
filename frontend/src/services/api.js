const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL;

export const API_BASE_URL = (
  configuredBaseUrl || "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

async function request(path, options = {}) {
  let response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(options.headers || {}),
      },
    });
  } catch {
    throw new Error(
      "Cannot connect to the backend. Check that FastAPI is running at " +
        API_BASE_URL
    );
  }

  const responseText = await response.text();
  let data = null;

  if (responseText) {
    try {
      data = JSON.parse(responseText);
    } catch {
      throw new Error("The backend returned a response that is not valid JSON.");
    }
  }

  if (!response.ok) {
    const detail =
      data?.detail ||
      data?.message ||
      `Request failed with status ${response.status}`;

    const error = new Error(
      typeof detail === "string" ? detail : JSON.stringify(detail)
    );
    error.status = response.status;
    throw error;
  }

  return data;
}

export function getHealth() {
  return request("/health");
}

export function getLanguages() {
  return request("/languages");
}

export function getModelStatus(language) {
  return request(`/models/${language}`);
}

export function predictSign(language, features, signal) {
  return request(`/predict/${language}`, {
    method: "POST",
    signal,
    body: JSON.stringify({ features }),
  });
}