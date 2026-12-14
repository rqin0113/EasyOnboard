import { Boxes, GitBranch, Gauge, Server } from "lucide-react";

const ICONS: Record<string, typeof Boxes> = { loadrunner: Gauge, "test-environment": Server, "source-control": GitBranch };

export function ToolIcon({ id, size = 18 }: { id: string; size?: number }) {
  const Icon = ICONS[id] ?? Boxes;
  return <span className={`tool-icon t-${id}`}><Icon size={size} /></span>;
}
