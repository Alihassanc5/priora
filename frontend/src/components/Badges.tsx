export function ScoreBadge({ score }: { score: number }) {
  let color = "bg-slate-600 text-slate-200";
  if (score >= 70) color = "bg-red-600/80 text-red-100";
  else if (score >= 40) color = "bg-yellow-600/80 text-yellow-100";

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold ${color}`}>
      {score}
    </span>
  );
}

export function SourceBadge({ source }: { source: string }) {
  const label = source === "gmail" ? "Gmail" : "Slack";
  const color = source === "gmail" ? "bg-red-900/50 text-red-300" : "bg-purple-900/50 text-purple-300";
  return (
    <span className={`inline-flex px-2 py-0.5 rounded text-xs ${color}`}>{label}</span>
  );
}
