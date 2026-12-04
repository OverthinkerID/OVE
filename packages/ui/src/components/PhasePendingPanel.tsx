import { AppIcon } from "./AppIcon";
import { StatusBadge } from "./StatusBadge";

interface PhasePendingPanelProps {
  title: string;
  phase: string;
  icon: string;
  summary: string;
  requirements: string[];
}

export function PhasePendingPanel({
  title,
  phase,
  icon,
  summary,
  requirements,
}: PhasePendingPanelProps) {
  return (
    <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] text-[var(--ove-accent)]">
            <AppIcon name={icon} size={20} />
          </div>
          <div>
            <h2 className="text-base font-medium text-[var(--ove-text-primary)]">{title}</h2>
            <p className="mt-1 max-w-2xl text-sm text-[var(--ove-text-secondary)]">{summary}</p>
          </div>
        </div>
        <StatusBadge tone="neutral" label={`Scheduled: ${phase}`} />
      </div>

      <div className="mt-6 border-t border-[var(--ove-border)] pt-4">
        <p className="text-xs font-medium text-[var(--ove-text-muted)]">
          Module implementation checklist
        </p>
        <ul className="mt-3 grid gap-2 sm:grid-cols-2">
          {requirements.map((item) => (
            <li
              key={item}
              className="flex items-center gap-2 rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 py-2 text-xs text-[var(--ove-text-secondary)]"
            >
              <span className="h-1.5 w-1.5 rounded-full bg-[var(--ove-text-muted)]" />
              {item}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
