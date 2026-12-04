interface StatusBadgeProps {
  tone: "success" | "warning" | "error" | "neutral";
  label: string;
}

const TONE_CLASSES: Record<StatusBadgeProps["tone"], string> = {
  success: "bg-emerald-500/10 text-emerald-400 border-emerald-500/25",
  warning: "bg-amber-500/10 text-amber-400 border-amber-500/25",
  error: "bg-rose-500/10 text-rose-400 border-rose-500/25",
  neutral: "bg-zinc-500/10 text-zinc-400 border-zinc-500/25",
};

const DOT_CLASSES: Record<StatusBadgeProps["tone"], string> = {
  success: "bg-emerald-400",
  warning: "bg-amber-400",
  error: "bg-rose-400",
  neutral: "bg-zinc-400",
};

export function StatusBadge({ tone, label }: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${TONE_CLASSES[tone]}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${DOT_CLASSES[tone]}`} />
      {label}
    </span>
  );
}
