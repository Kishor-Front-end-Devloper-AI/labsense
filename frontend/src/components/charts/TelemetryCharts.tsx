import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const tooltipStyle: React.CSSProperties = {
  backgroundColor: "var(--ls-bg-panel-deep)",
  border: "1px solid var(--ls-brass)",
  borderRadius: "4px",
  color: "#F2EBDD",
  fontSize: "12px",
  fontFamily: "var(--ls-font-mono)",
};

export function LabTelemetryChart({
  data,
  height = 240,
}: {
  data: Array<{ time: string; avg_cpu: number; avg_memory: number; avg_disk: number }>;
  height?: number;
}) {
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
          <CartesianGrid stroke="var(--ls-chart-grid)" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="time" stroke="var(--ls-chart-axis)" tick={{ fontSize: 11 }} />
          <YAxis domain={[0, 100]} stroke="var(--ls-chart-axis)" tick={{ fontSize: 11 }} unit="%" />
          <Tooltip contentStyle={tooltipStyle} />
          <Legend wrapperStyle={{ fontSize: "11px", fontFamily: "var(--ls-font-mono)" }} />
          <Area
            type="monotone"
            dataKey="avg_cpu"
            name="Avg CPU %"
            stroke="var(--ls-chart-cpu)"
            fill="var(--ls-chart-cpu)"
            fillOpacity={0.1}
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="avg_memory"
            name="Avg Memory %"
            stroke="var(--ls-chart-memory)"
            fill="var(--ls-chart-memory)"
            fillOpacity={0.14}
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="avg_disk"
            name="Avg Disk %"
            stroke="var(--ls-chart-disk)"
            fill="var(--ls-chart-disk)"
            fillOpacity={0.12}
            strokeWidth={1.75}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function MachineHistoryChart({
  data,
  height = 250,
}: {
  data: Array<{ time: string; cpu_pct: number; memory_pct: number; disk_pct: number }>;
  height?: number;
}) {
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
          <CartesianGrid stroke="var(--ls-chart-grid)" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="time" stroke="var(--ls-chart-axis)" tick={{ fontSize: 11 }} />
          <YAxis domain={[0, 100]} stroke="var(--ls-chart-axis)" tick={{ fontSize: 11 }} unit="%" />
          <Tooltip contentStyle={tooltipStyle} />
          <Legend wrapperStyle={{ fontSize: "11px", fontFamily: "var(--ls-font-mono)" }} />
          <ReferenceLine y={85} stroke="var(--ls-chart-alert)" strokeDasharray="4 4" />
          <Area
            type="monotone"
            dataKey="cpu_pct"
            name="CPU %"
            stroke="var(--ls-chart-cpu)"
            fill="var(--ls-chart-cpu)"
            fillOpacity={0.08}
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="memory_pct"
            name="Memory %"
            stroke="var(--ls-chart-memory)"
            fill="var(--ls-chart-memory)"
            fillOpacity={0.15}
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="disk_pct"
            name="Disk %"
            stroke="var(--ls-chart-disk)"
            fill="var(--ls-chart-disk)"
            fillOpacity={0.1}
            strokeWidth={1.6}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function RiskSpectrumChart({
  data,
  height = 230,
}: {
  data: Array<{ machine: string; estimated_risk: number; status: string }>;
  height?: number;
}) {
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: -18, bottom: 20 }}>
          <CartesianGrid stroke="var(--ls-chart-grid)" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="machine"
            stroke="var(--ls-chart-axis)"
            tick={{ fontSize: 10 }}
            interval={0}
            angle={-22}
            textAnchor="end"
            height={44}
          />
          <YAxis domain={[0, 100]} stroke="var(--ls-chart-axis)" tick={{ fontSize: 11 }} />
          <Tooltip contentStyle={tooltipStyle} />
          <ReferenceLine y={55} stroke="var(--ls-brass)" strokeDasharray="3 3" />
          <Bar dataKey="estimated_risk" name="Est. Proxy Risk" radius={[3, 3, 0, 0]}>
            {data.map((entry, index) => (
              <Cell
                key={`cell-${index}`}
                fill={
                  entry.estimated_risk >= 72
                    ? "#713B4A"
                    : entry.estimated_risk >= 45
                    ? "#C2A46D"
                    : "#7D9A87"
                }
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SimulatorComparisonChart({
  data,
  height = 220,
}: {
  data: Array<{ metric: string; observed_before: number; simulated_after: number }>;
  height?: number;
}) {
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 12, left: -12, bottom: 4 }}>
          <CartesianGrid stroke="var(--ls-chart-grid)" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="metric" stroke="var(--ls-chart-axis)" tick={{ fontSize: 10.5 }} />
          <YAxis stroke="var(--ls-chart-axis)" tick={{ fontSize: 11 }} />
          <Tooltip contentStyle={tooltipStyle} />
          <Legend wrapperStyle={{ fontSize: "11px", fontFamily: "var(--ls-font-mono)" }} />
          <Bar dataKey="observed_before" name="Observed Baseline" fill="#713B4A" radius={[3, 3, 0, 0]} />
          <Bar dataKey="simulated_after" name="Simulated Outcome" fill="#7D9A87" radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
