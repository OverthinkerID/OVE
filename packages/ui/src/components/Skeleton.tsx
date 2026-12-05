export function SkeletonCard() {
  return (
    <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
      <div className="h-4 w-1/2 rounded-md bg-[var(--ove-surface-alt)]" />
      <div className="mt-3 h-3 w-3/4 rounded-md bg-[var(--ove-surface-alt)]" />
      <div className="mt-2 h-3 w-2/3 rounded-md bg-[var(--ove-surface-alt)]" />
      <div className="mt-4 h-8 w-full rounded-lg bg-[var(--ove-surface-alt)]" />
    </div>
  );
}

export function SkeletonGrid({ count = 3 }: { count?: number }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {Array.from({ length: count }).map((_, i) => (
        <SkeletonCard key={i} />
      ))}
    </div>
  );
}
