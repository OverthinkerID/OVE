import { createContext, useCallback, useContext, useState } from "react";
import type { ReactNode } from "react";

import { AppIcon } from "./AppIcon";

export type ToastTone = "success" | "error" | "info";

interface ToastItem {
  id: string;
  title: string;
  tone: ToastTone;
}

interface ToastContextValue {
  showToast: (title: string, tone?: ToastTone) => void;
}

const ToastContext = createContext<ToastContextValue>({
  showToast: () => {},
});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const showToast = useCallback((title: string, tone: ToastTone = "info") => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [...prev.slice(-3), { id, title, tone }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3600);
  }, []);

  const dismiss = (id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      <div
        aria-live="polite"
        className="pointer-events-none fixed bottom-20 right-4 z-50 flex w-full max-w-sm flex-col gap-2 md:bottom-5"
      >
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={`pointer-events-auto flex items-center justify-between gap-3 rounded-2xl border px-4 py-3 text-xs shadow-lg backdrop-blur-xl ${
              toast.tone === "success"
                ? "border-emerald-500/35 bg-[var(--ove-surface)]/95 text-emerald-300"
                : toast.tone === "error"
                  ? "border-rose-500/35 bg-[var(--ove-surface)]/95 text-rose-300"
                  : "border-[var(--ove-border)] bg-[var(--ove-surface)]/95 text-[var(--ove-text-primary)]"
            }`}
          >
            <div className="flex items-center gap-2.5">
              <AppIcon
                name={
                  toast.tone === "success"
                    ? "ShieldCheck"
                    : toast.tone === "error"
                      ? "AlertCircle"
                      : "AudioLines"
                }
                size={15}
              />
              <span className="font-medium">{toast.title}</span>
            </div>
            <button
              type="button"
              onClick={() => dismiss(toast.id)}
              aria-label="Dismiss notification"
              className="rounded-lg p-1 text-[var(--ove-text-muted)] hover:bg-[var(--ove-surface-alt)]"
            >
              <AppIcon name="X" size={13} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  return useContext(ToastContext);
}
