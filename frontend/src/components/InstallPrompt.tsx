import { useEffect, useState } from "react";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

export default function InstallPrompt() {
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    const handler = (e: Event) => {
      e.preventDefault();
      setDeferredPrompt(e as BeforeInstallPromptEvent);
    };
    window.addEventListener("beforeinstallprompt", handler);
    return () => window.removeEventListener("beforeinstallprompt", handler);
  }, []);

  if (!deferredPrompt || dismissed) return null;

  const install = async () => {
    await deferredPrompt.prompt();
    setDeferredPrompt(null);
  };

  return (
    <div className="bg-blue-950/50 border border-blue-800 rounded-xl p-4 flex items-center justify-between gap-4 mb-4">
      <div>
        <p className="font-medium text-blue-200">Install Priora</p>
        <p className="text-sm text-slate-400">Add to your home screen for push notifications.</p>
      </div>
      <div className="flex gap-2 shrink-0">
        <button
          onClick={install}
          className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded-lg text-sm"
        >
          Install
        </button>
        <button
          onClick={() => setDismissed(true)}
          className="text-slate-400 hover:text-white px-2 text-sm"
        >
          Dismiss
        </button>
      </div>
    </div>
  );
}
