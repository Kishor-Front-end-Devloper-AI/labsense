import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, RefreshCw, ShieldCheck, Upload } from "lucide-react";

import { labSenseApi } from "../../lib/api";
import { useTheme } from "../../lib/theme";
import type { DataSourceMode } from "../../types/labsense";

export function SettingsPage() {
  const queryClient = useQueryClient();
  const { setTheme } = useTheme();

  const { data: settings, isLoading } = useQuery({
    queryKey: ["settings"],
    queryFn: labSenseApi.getSettings,
  });

  const [labName, setLabName] = useState("");
  const [dataMode, setDataMode] = useState<DataSourceMode>("demo");
  const [localEnabled, setLocalEnabled] = useState(false);
  const [intervalSec, setIntervalSec] = useState(15);
  const [cpuThresh, setCpuThresh] = useState(85);
  const [memThresh, setMemThresh] = useState(85);
  const [diskThresh, setDiskThresh] = useState(88);
  const [sensitivity, setSensitivity] = useState(0.08);
  const [retentionDays, setRetentionDays] = useState(30);
  const [collectNet, setCollectNet] = useState(true);
  const [collectSvc, setCollectSvc] = useState(false);
  const [detailLevel, setDetailLevel] = useState<"plain" | "technical">("plain");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  useEffect(() => {
    if (settings) {
      setLabName(settings.lab_name);
      setDataMode(settings.active_data_mode);
      setLocalEnabled(settings.local_monitoring_enabled);
      setIntervalSec(settings.local_collection_interval_sec);
      setCpuThresh(settings.cpu_warning_threshold);
      setMemThresh(settings.memory_warning_threshold);
      setDiskThresh(settings.disk_warning_threshold);
      setSensitivity(settings.anomaly_sensitivity);
      setRetentionDays(settings.retention_days);
      setCollectNet(settings.privacy_collect_network);
      setCollectSvc(settings.privacy_collect_service_health);
      setDetailLevel(settings.detail_level);
    }
  }, [settings]);

  const invalidateAll = () => {
    queryClient.invalidateQueries({ queryKey: ["settings"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    queryClient.invalidateQueries({ queryKey: ["machines"] });
    queryClient.invalidateQueries({ queryKey: ["incidents"] });
    queryClient.invalidateQueries({ queryKey: ["insights"] });
    queryClient.invalidateQueries({ queryKey: ["topology"] });
  };

  const saveMutation = useMutation({
    mutationFn: () =>
      labSenseApi.updateSettings({
        lab_name: labName,
        active_data_mode: dataMode,
        local_monitoring_enabled: localEnabled,
        local_collection_interval_sec: intervalSec,
        cpu_warning_threshold: cpuThresh,
        memory_warning_threshold: memThresh,
        disk_warning_threshold: diskThresh,
        anomaly_sensitivity: sensitivity,
        retention_days: retentionDays,
        privacy_collect_network: collectNet,
        privacy_collect_service_health: collectSvc,
        detail_level: detailLevel,
      }),
    onSuccess: () => {
      setStatusMsg("Settings saved cleanly.");
      invalidateAll();
    },
    onError: (err: Error) => setStatusMsg(err.message),
  });

  const snapshotMutation = useMutation({
    mutationFn: labSenseApi.captureLocalSnapshot,
    onSuccess: (res) => {
      setStatusMsg(`Local psutil snapshot captured: ${res.notes}`);
      invalidateAll();
    },
    onError: (err: Error) => setStatusMsg(err.message),
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => labSenseApi.uploadCsvTelemetry(file, true),
    onSuccess: (res) => {
      setDataMode("csv");
      setStatusMsg(
        `Imported ${res.records_valid} rows across ${res.machines_registered.length} machine(s) from ${res.filename}. Switched active mode to CSV Import.`
      );
      invalidateAll();
    },
    onError: (err: Error) => setStatusMsg(err.message),
  });

  const resetDemoMutation = useMutation({
    mutationFn: labSenseApi.resetDemo,
    onSuccess: (res) => {
      setStatusMsg(res.message);
      invalidateAll();
    },
  });

  if (isLoading || !settings) {
    return <div className="instrument-card p-6 h-80 animate-pulse bg-surface-subtle/40" />;
  }

  return (
    <div className="space-y-6">
      {statusMsg && (
        <div className="instrument-card p-3.5 border-brass text-xs font-mono text-ink-primary">
          {statusMsg}
        </div>
      )}

      {/* 1. Active Data Source & Telemetry Modes */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 instrument-card p-5 space-y-4">
          <h2 className="font-display text-xl font-medium border-b border-border-hairline pb-2">
            Data Source & Monitoring Mode
          </h2>

          <div className="space-y-2.5 text-sm">
            {(
              [
                {
                  id: "demo",
                  title: "Demo Mode (Synthetic CS Lab)",
                  desc: "Safe 24-hour realistic educational lab dataset with 4 built-in diagnostic scenarios.",
                },
                {
                  id: "local",
                  title: "Local Monitoring Mode (Opt-In psutil)",
                  desc: "Collects aggregate CPU, memory, disk, and network throughput from this host machine only when enabled.",
                },
                {
                  id: "csv",
                  title: "CSV Import Mode",
                  desc: "Analyze uploaded lab telemetry CSV datasets cleanly through the full pipeline and ML engine.",
                },
              ] as const
            ).map((opt) => (
              <label
                key={opt.id}
                className={`block p-3.5 rounded-instrument border cursor-pointer transition-colors ${
                  dataMode === opt.id
                    ? "border-brass bg-surface-subtle"
                    : "border-border-hairline bg-surface-base"
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <input
                    type="radio"
                    name="dataMode"
                    checked={dataMode === opt.id}
                    onChange={() => setDataMode(opt.id)}
                    className="accent-aubergine"
                  />
                  <span className="font-medium">{opt.title}</span>
                </div>
                <p className="text-xs text-ink-muted pl-6 mt-1">{opt.desc}</p>
              </label>
            ))}
          </div>

          <div className="p-4 rounded-instrument bg-surface-base border border-border-hairline space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">Local Host Collection (Strict Opt-In)</span>
              <input
                type="checkbox"
                checked={localEnabled}
                onChange={(e) => setLocalEnabled(e.target.checked)}
                aria-label="Enable opt-in local host collection"
                className="h-4 w-4 accent-aubergine"
              />
            </div>
            <div className="flex flex-wrap items-center gap-3 text-xs">
              <label className="font-mono text-ink-muted">
                Poll interval (sec):
                <input
                  type="number"
                  min={5}
                  max={300}
                  value={intervalSec}
                  onChange={(e) => setIntervalSec(Number(e.target.value))}
                  className="ml-2 w-20 px-2 py-1 rounded border border-border-hairline bg-surface-elevated"
                />
              </label>
              <button
                type="button"
                onClick={() => snapshotMutation.mutate()}
                disabled={!localEnabled || snapshotMutation.isPending}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-instrument bg-aubergine text-porcelain font-mono disabled:opacity-50"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Capture Snapshot Now
              </button>
            </div>
          </div>

          <div className="flex flex-wrap gap-3 pt-1">
            <button
              type="button"
              onClick={() => saveMutation.mutate()}
              disabled={saveMutation.isPending}
              className="px-4 py-2 rounded-instrument bg-aubergine text-porcelain text-sm font-medium"
            >
              {saveMutation.isPending ? "Saving..." : "Save Configuration"}
            </button>
            <button
              type="button"
              onClick={() => resetDemoMutation.mutate()}
              disabled={resetDemoMutation.isPending}
              className="px-4 py-2 rounded-instrument border border-border-strong text-sm hover:border-brass"
            >
              Reset Demo Dataset
            </button>
          </div>
        </div>

        {/* 2. CSV Import Panel */}
        <div className="lg:col-span-6 instrument-card p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-border-hairline pb-2">
            <h2 className="font-display text-xl font-medium">CSV Telemetry Import</h2>
            <a
              href={labSenseApi.getCsvTemplateUrl()}
              className="inline-flex items-center gap-1.5 text-xs font-mono text-brass hover:underline"
            >
              <Download className="h-3.5 w-3.5" />
              Download Template CSV
            </a>
          </div>

          <p className="text-xs text-ink-secondary leading-relaxed">
            Required columns: <code>machine_id, timestamp, cpu_pct, memory_pct, disk_pct</code>.
            Optional columns: <code>disk_io_mbps, network_kbps, uptime_hours, load_avg_1m, temperature_c, process_count, hostname</code>.
            Maximum upload size: 5 MB (.csv only).
          </p>

          <div className="p-4 rounded-instrument border border-dashed border-border-strong bg-surface-base space-y-3">
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              aria-label="Choose CSV telemetry file"
              className="block w-full text-xs text-ink-secondary file:mr-3 file:py-1.5 file:px-3 file:rounded-instrument file:border-0 file:bg-aubergine file:text-porcelain file:font-mono"
            />
            <button
              type="button"
              disabled={!selectedFile || uploadMutation.isPending}
              onClick={() => selectedFile && uploadMutation.mutate(selectedFile)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-instrument bg-aubergine text-porcelain text-xs font-medium disabled:opacity-50"
            >
              <Upload className="h-3.5 w-3.5 text-brass" />
              {uploadMutation.isPending ? "Validating & Ingesting..." : "Upload & Analyze CSV"}
            </button>
          </div>

          {/* Privacy Safeguards */}
          <div className="p-4 rounded-instrument bg-surface-subtle space-y-2 text-xs">
            <div className="flex items-center gap-2 font-mono uppercase text-jade font-semibold">
              <ShieldCheck className="h-4 w-4" />
              Privacy & Safeguard Guarantees
            </div>
            <p className="text-ink-secondary">
              LabSense never collects personal files, passwords, browser history, keystrokes, or
              command-line payloads. Telemetry retention window: <strong>{retentionDays} days</strong>.
            </p>
            <div className="flex flex-col gap-1.5 pt-1">
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={collectNet}
                  onChange={(e) => setCollectNet(e.target.checked)}
                  className="accent-aubergine"
                />
                <span>Allow aggregate network throughput (kbps only, zero packet inspection)</span>
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={collectSvc}
                  onChange={(e) => setCollectSvc(e.target.checked)}
                  className="accent-aubergine"
                />
                <span>Allow status checks for explicitly configured lab services only</span>
              </label>
            </div>
          </div>
        </div>
      </div>

      {/* 3. Thresholds, Appearance & Application Info */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="instrument-card p-5 space-y-4">
          <h2 className="font-display text-xl font-medium border-b border-border-hairline pb-2">
            Lab & Alert Thresholds
          </h2>
          <div className="grid sm:grid-cols-2 gap-4 text-xs">
            <label className="block space-y-1">
              <span className="font-mono uppercase text-ink-muted">Lab Name</span>
              <input
                type="text"
                value={labName}
                onChange={(e) => setLabName(e.target.value)}
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-mono uppercase text-ink-muted">Retention Days</span>
              <input
                type="number"
                min={1}
                max={365}
                value={retentionDays}
                onChange={(e) => setRetentionDays(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-mono uppercase text-ink-muted">CPU Warning (%)</span>
              <input
                type="number"
                min={50}
                max={99}
                value={cpuThresh}
                onChange={(e) => setCpuThresh(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-mono uppercase text-ink-muted">Memory Warning (%)</span>
              <input
                type="number"
                min={50}
                max={99}
                value={memThresh}
                onChange={(e) => setMemThresh(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-mono uppercase text-ink-muted">Disk Warning (%)</span>
              <input
                type="number"
                min={50}
                max={99}
                value={diskThresh}
                onChange={(e) => setDiskThresh(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-mono uppercase text-ink-muted">ML Sensitivity (0.02–0.25)</span>
              <input
                type="number"
                step={0.01}
                min={0.02}
                max={0.25}
                value={sensitivity}
                onChange={(e) => setSensitivity(Number(e.target.value))}
                className="w-full px-3 py-2 rounded-instrument border border-border-hairline bg-surface-base text-sm"
              />
            </label>
          </div>
        </div>

        <div className="instrument-card p-5 space-y-4">
          <h2 className="font-display text-xl font-medium border-b border-border-hairline pb-2">
            Preferences & Application Info
          </h2>
          <div className="space-y-3 text-sm">
            <div className="flex items-center justify-between">
              <span>Visual Theme (Royal Mineral)</span>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setTheme("light");
                    labSenseApi.updateSettings({ theme: "light" });
                  }}
                  className="px-3 py-1 rounded border border-border-strong text-xs font-mono"
                >
                  Warm Porcelain (Light)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setTheme("dark");
                    labSenseApi.updateSettings({ theme: "dark" });
                  }}
                  className="px-3 py-1 rounded border border-border-strong text-xs font-mono"
                >
                  Black Plum (Dark)
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between">
              <span>Explanation Detail Density</span>
              <select
                value={detailLevel}
                onChange={(e) => setDetailLevel(e.target.value as "plain" | "technical")}
                className="px-3 py-1.5 rounded border border-border-hairline bg-surface-base text-xs font-mono"
              >
                <option value="plain">Plain Language First</option>
                <option value="technical">Technical Metrics First</option>
              </select>
            </div>

            <div className="flex items-center justify-between">
              <span>First-Run Onboarding Banner</span>
              <button
                type="button"
                onClick={async () => {
                  await labSenseApi.updateSettings({ onboarding_completed: false });
                  invalidateAll();
                }}
                className="px-3 py-1 rounded border border-border-strong text-xs font-mono"
              >
                Show Guide Again
              </button>
            </div>
          </div>

          <div className="pt-3 border-t border-border-hairline text-xs text-ink-muted font-mono space-y-1">
            <div>LabSense Platform v1.0.0 • FastAPI + SQLAlchemy + scikit-learn + React/Vite</div>
            <div>Design Language: Royal Mineral — Quiet Intelligence</div>
          </div>
        </div>
      </div>
    </div>
  );
}
