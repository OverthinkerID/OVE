import { StatusBadge } from "../components/StatusBadge";
import { useStudioStore } from "../store/useStudioStore";

export function EnginesPage() {
  const { engines } = useStudioStore();

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5">
        <h2 className="text-sm font-medium text-[var(--ove-text-primary)]">
          Model-Independent Adapter Registry
        </h2>
        <p className="mt-1 text-xs text-[var(--ove-text-secondary)]">
          Model downloading, integrity verification, and local inference loading will be enabled in
          Phase 02 (Model Runtime).
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {engines.map((engine) => (
          <div
            key={engine.id}
            className="flex flex-col justify-between rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-5"
          >
            <div>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-sm font-medium text-[var(--ove-text-primary)]">
                    {engine.name}
                  </h3>
                  <p className="font-mono text-xs text-[var(--ove-text-muted)]">
                    {engine.slug} · v{engine.version}
                  </p>
                </div>
                <StatusBadge
                  tone={engine.installation_status === "installed" ? "success" : "warning"}
                  label={engine.installation_status.replace("_", " ")}
                />
              </div>

              <div className="mt-4 space-y-2 text-xs text-[var(--ove-text-secondary)]">
                <div>
                  <span className="text-[var(--ove-text-muted)]">License: </span>
                  {engine.license_name}
                </div>
                <div>
                  <span className="text-[var(--ove-text-muted)]">Languages: </span>
                  {engine.supported_languages.join(", ")}
                </div>
              </div>
            </div>

            <div className="mt-4 border-t border-[var(--ove-border)] pt-3 text-xs text-[var(--ove-text-muted)]">
              Adapter: <span className="font-mono">{engine.adapter_type}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
