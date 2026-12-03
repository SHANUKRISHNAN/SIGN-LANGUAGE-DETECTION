export default function CollectionProgress({ currentCount, targetCount }) {
  const percentage = targetCount > 0
    ? Math.min(100, Math.round((currentCount / targetCount) * 100))
    : 0;

  return (
    <section className="collection-progress">
      <div className="collection-progress__header">
        <strong>Collection progress</strong>
        <span>{currentCount} / {targetCount} samples</span>
      </div>
      <div
        className="collection-progress__track"
        role="progressbar"
        aria-valuenow={currentCount}
        aria-valuemin={0}
        aria-valuemax={targetCount}
        aria-label="Samples collected"
      >
        <div
          className="collection-progress__fill"
          style={{ width: `${percentage}%` }}
        />
      </div>
      <small>{percentage}% complete</small>
    </section>
  );
}