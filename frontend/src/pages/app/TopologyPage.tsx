import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ZoomIn, ZoomOut } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { EpistemicBadge } from "../../components/ui/EpistemicBadge";
import { HealthStatusPill } from "../../components/ui/StatusPills";

export function TopologyPage() {
  const [edgeFilter, setEdgeFilter] = useState<"all" | "confirmed" | "inferred">("all");
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [zoom, setZoom] = useState(1);

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const { data, isLoading } = useQuery({
    queryKey: ["topology", settings?.active_data_mode],
    queryFn: () => labSenseApi.getTopology(settings?.active_data_mode),
    enabled: Boolean(settings),
  });

  const layout = useMemo(() => {
    if (!data) return { positions: {} as Record<string, { x: number; y: number }>, width: 920, height: 500 };

    const switches = data.nodes.filter((n) => n.node_type === "switch");
    const resources = data.nodes.filter((n) => n.node_type === "resource");
    const machines = data.nodes.filter((n) => n.node_type === "machine");
    const incidents = data.nodes.filter((n) => n.node_type === "incident");

    const width = 940;
    const height = 520;
    const positions: Record<string, { x: number; y: number }> = {};

    const placeRow = (items: typeof data.nodes, y: number) => {
      const count = items.length;
      if (count === 0) return;
      const step = width / (count + 1);
      items.forEach((item, idx) => {
        positions[item.id] = { x: Math.round(step * (idx + 1)), y };
      });
    };

    placeRow(switches, 75);
    placeRow(resources, 190);
    placeRow(machines, 325);
    placeRow(incidents, 445);

    return { positions, width, height };
  }, [data]);

  if (isLoading || !data) {
    return <div className="instrument-card p-6 h-96 animate-pulse bg-surface-subtle/40" />;
  }

  const visibleEdges = data.edges.filter(
    (e) => edgeFilter === "all" || e.epistemic_status === edgeFilter
  );
  const selectedNode = data.nodes.find((n) => n.id === selectedNodeId) || null;
  const connectedEdges = selectedNode
    ? visibleEdges.filter(
        (e) => e.source_node_id === selectedNode.id || e.target_node_id === selectedNode.id
      )
    : [];

  const nodeColor = (type: string, status: string) => {
    if (status === "critical") return "#713B4A";
    if (status === "attention" || status === "warning") return "#C2A46D";
    if (type === "switch") return "#2B1935";
    if (type === "resource") return "#39343D";
    return "#7D9A87";
  };

  return (
    <div className="space-y-5">
      {/* Controls & Disclaimer */}
      <div className="instrument-card p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs uppercase text-ink-muted mr-1">Edge Filter:</span>
          {(["all", "confirmed", "inferred"] as const).map((f) => (
            <button
              key={f}
              type="button"
              onClick={() => setEdgeFilter(f)}
              className={`px-3 py-1 rounded-instrument text-xs font-mono capitalize border ${
                edgeFilter === f
                  ? "bg-aubergine text-porcelain border-brass"
                  : "bg-surface-base text-ink-secondary border-border-hairline"
              }`}
            >
              {f}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(0.75, Number((z - 0.15).toFixed(2))))}
            className="p-1.5 rounded-instrument border border-border-hairline"
            aria-label="Zoom out topology"
          >
            <ZoomOut className="h-4 w-4" />
          </button>
          <span className="font-mono text-xs w-12 text-center">{Math.round(zoom * 100)}%</span>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(1.45, Number((z + 0.15).toFixed(2))))}
            className="p-1.5 rounded-instrument border border-border-hairline"
            aria-label="Zoom in topology"
          >
            <ZoomIn className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="p-3.5 rounded-instrument border border-brass/50 bg-surface-elevated text-xs text-ink-secondary">
        {data.correlation_disclaimer}
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Interactive SVG Graph */}
        <div className="lg:col-span-8 instrument-card p-4 overflow-auto">
          <div className="flex flex-wrap items-center gap-4 text-xs font-mono pb-3 border-b border-border-hairline mb-3">
            <span className="inline-flex items-center gap-2">
              <span className="w-6 h-0.5 bg-jade inline-block" /> Confirmed Link
            </span>
            <span className="inline-flex items-center gap-2">
              <span className="w-6 border-t-2 border-dashed border-brass inline-block" /> Inferred Correlation
            </span>
          </div>

          <svg
            viewBox={`0 0 ${layout.width} ${layout.height}`}
            style={{ width: `${Math.round(zoom * 100)}%`, maxWidth: "100%", height: "auto" }}
            className="mx-auto block"
            role="img"
            aria-label="Lab relationship topology graph"
          >
            {/* Layer Labels */}
            <text x="14" y="45" fill="var(--ls-ink-muted)" fontSize="10" fontFamily="monospace">
              NETWORK SWITCHES
            </text>
            <text x="14" y="160" fill="var(--ls-ink-muted)" fontSize="10" fontFamily="monospace">
              SHARED RESOURCES
            </text>
            <text x="14" y="295" fill="var(--ls-ink-muted)" fontSize="10" fontFamily="monospace">
              WORKSTATIONS & COMPUTE
            </text>
            <text x="14" y="415" fill="var(--ls-ink-muted)" fontSize="10" fontFamily="monospace">
              ACTIVE INCIDENTS
            </text>

            {/* Edges */}
            {visibleEdges.map((edge) => {
              const p1 = layout.positions[edge.source_node_id];
              const p2 = layout.positions[edge.target_node_id];
              if (!p1 || !p2) return null;
              const isInferred = edge.epistemic_status === "inferred";
              return (
                <line
                  key={edge.id}
                  x1={p1.x}
                  y1={p1.y}
                  x2={p2.x}
                  y2={p2.y}
                  stroke={isInferred ? "#C2A46D" : "#7D9A87"}
                  strokeWidth={isInferred ? 2.2 : 1.5}
                  strokeDasharray={isInferred ? "6 4" : undefined}
                  strokeOpacity={0.78}
                />
              );
            })}

            {/* Nodes */}
            {data.nodes.map((node) => {
              const pos = layout.positions[node.id];
              if (!pos) return null;
              const isSelected = selectedNodeId === node.id;
              const fill = nodeColor(node.node_type, node.status);
              return (
                <g
                  key={node.id}
                  transform={`translate(${pos.x}, ${pos.y})`}
                  onClick={() => setSelectedNodeId(node.id)}
                  style={{ cursor: "pointer" }}
                >
                  <rect
                    x={-62}
                    y={-22}
                    width={124}
                    height={44}
                    rx={4}
                    fill="var(--ls-bg-elevated)"
                    stroke={isSelected ? "#C2A46D" : fill}
                    strokeWidth={isSelected ? 2.6 : 1.6}
                  />
                  <circle cx={-48} cy={-6} r={4.5} fill={fill} />
                  <text
                    x={-38}
                    y={-2}
                    fill="var(--ls-ink-primary)"
                    fontSize="10.5"
                    fontWeight="600"
                    fontFamily="monospace"
                  >
                    {node.label.slice(0, 15)}
                  </text>
                  <text
                    x={-48}
                    y={12}
                    fill="var(--ls-ink-muted)"
                    fontSize="9"
                    fontFamily="sans-serif"
                  >
                    {node.node_type.toUpperCase()}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Node & Evidence Inspector */}
        <div className="lg:col-span-4 instrument-card p-5 space-y-4">
          <h2 className="font-display text-xl font-medium border-b border-border-hairline pb-2">
            Relationship Inspector
          </h2>
          {!selectedNode ? (
            <p className="text-sm text-ink-muted">
              Click any switch, shared resource, machine, or incident node on the topology canvas to
              inspect its confirmed links and inferred temporal correlations.
            </p>
          ) : (
            <div className="space-y-4">
              <div className="space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-sm font-semibold">{selectedNode.label}</span>
                  <HealthStatusPill status={selectedNode.status} />
                </div>
                <p className="text-xs text-ink-muted">{selectedNode.subtitle}</p>
              </div>

              {selectedNode.node_type === "machine" || selectedNode.node_type === "resource" ? (
                <Link
                  to={`/app/machines/${encodeURIComponent(selectedNode.id)}`}
                  className="inline-block text-xs font-mono text-brass hover:underline"
                >
                  Open Machine Diagnostics →
                </Link>
              ) : selectedNode.node_type === "incident" ? (
                <Link
                  to={`/app/incidents/${encodeURIComponent(selectedNode.label)}`}
                  className="inline-block text-xs font-mono text-brass hover:underline"
                >
                  Open Incident Workspace →
                </Link>
              ) : null}

              <div className="space-y-2 pt-2 border-t border-border-hairline">
                <div className="font-mono text-[11px] uppercase text-ink-muted">
                  Connected Edges ({connectedEdges.length})
                </div>
                {connectedEdges.map((edge) => (
                  <div
                    key={edge.id}
                    className="p-3 rounded-instrument bg-surface-base border border-border-hairline space-y-1.5 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-[11px]">
                        {edge.source_node_id} → {edge.target_node_id}
                      </span>
                      <EpistemicBadge
                        status={edge.epistemic_status === "confirmed" ? "observed" : "inferred"}
                        customLabel={edge.epistemic_status === "confirmed" ? "Confirmed" : "Inferred"}
                      />
                    </div>
                    <p className="text-ink-secondary">{edge.evidence_summary}</p>
                    <div className="font-mono text-[10px] text-ink-muted">
                      Confidence: {Math.round(edge.confidence * 100)}%
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
