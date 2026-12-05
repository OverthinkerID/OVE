import { useEffect, useId, useRef, useState } from "react";

import { AppIcon } from "./AppIcon";

export interface ReelsSelectOption {
  value: string;
  label: string;
  description?: string;
}

export interface ReelsSelectProps {
  value: string;
  onChange: (value: string) => void;
  options: ReelsSelectOption[];
  placeholder?: string;
  disabled?: boolean;
  ariaLabel?: string;
  className?: string;
}

export function ReelsSelect({
  value,
  onChange,
  options,
  placeholder = "Pilih opsi",
  disabled = false,
  ariaLabel,
  className = "",
}: ReelsSelectProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement | null>(null);
  const selected = options.find((o) => o.value === value);

  useEffect(() => {
    const onClickOutside = (ev: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(ev.target as Node)) {
        setOpen(false);
      }
    };
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onClickOutside);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onClickOutside);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, []);

  return (
    <div ref={rootRef} className={`relative ${className}`}>
      <button
        type="button"
        disabled={disabled}
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => !disabled && setOpen((prev) => !prev)}
        className="flex h-10 w-full items-center justify-between gap-2 rounded-xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] px-3 text-left text-xs font-medium text-[var(--ove-text-primary)] transition-colors hover:border-[var(--ove-accent)] focus:border-[var(--ove-accent)] focus:outline-none disabled:cursor-not-allowed disabled:opacity-50"
      >
        <span className="truncate">{selected ? selected.label : placeholder}</span>
        <AppIcon
          name="ChevronDown"
          size={15}
          className={`shrink-0 text-[var(--ove-text-muted)] transition-transform duration-150 ${
            open ? "rotate-180 text-[var(--ove-accent)]" : ""
          }`}
        />
      </button>

      {open && (
        <div
          role="listbox"
          className="absolute left-0 right-0 top-[calc(100%+6px)] z-40 max-h-60 overflow-y-auto rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface)] p-1.5 shadow-xl backdrop-blur-xl"
        >
          {options.length === 0 ? (
            <div className="px-3 py-2 text-xs text-[var(--ove-text-muted)]">Tidak ada opsi</div>
          ) : (
            options.map((opt) => {
              const isSelected = opt.value === value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  role="option"
                  aria-selected={isSelected}
                  onClick={() => {
                    onChange(opt.value);
                    setOpen(false);
                  }}
                  className={`flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs transition-colors ${
                    isSelected
                      ? "bg-[var(--ove-accent)]/12 font-semibold text-[var(--ove-accent)]"
                      : "text-[var(--ove-text-primary)] hover:bg-[var(--ove-surface-alt)]"
                  }`}
                >
                  <div className="min-w-0">
                    <div className="truncate">{opt.label}</div>
                    {opt.description ? (
                      <div className="truncate text-[11px] font-normal text-[var(--ove-text-muted)]">
                        {opt.description}
                      </div>
                    ) : null}
                  </div>
                  {isSelected ? (
                    <span className="h-2 w-2 shrink-0 rounded-full bg-[var(--ove-accent)]" />
                  ) : null}
                </button>
              );
            })
          )}
        </div>
      )}
    </div>
  );
}

export interface ReelsToggleProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label?: string;
  description?: string;
  disabled?: boolean;
  className?: string;
}

