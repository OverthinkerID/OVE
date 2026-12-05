import {
  AlertCircle,
  Archive,
  CheckCircle2,
  Command,
  Download,
  FileText,
  HardDrive,
  History,
  Lock,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Sun,
  Trash2,
  X,
} from "lucide-react";

const LUCIDE_MAP = {
  AlertCircle,
  Archive,
  CheckCircle2,
  Command,
  Download,
  FileText,
  HardDrive,
  History,
  Lock,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Sun,
  Trash2,
  X,
} as const;

export type AppIconName = keyof typeof LUCIDE_MAP | string;

interface AppIconProps {
  name: string;
  size?: number;
  className?: string;
}

export function OVEMonogram({ className = "h-8 w-auto" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 144 60"
      className={className}
      role="img"
      aria-label="Overthinker Voice Engine Monogram"
    >
      <circle cx="30" cy="30" r="18" fill="none" stroke="#10B981" strokeWidth="3.2" />
      <line x1="20" y1="26" x2="20" y2="34" stroke="#34D399" strokeWidth="2.2" strokeLinecap="round" />
      <line x1="25" y1="22" x2="25" y2="38" stroke="#10B981" strokeWidth="2.6" strokeLinecap="round" />
      <line x1="30" y1="18" x2="30" y2="42" stroke="#10B981" strokeWidth="2.6" strokeLinecap="round" />
      <line x1="35" y1="22" x2="35" y2="38" stroke="#10B981" strokeWidth="2.6" strokeLinecap="round" />
      <line x1="40" y1="26" x2="40" y2="34" stroke="#34D399" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="30" cy="18" r="2.2" fill="#F59E0B" />

      <path
        d="M56 16 L70 44 L84 16"
        fill="none"
        stroke="#10B981"
        strokeWidth="3.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M62.5 16 L70 32 L77.5 16"
        fill="none"
        stroke="#34D399"
        strokeWidth="2.1"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <line x1="56" y1="27" x2="56" y2="33" stroke="#34D399" strokeWidth="2.2" strokeLinecap="round" />
      <line x1="84" y1="27" x2="84" y2="33" stroke="#34D399" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="70" cy="44" r="2.3" fill="#F59E0B" />

      <line x1="96" y1="16" x2="96" y2="44" stroke="#10B981" strokeWidth="3.2" strokeLinecap="round" />
      <line x1="96" y1="16" x2="118" y2="16" stroke="#10B981" strokeWidth="2.8" strokeLinecap="round" />
      <line x1="123" y1="16" x2="127" y2="16" stroke="#34D399" strokeWidth="2.4" strokeLinecap="round" />
      <line x1="96" y1="30" x2="113" y2="30" stroke="#10B981" strokeWidth="2.8" strokeLinecap="round" />
      <line x1="118" y1="30" x2="123" y2="30" stroke="#34D399" strokeWidth="2.4" strokeLinecap="round" />
      <circle cx="128" cy="30" r="2.2" fill="#F59E0B" />
      <line x1="96" y1="44" x2="118" y2="44" stroke="#10B981" strokeWidth="2.8" strokeLinecap="round" />
      <line x1="123" y1="44" x2="127" y2="44" stroke="#34D399" strokeWidth="2.4" strokeLinecap="round" />
    </svg>
  );
}

