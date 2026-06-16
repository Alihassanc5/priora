import { useState } from "react";
import { tasks } from "../api";

type SyncProvider = "gmail" | "slack";

const LABELS: Record<SyncProvider, string> = {
  gmail: "Sync Gmail",
  slack: "Sync Slack",
};

interface SyncButtonProps {
  provider: SyncProvider;
  onSynced?: () => void;
  className?: string;
}

export default function SyncButton({ provider, onSynced, className = "" }: SyncButtonProps) {
  const [syncing, setSyncing] = useState(false);
  const [message, setMessage] = useState("");

  const handleSync = async () => {
    setSyncing(true);
    setMessage("");
    try {
      if (provider === "gmail") {
        await tasks.syncGmail();
      } else {
        await tasks.syncSlack();
      }
      setMessage("Sync started — new messages appear shortly.");
      onSynced?.();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Sync failed");
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className={className}>
      <button
        onClick={handleSync}
        disabled={syncing}
        className="bg-slate-700 hover:bg-slate-600 disabled:opacity-50 px-4 py-2 rounded-lg text-sm"
      >
        {syncing ? "Syncing..." : LABELS[provider]}
      </button>
      {message && <p className="text-sm text-slate-400 mt-2">{message}</p>}
    </div>
  );
}
