import { FormEvent, useEffect, useState } from "react";
import { settings, type UserSettings } from "../api";
import { isPushSupported, subscribeToPush, unsubscribeFromPush } from "../sw/push";

export default function NotificationsPage() {
  const [form, setForm] = useState<UserSettings>({
    reminder_interval_hours: 4,
    daily_digest_hour: 9,
    push_enabled: true,
    show_filtered: false,
  });
  const [pushStatus, setPushStatus] = useState<string>("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    settings.get().then(setForm).catch(() => {});
  }, []);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    await settings.update(form);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  const enablePush = async () => {
    if (!isPushSupported()) {
      setPushStatus("Push notifications are not supported in this browser.");
      return;
    }
    const ok = await subscribeToPush();
    setPushStatus(ok ? "Push notifications enabled." : "Failed to enable push.");
    if (ok) setForm((f) => ({ ...f, push_enabled: true }));
  };

  const disablePush = async () => {
    await unsubscribeFromPush();
    setForm((f) => ({ ...f, push_enabled: false }));
    setPushStatus("Push notifications disabled.");
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Notifications</h1>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
        <h2 className="font-semibold">Web Push (PWA)</h2>
        <p className="text-sm text-slate-400">
          Install Priora as an app and receive push notifications for high-priority tasks,
          periodic reminders, and daily digests.
        </p>
        <div className="flex gap-2">
          <button
            onClick={enablePush}
            className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded-lg text-sm"
          >
            Enable push notifications
          </button>
          <button
            onClick={disablePush}
            className="bg-slate-700 hover:bg-slate-600 px-4 py-2 rounded-lg text-sm"
          >
            Disable push
          </button>
        </div>
        {pushStatus && <p className="text-sm text-slate-400">{pushStatus}</p>}
      </div>

      <form onSubmit={handleSubmit} className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
        <h2 className="font-semibold">Reminder settings</h2>
        <p className="text-sm text-slate-400">
          Reminders and digests are delivered via web push only.
        </p>

        <div>
          <label className="block text-sm text-slate-400 mb-1">Reminder interval (hours)</label>
          <input
            type="number"
            min={1}
            max={24}
            value={form.reminder_interval_hours}
            onChange={(e) =>
              setForm({ ...form, reminder_interval_hours: Number(e.target.value) })
            }
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 w-32"
          />
        </div>

        <div>
          <label className="block text-sm text-slate-400 mb-1">Daily digest hour (0-23 UTC)</label>
          <input
            type="number"
            min={0}
            max={23}
            value={form.daily_digest_hour}
            onChange={(e) =>
              setForm({ ...form, daily_digest_hour: Number(e.target.value) })
            }
            className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 w-32"
          />
        </div>

        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={form.show_filtered}
            onChange={(e) => setForm({ ...form, show_filtered: e.target.checked })}
          />
          Show AI-filtered messages in inbox (debug view)
        </label>

        <button type="submit" className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded-lg text-sm">
          Save settings
        </button>
        {saved && <span className="text-sm text-green-400 ml-2">Saved!</span>}
      </form>
    </div>
  );
}
