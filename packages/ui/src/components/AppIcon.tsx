import {
  AlertCircle,
  Archive,
  AudioLines,
  CheckCircle2,
  Command,
  Cpu,
  Download,
  FileText,
  FolderKanban,
  HardDrive,
  History,
  LayoutDashboard,
  Lock,
  Mic,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  RefreshCw,
  Search,
  Settings,
  ShieldCheck,
  Sliders,
  Sun,
  Trash2,
  Users,
  Waves,
  X,
} from "lucide-react";

const ICON_MAP = {
  AlertCircle,
  Archive,
  AudioLines,
  CheckCircle2,
  Command,
  Cpu,
  Download,
  FileText,
  FolderKanban,
  HardDrive,
  History,
  LayoutDashboard,
  Lock,
  Mic,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  RefreshCw,
  Search,
  Settings,
  ShieldCheck,
  Sliders,
  Sun,
  Trash2,
  Users,
  Waves,
  X,
} as const;

export type AppIconName = keyof typeof ICON_MAP;

interface AppIconProps {
  name: string;
  size?: number;
  className?: string;
}

export function AppIcon({ name, size = 18, className = "" }: AppIconProps) {
  const IconComponent = ICON_MAP[name as AppIconName] ?? Cpu;
  return <IconComponent size={size} strokeWidth={1.5} className={className} aria-hidden="true" />;
}
