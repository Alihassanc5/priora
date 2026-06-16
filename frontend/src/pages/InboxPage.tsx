import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { tasks, settings, type TaskItem } from "../api";
import InstallPrompt from "../components/InstallPrompt";
import SyncButton from "../components/SyncButton";
import { ScoreBadge, SourceBadge } from "../components/Badges";

export default function InboxPage() {
  const [taskList, setTaskList] = useState<TaskItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [showFiltered, setShowFiltered] = useState(false);
  const [sourceFilter, setSourceFilter] = useState("");

  const loadTasks = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (showFiltered) params.show_filtered = "true";
      if (sourceFilter) params.source = sourceFilter;
      const data = await tasks.list(params);
      setTaskList(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    settings.get().then((s) => setShowFiltered(s.show_filtered)).catch(() => {});
  }, []);

  useEffect(() => {
    loadTasks();
  }, [showFiltered, sourceFilter]);

  return (
    <div className="space-y-4">
      <InstallPrompt />
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Priority Inbox</h1>
        <div className="flex gap-2">
          <select
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-1.5 text-sm"
          >
            <option value="">All sources</option>
            <option value="gmail">Gmail</option>
            <option value="slack">Slack</option>
          </select>
          <SyncButton provider="gmail" onSynced={() => setTimeout(loadTasks, 3000)} />
          <SyncButton provider="slack" onSynced={() => setTimeout(loadTasks, 3000)} />
        </div>
      </div>

      {loading ? (
        <p className="text-slate-400">Loading tasks...</p>
      ) : taskList.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-8 text-center">
          <p className="text-slate-400">No priority tasks yet.</p>
          <p className="text-sm text-slate-500 mt-2">
            Connect Gmail or Slack in{" "}
            <Link to="/settings/integrations" className="text-blue-400 hover:underline">
              Settings
            </Link>
            , then sync to import messages.
          </p>
          <p className="text-sm text-slate-500 mt-2">
            Enable &quot;Show filtered messages&quot; in Notifications settings to see AI-filtered items.
          </p>
        </div>
      ) : (
        <div className="space-y-2">
          {taskList.map((task) => (
            <Link
              key={task.id}
              to={`/inbox/${task.id}`}
              className="block bg-slate-900 border border-slate-800 hover:border-slate-600 rounded-xl p-4 transition-colors"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <ScoreBadge score={task.final_score} />
                    <SourceBadge source={task.source} />
                    {task.status === "filtered" && (
                      <span className="text-xs text-slate-500">filtered</span>
                    )}
                  </div>
                  <h2 className="font-medium truncate">{task.title}</h2>
                  <p className="text-sm text-slate-400 truncate">
                    {task.sender_name} · {task.ai_summary || task.ai_reason}
                  </p>
                </div>
                <time className="text-xs text-slate-500 shrink-0">
                  {new Date(task.received_at).toLocaleDateString()}
                </time>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
