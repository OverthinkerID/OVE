import { AppIcon } from "./AppIcon";

interface EmptyStateProps {
  icon: string;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}

export function EmptyState({ icon, title, description, actionLabel, onAction }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-6 py-12 text-center">
      <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-full border border-[var(--ove-border)] bg-[var(--ove-surface)] text-[var(--ove-text-muted)]">
        <AppIcon name={icon} size={20} />
      </div>
      <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">{title}</h3>
      <p className="mt-1 max-w-md text-xs text-[var(--ove-text-secondary)]">{description}</p>
      {actionLabel && onAction ? (
        <button
          type="button"
          onClick={onAction}
          className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-[var(--ove-accent)] px-3.5 py-2 text-xs font-medium text-white transition-colors hover:bg-[var(--ove-accent-hover)]"
        >
          <AppIcon name="Plus" size={14} />
          {actionLabel}
        </button>
      ) : null}
    </div>
  );
}
