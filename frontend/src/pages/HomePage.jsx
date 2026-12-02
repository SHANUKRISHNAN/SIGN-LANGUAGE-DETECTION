import { Link } from "react-router-dom";
import {
  ArrowRight,
  Camera,
  Languages,
  ScanHand,
  ShieldCheck,
} from "lucide-react";

const features = [
  {
    icon: Languages,
    title: "ASL and ISL",
    description:
      "The application is being developed to support American Sign Language and Indian Sign Language.",
  },
  {
    icon: ScanHand,
    title: "Hand landmark analysis",
    description:
      "MediaPipe hand landmarks will be used as structured input features for sign classification.",
  },
  {
    icon: ShieldCheck,
    title: "Model evaluation",
    description:
      "Recognition models will be evaluated on held-out data before being used in the application.",
  },
];

export default function HomePage() {
  return (
    <div className="page page--home">
      <section className="hero">
        <div className="hero__content">
          <span className="eyebrow">ASL · ISL · COMPUTER VISION</span>
          <h1>Making sign recognition more accessible.</h1>
          <p className="hero__description">
            An experimental sign language recognition platform that combines
            hand landmarks and machine learning. Start by selecting a sign
            language, then follow the recognition workflow as features are added.
          </p>

          <div className="hero__actions">
            <Link className="button button--primary" to="/recognition">
              Open recognition <ArrowRight size={17} />
            </Link>
            <Link className="button button--secondary" to="/model">
              Explore the model
            </Link>
          </div>

          <p className="hero__note">
            Development build · Camera recognition is added in Stage 3 onward.
          </p>
        </div>

        <div className="hero-visual" aria-label="Hand recognition illustration">
          <div className="hero-visual__glow" />
          <div className="hero-visual__card">
            <div className="hero-visual__topline">
              <span className="live-dot" />
              <span>RECOGNITION WORKSPACE</span>
            </div>
            <div className="hero-visual__hand">
              <Camera size={76} strokeWidth={1.1} />
            </div>
            <div className="hero-visual__bottom">
              <span>Camera pipeline</span>
              <span className="tag tag--muted">Coming next</span>
            </div>
          </div>
        </div>
      </section>

      <section className="section-block">
        <div className="section-heading">
          <span className="eyebrow">PROJECT MODULES</span>
          <h2>Built in clear stages</h2>
          <p>Each module is developed and tested before the next one is connected.</p>
        </div>

        <div className="feature-grid">
          {features.map(({ icon: Icon, title, description }, index) => (
            <article className="feature-card" key={title}>
              <div className="feature-card__icon"><Icon size={21} /></div>
              <span className="feature-card__number">0{index + 1}</span>
              <h3>{title}</h3>
              <p>{description}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}