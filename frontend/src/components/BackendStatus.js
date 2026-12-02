import { Activity, RefreshCw } from "lucide-react";
import { useBackendStatus } from "../hooks/useBackendStatus";

export default function BackendStatus() {
  const { status, message, refresh } = useBackendStatus();

  return (
    <div className={`backend-status backend-status--${status}`} title={message}>
      <span className="backend-status__icon" aria-hidden="true">
        <Activity size={15} />
      </span>

      <span className="backend-status__text">
        {status === "checking" && "Checking API"}
        {status === "online" && "API online"}
        {status === "offline" && "API offline"}
      </span>

      <button
        className="icon-button backend-status__retry"
        type="button"
        onClick={refresh}
        disabled={status === "checking"}
        aria-label="Check backend connection again"
        title="Retry connection"
      >
        <RefreshCw size={14} className={status === "checking" ? "spin" : ""} />
      </button>
    </div>
  );
}