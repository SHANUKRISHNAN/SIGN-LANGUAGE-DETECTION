import { Route, Routes } from "react-router-dom";
import HomePage from "../pages/HomePage";
import RecognitionPage from "../pages/RecognitionPage";
import SignReferencePage from "../pages/SignReferencePage";
import ModelInfoPage from "../pages/ModelInfoPage";

function NotFoundPage() {
  return (
    <div className="page page--narrow">
      <div className="panel empty-state">
        <h1>Page not found</h1>
        <p>The page you requested does not exist.</p>
        <a className="button button--primary" href="/">Return home</a>
      </div>
    </div>
  );
}

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/recognition" element={<RecognitionPage />} />
      <Route path="/signs" element={<SignReferencePage />} />
      <Route path="/model" element={<ModelInfoPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}