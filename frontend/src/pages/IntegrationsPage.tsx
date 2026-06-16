import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { integrations, type Integration } from "../api";
import SyncButton from "../components/SyncButton";

export default function IntegrationsPage() {
  const [list, setList] = useState<Integration[]>([]);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState("");
  const [searchParams] = useSearchParams();
  const message = searchParams.get("connected") || searchParams.get("error");

  const load = () => {
    integrations.list().then(setList).finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const google = list.find((i) => i.provider === "google");
  const slack = list.find((i) => i.provider === "slack");

  const connect = async (provider: "google" | "slack") => {
    setConnecting(provider);
    try {
      const res =
        provider === "google"
          ? await integrations.connectGoogle()
          : await integrations.connectSlack();
      window.location.href = res.url;
    } catch {
      setConnecting("");
    }
  };

  const disconnect = async (provider: "google" | "slack") => {
    if (provider === "google") await integrations.disconnectGoogle();
    else await integrations.disconnectSlack();
    load();
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Integrations</h1>

      {message === "google" && (
        <p className="text-green-400 text-sm">Gmail connected successfully.</p>
      )}
      {message === "slack" && (
        <p className="text-green-400 text-sm">Slack connected successfully.</p>
      )}
      {message === "oauth_failed" && (
        <p className="text-red-400 text-sm">OAuth connection failed. Try again.</p>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
          <h2 className="font-semibold text-lg">Gmail</h2>
          {loading ? (
            <p className="text-slate-400 text-sm mt-2">Loading...</p>
          ) : google ? (
            <div className="mt-3 space-y-3">
              <p className="text-sm text-green-400">Connected: {google.email || google.metadata?.email}</p>
              <SyncButton provider="gmail" />
              <button
                onClick={() => disconnect("google")}
                className="text-sm text-red-400 hover:underline block"
              >
                Disconnect
              </button>
            </div>
          ) : (
            <button
              onClick={() => connect("google")}
              disabled={connecting === "google"}
              className="mt-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm"
            >
              {connecting === "google" ? "Redirecting..." : "Connect Gmail"}
            </button>
          )}
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
          <h2 className="font-semibold text-lg">Slack</h2>
          {loading ? (
            <p className="text-slate-400 text-sm mt-2">Loading...</p>
          ) : slack ? (
            <div className="mt-3 space-y-3">
              <p className="text-sm text-green-400">
                Connected: {slack.team_name || slack.metadata?.team_name}
              </p>
              {!slack.slack_user_ready && (
                <p className="text-sm text-amber-400">
                  Reconnect Slack to enable message polling (user token missing).
                </p>
              )}
              <div className="text-sm text-slate-400 space-y-1 border border-slate-800 rounded-lg p-3">
                <p className="text-slate-300 font-medium">How Slack sync works:</p>
                <ul className="list-disc list-inside space-y-1 text-xs">
                  <li>Polls your channels and DMs every 10 minutes (latest 20 messages each)</li>
                  <li>No need to invite the bot to channels for reading</li>
                  <li>Add a &quot;Slack @mention&quot; rule in Settings → Rules for mention boosts</li>
                </ul>
              </div>
              <SyncButton provider="slack" />
              <button
                onClick={() => disconnect("slack")}
                className="text-sm text-red-400 hover:underline block"
              >
                Disconnect
              </button>
            </div>
          ) : (
            <button
              onClick={() => connect("slack")}
              disabled={connecting === "slack"}
              className="mt-3 bg-purple-600 hover:bg-purple-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm"
            >
              {connecting === "slack" ? "Redirecting..." : "Connect Slack"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
