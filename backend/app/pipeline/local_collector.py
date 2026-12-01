from __future__ import annotations

import os
import platform
import time
from datetime import UTC, datetime
from typing import Any

import psutil

from app.schemas.domain import TelemetryPointIn


class SafeLocalTelemetryCollector:
    """
    Privacy-preserving local host telemetry collector powered by psutil.

    Strictly opt-in: never inspects personal files, keystrokes, browser history,
    environment secrets, or process command-line arguments.
    """

    def __init__(self) -> None:
        self._last_disk_bytes: int | None = None
        self._last_net_bytes: int | None = None
        self._last_sample_time: float | None = None

    def get_machine_metadata(self) -> dict[str, Any]:
        hostname = platform.node() or "local-workstation"
        machine_id = f"local-{hostname.lower().replace(' ', '-')[:40]}"
        mem = psutil.virtual_memory()
        disk_root = os.path.abspath(os.sep)
        disk = psutil.disk_usage(disk_root)
        return {
            "id": machine_id,
            "hostname": hostname,
            "os_name": f"{platform.system()} {platform.release()}",
            "cpu_model": platform.processor() or f"{platform.machine()} Processor",
            "cpu_cores": psutil.cpu_count(logical=True) or 4,
            "total_memory_gb": round(mem.total / (1024**3), 1),
            "total_disk_gb": round(disk.total / (1024**3), 1),
            "ip_address": "127.0.0.1",
            "switch_port": "LOCAL-HOST",
            "role": "local_host",
        }

    def collect_snapshot(
        self,
        collect_network: bool = True,
        collect_service_health: bool = False,
        watched_services: list[str] | None = None,
    ) -> TelemetryPointIn:
        meta = self.get_machine_metadata()
        now = time.monotonic()
        cpu_pct = float(psutil.cpu_percent(interval=0.15))
        mem_pct = float(psutil.virtual_memory().percent)

        disk_root = os.path.abspath(os.sep)
        disk_pct = float(psutil.disk_usage(disk_root).percent)

        # Compute safe aggregate disk IO rate (MB/s) without touching paths
        disk_io_mbps = 0.0
        try:
            dio = psutil.disk_io_counters()
            if dio is not None:
                total_bytes = dio.read_bytes + dio.write_bytes
                if self._last_disk_bytes is not None and self._last_sample_time is not None:
                    elapsed = max(0.5, now - self._last_sample_time)
                    delta = max(0, total_bytes - self._last_disk_bytes)
                    disk_io_mbps = round((delta / (1024 * 1024)) / elapsed, 2)
                self._last_disk_bytes = total_bytes
        except Exception:
            disk_io_mbps = 0.0

        # Compute aggregate network throughput (kbps) when permitted
        net_kbps = 0.0
        if collect_network:
            try:
                nio = psutil.net_io_counters()
                if nio is not None:
                    total_net = nio.bytes_sent + nio.bytes_recv
                    if self._last_net_bytes is not None and self._last_sample_time is not None:
                        elapsed = max(0.5, now - self._last_sample_time)
                        delta = max(0, total_net - self._last_net_bytes)
                        net_kbps = round((delta * 8.0 / 1000.0) / elapsed, 2)
                    self._last_net_bytes = total_net
            except Exception:
                net_kbps = 0.0

        self._last_sample_time = now

        uptime_hours = round(max(0.0, time.time() - psutil.boot_time()) / 3600.0, 2)

        load_1m: float | None = None
        if hasattr(os, "getloadavg"):
            try:
                load_1m = round(float(os.getloadavg()[0]), 2)
            except OSError:
                load_1m = None

        temperature_c: float | None = None
        if hasattr(psutil, "sensors_temperatures"):
            try:
                temps = psutil.sensors_temperatures()
                if temps:
                    for entries in temps.values():
                        if entries:
                            temperature_c = round(float(entries[0].current), 1)
                            break
            except Exception:
                temperature_c = None

        process_count = len(psutil.pids())

        service_health: dict[str, str] = {}
        if collect_service_health and watched_services:
            allowed = {s.lower().strip() for s in watched_services if s.strip()}
            running_names: set[str] = set()
            for proc in psutil.process_iter(["name"]):
                try:
                    name = (proc.info.get("name") or "").lower()
                    if name:
                        running_names.add(name)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            for svc in allowed:
                matched = any(svc in proc_name for proc_name in running_names)
                service_health[svc] = "healthy" if matched else "inactive"

        return TelemetryPointIn(
            machine_id=meta["id"],
            timestamp=datetime.now(UTC),
            cpu_pct=round(cpu_pct, 2),
            memory_pct=round(mem_pct, 2),
            disk_pct=round(disk_pct, 2),
            disk_io_mbps=disk_io_mbps,
            network_kbps=net_kbps,
            uptime_hours=uptime_hours,
            load_avg_1m=load_1m,
            temperature_c=temperature_c,
            process_count=process_count,
            service_health=service_health,
        )
