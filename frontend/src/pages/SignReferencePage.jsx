import { BookOpen, Database, ListChecks } from "lucide-react";

export default function SignReferencePage() {
  return (
    <div className="page page--narrow">
      <div className="page-heading">
        <span className="eyebrow">LEARNING RESOURCE</span>
        <h1>Sign reference</h1>
        <p>
          A reference library for the signs and labels supported by the trained models.
        </p>
      </div>

      <section className="panel empty-state">
        <div className="empty-state__icon"><BookOpen size={30} /></div>
        <h2>Reference library is being prepared</h2>
        <p>
          This page will display sign names, reference images, language labels,
          and dataset coverage. The class list will be based on the actual ASL
          and ISL datasets used for training.
        </p>
        <div className="empty-state__meta">
          <span><Database size={15} /> Dataset-backed labels</span>
          <span><ListChecks size={15} /> Verified class mapping</span>
        </div>
      </section>
    </div>
  );
}