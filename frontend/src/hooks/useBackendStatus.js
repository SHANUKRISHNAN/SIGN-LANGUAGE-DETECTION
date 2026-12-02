import { useCallback, useEffect, useState } from "react";
import { getHealth } from "../services/api";

export function useBackendStatus() {
  const [status, setStatus] = useState("checking");
  const [message, setMessage] = useState("Checking backend connection...");

  const refresh = useCallback(async () => {
    setStatus("checking");
    setMessage("Checking backend connection...");

    try {
      const result = await getHealth();

      if (result?.status !== "ok") {
        throw new Error("The backend responded, but its status was not OK.");
      }

      setStatus("online");
      setMessage("Backend connected");
    } catch (error) {
      setStatus("offline");
      setMessage(error.message || "Backend connection failed");
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { status, message, refresh };
}