export function ReelsToggle({
  checked,
  onChange,
  label,
  description,
  disabled = false,
  className = "",
}: ReelsToggleProps) {
  const id = useId();
  return (
    <div className={`flex items-center justify-between gap-3 ${className}`}>
      {(label || description) && (
        <label htmlFor={id} className="cursor-pointer select-none">
          {label ? (
            <div className="text-xs font-medium text-[var(--ove-text-primary)]">{label}</div>
          ) : null}
          {description ? (
            <div className="text-[11px] text-[var(--ove-text-muted)]">{description}</div>
          ) : null}
        </label>
      )}
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        disabled={disabled}
        onClick={() => !disabled && onChange(!checked)}
        className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border transition-colors focus:outline-none disabled:cursor-not-allowed disabled:opacity-50 ${
          checked
            ? "border-[var(--ove-accent)] bg-[var(--ove-accent)]"
            : "border-[var(--ove-border)] bg-[var(--ove-surface-alt)]"
        }`}
      >
        <span
          className={`inline-block h-4 w-4 transform rounded-full bg-white shadow-sm transition-transform duration-150 ${
            checked ? "translate-x-6" : "translate-x-1"
          }`}
        />
      </button>
    </div>
  );
}

export interface ReelsSliderProps {
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  unit?: string;
  onChange: (value: number) => void;
  className?: string;
}

export function ReelsSlider({
  label,
  value,
  min,
  max,
  step = 0.1,
  unit = "",
  onChange,
  className = "",
}: ReelsSliderProps) {
  const pct = max > min ? Math.max(0, Math.min(100, ((value - min) / (max - min)) * 100)) : 0;
  return (
    <div className={`space-y-1.5 ${className}`}>
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium text-[var(--ove-text-secondary)]">{label}</span>
        <span className="rounded-md bg-[var(--ove-surface-alt)] px-2 py-0.5 font-mono text-[11px] font-medium tabular-nums text-[var(--ove-accent)]">
          {value}
          {unit}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        style={{
          background: `linear-gradient(to right, var(--ove-accent) 0%, var(--ove-accent) ${pct}%, var(--ove-border) ${pct}%, var(--ove-border) 100%)`,
        }}
        className="h-2 w-full cursor-pointer appearance-none rounded-full accent-[var(--ove-accent)] outline-none"
      />
    </div>
  );
}

export interface ReelsAudioPlayerProps {
  src: string;
  label?: string;
  className?: string;
}

const WAVE_HEIGHTS = [
  32, 56, 44, 78, 92, 60, 40, 84, 70, 50, 88, 96, 62, 46,
  74, 86, 54, 38, 68, 90, 76, 48, 82, 64, 42, 72, 52, 36,
];

function formatTime(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return "00:00";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export function ReelsAudioPlayer({ src, label, className = "" }: ReelsAudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  useEffect(() => {
    setPlaying(false);
    setCurrentTime(0);
    setDuration(0);
  }, [src]);

  const progress = duration > 0 ? Math.min(1, currentTime / duration) : 0;

  const togglePlay = async () => {
    const el = audioRef.current;
    if (!el) return;
    if (el.paused) {
      await el.play();
      setPlaying(true);
    } else {
      el.pause();
      setPlaying(false);
    }
  };

  const seekByBar = (barIndex: number) => {
    const el = audioRef.current;
    if (!el || !duration) return;
    const ratio = (barIndex + 0.5) / WAVE_HEIGHTS.length;
    el.currentTime = ratio * duration;
    setCurrentTime(el.currentTime);
  };

  return (
    <div
      className={`rounded-2xl border border-[var(--ove-border)] bg-[var(--ove-surface-alt)] p-3 ${className}`}
    >
      <audio
        ref={audioRef}
        src={src}
        preload="metadata"
        onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
        onLoadedMetadata={(e) => setDuration(e.currentTarget.duration)}
        onEnded={() => setPlaying(false)}
        onPause={() => setPlaying(false)}
        onPlay={() => setPlaying(true)}
      />
      {label ? (
        <div className="mb-2 truncate text-[11px] font-medium text-[var(--ove-text-secondary)]">
          {label}
        </div>
      ) : null}
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={() => void togglePlay()}
          aria-label={playing ? "Pause audio" : "Play audio"}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[var(--ove-accent)] text-slate-950 transition-opacity hover:opacity-90"
        >
          <AppIcon name={playing ? "Pause" : "Play"} size={15} />
        </button>

        <div
          className="flex h-9 flex-1 items-center gap-[3px]"
          role="slider"
          aria-label="Audio waveform progress"
          aria-valuemin={0}
          aria-valuemax={Math.round(duration)}
          aria-valuenow={Math.round(currentTime)}
        >
          {WAVE_HEIGHTS.map((h, i) => {
            const active = i / WAVE_HEIGHTS.length <= progress;
            return (
              <button
                key={i}
                type="button"
                onClick={() => seekByBar(i)}
                style={{ height: `${h}%` }}
                className={`flex-1 rounded-full transition-colors ${
                  active ? "bg-[var(--ove-accent)]" : "bg-[var(--ove-border)] hover:bg-[var(--ove-accent)]/50"
                }`}
              />
            );
          })}
        </div>

        <div className="shrink-0 font-mono text-[11px] tabular-nums text-[var(--ove-text-muted)]">
          {formatTime(currentTime)} / {formatTime(duration)}
        </div>

        <a
          href={src}
          download
          aria-label="Download audio"
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[var(--ove-border)] bg-[var(--ove-surface)] text-[var(--ove-text-secondary)] hover:border-[var(--ove-accent)] hover:text-[var(--ove-text-primary)]"
        >
          <AppIcon name="Download" size={14} />
        </a>
      </div>
    </div>
  );
}