function StudioBadgeIcon({
  name,
  size,
  className,
}: {
  name: string;
  size: number;
  className: string;
}) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    className: `shrink-0 ${className}`,
    "aria-hidden": true as const,
  };

  switch (name) {
    case "LayoutDashboard":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="22" height="22" rx="6" fill="#0F172A" />
          <rect x="5.5" y="5.5" width="5.5" height="5.5" rx="1.5" fill="none" stroke="#10B981" strokeWidth="1.6" />
          <rect x="13" y="5.5" width="5.5" height="5.5" rx="1.5" fill="none" stroke="#34D399" strokeWidth="1.6" />
          <rect x="5.5" y="13" width="13" height="5.5" rx="1.5" fill="none" stroke="#10B981" strokeWidth="1.6" />
          <circle cx="15.8" cy="8.2" r="1.1" fill="#F59E0B" />
        </svg>
      );
    case "AudioLines":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="22" height="22" rx="6" fill="#0F172A" />
          <line x1="6" y1="10" x2="6" y2="14" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="9" y1="7.5" x2="9" y2="16.5" stroke="#10B981" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="12" y1="5.5" x2="12" y2="18.5" stroke="#10B981" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="15" y1="7.5" x2="15" y2="16.5" stroke="#10B981" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="18" y1="10" x2="18" y2="14" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
          <circle cx="12" cy="5.5" r="1.4" fill="#F59E0B" />
        </svg>
      );
    case "Mic":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="22" height="22" rx="6" fill="#0F172A" />
          <rect x="9.5" y="5" width="5" height="9" rx="2.5" fill="none" stroke="#10B981" strokeWidth="1.75" />
          <path d="M7 11.5a5 5 0 0 0 10 0" fill="none" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="12" y1="16.5" x2="12" y2="19.5" stroke="#F59E0B" strokeWidth="1.75" strokeLinecap="round" />
        </svg>
      );
    case "Users":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="22" height="22" rx="6" fill="#0F172A" />
          <circle cx="9.5" cy="9.5" r="2.5" fill="none" stroke="#10B981" strokeWidth="1.75" />
          <path d="M5.5 17.5a4 4 0 0 1 8 0" fill="none" stroke="#10B981" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="15" y1="9" x2="19" y2="9" stroke="#F59E0B" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="15" y1="13" x2="19" y2="13" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="15" y1="17" x2="18" y2="17" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
        </svg>
      );
    case "Sliders":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="22" height="22" rx="6" fill="#0F172A" />
          <line x1="6" y1="8" x2="18" y2="8" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
          <circle cx="10" cy="8" r="2" fill="#F59E0B" />
          <line x1="6" y1="12.5" x2="18" y2="12.5" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
          <circle cx="15" cy="12.5" r="2" fill="#10B981" />
          <line x1="6" y1="17" x2="18" y2="17" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
          <circle cx="9" cy="17" r="2" fill="#10B981" />
        </svg>
      );
    case "FolderKanban":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="22" height="22" rx="6" fill="#0F172A" />
          <rect x="6" y="5" width="12" height="14" rx="2" fill="none" stroke="#10B981" strokeWidth="1.75" />
          <line x1="9" y1="9" x2="15" y2="9" stroke="#F59E0B" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="9" y1="12.5" x2="15" y2="12.5" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
          <line x1="9" y1="16" x2="13" y2="16" stroke="#34D399" strokeWidth="1.75" strokeLinecap="round" />
        </svg>
      );
    case "Waves":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="22" height="22" rx="6" fill="#0F172A" />
          <path d="M5 12c2-4 4-4 6 0s4 4 6 0 2-2 2-2" fill="none" stroke="#10B981" strokeWidth="1.8" strokeLinecap="round" />
          <circle cx="12" cy="12" r="1.5" fill="#F59E0B" />
        </svg>
      );
    case "Cpu":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="22" height="22" rx="6" fill="#0F172A" />
          <rect x="7.5" y="7.5" width="9" height="9" rx="2" fill="none" stroke="#10B981" strokeWidth="1.75" />
          <rect x="10.2" y="10.2" width="3.6" height="3.6" rx="0.8" fill="#F59E0B" />
          <line x1="10" y1="5" x2="10" y2="7.5" stroke="#34D399" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="14" y1="5" x2="14" y2="7.5" stroke="#34D399" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="10" y1="16.5" x2="10" y2="19" stroke="#34D399" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="14" y1="16.5" x2="14" y2="19" stroke="#34D399" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      );
    case "Settings":
      return (
        <svg {...common}>
          <rect x="1" y="1" width="22" height="22" rx="6" fill="#0F172A" />
          <circle cx="12" cy="12" r="3.2" fill="none" stroke="#10B981" strokeWidth="1.75" />
          <circle cx="12" cy="12" r="1.1" fill="#F59E0B" />
          <path d="M12 5.5v2M12 16.5v2M5.5 12h2M16.5 12h2" stroke="#34D399" strokeWidth="1.6" strokeLinecap="round" />
        </svg>
      );
    default:
      return null;
  }
}

export function AppIcon({ name, size = 18, className = "" }: AppIconProps) {
  const studioIcon = StudioBadgeIcon({ name, size: Math.max(size, 18), className });
  if (studioIcon) return studioIcon;

  const IconComponent = LUCIDE_MAP[name as keyof typeof LUCIDE_MAP] ?? Search;
  return <IconComponent size={size} strokeWidth={1.5} className={className} aria-hidden="true" />;
}
