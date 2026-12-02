import { Brain, Camera, Layers3, Workflow } from "lucide-react";

const stages = [
  {
    icon: Camera,
    title: "Hand landmark extraction",
    description: "MediaPipe will locate hand landmarks from camera frames.",
    state: "Planned",
  },
  {
    icon: Layers3,
    title: "Feature preparation",
    description: "Landmarks will be normalised into the feature format used for training.",
    state: "Planned",
  },
  {
    icon: Brain,
    title: "Sign classification",
    description: "Separate ASL and ISL classifiers will predict supported isolated signs.",
    state: "Planned",
  },
  {
    icon: Workflow,
    title: "Temporal recognition",
    description: "A sequence model will be added later for signs that depend on movement.",
    state: "Future phase",
  },
];

export default function ModelInfoPage() {
  return (
    <div className="page page--narrow">
      <div className="page-heading">
        <span className="eyebrow">TECHNICAL OVERVIEW</span>
        <h1>Model information</h1>
        <p>
          The target architecture separates landmark extraction, model training,
          and backend inference so that every part can be tested independently.
        </p>
      </div>

      <section className="pipeline-list">
        {stages.map(({ icon: Icon, title, description, state }, index) => (
          <article className="pipeline-item" key={title}>
            <div className="pipeline-item__number">0{index + 1}</div>
            <div className="pipeline-item__icon"><Icon size={20} /></div>
            <div className="pipeline-item__content">
              <h2>{title}</h2>
              <p>{description}</p>
            </div>
            <span className="tag tag--muted">{state}</span>
          </article>
        ))}
      </section>

      <div className="notice">
        <strong>Current implementation status</strong>
        <p>
          Stage 2 connects the frontend to the backend health and language
          endpoints. No trained recognition model is loaded by this stage.
        </p>
      </div>
    </div>
  );
}