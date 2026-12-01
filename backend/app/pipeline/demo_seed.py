from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from typing import Any

from app.schemas.domain import TelemetryPointIn


def build_demo_lab_spec() -> dict[str, Any]:
    return {
        "id": "lab-cs-201",
        "name": "CS Teaching Lab 201 — Ada Lovelace Wing",
        "location": "Engineering Block B, Floor 2",
        "description": "40-seat undergraduate systems, compiler, and GPU computing lab with shared NAS storage and campus license server.",
        "subnet_cidr": "10.24.201.0/24",
        "data_source": "demo",
    }


def build_demo_machines_spec() -> list[dict[str, Any]]:
    return [
        {
            "id": "ws-201-01",
            "hostname": "ws-201-01.lab.edu",
            "role": "student_workstation",
            "os_name": "Ubuntu 24.04 LTS",
            "cpu_model": "Intel Core i7-13700",
            "cpu_cores": 16,
            "total_memory_gb": 32.0,
            "total_disk_gb": 512.0,
            "ip_address": "10.24.201.11",
            "switch_port": "SW-201-A:Gi1/0/1",
            "configuration_json": {"watched_services": ["dockerd", "sshd"], "seat_zone": "Row A"},
        },
        {
            "id": "ws-201-02",
            "hostname": "ws-201-02.lab.edu",
            "role": "student_workstation",
            "os_name": "Ubuntu 24.04 LTS",
            "cpu_model": "Intel Core i7-13700",
            "cpu_cores": 16,
            "total_memory_gb": 32.0,
            "total_disk_gb": 512.0,
            "ip_address": "10.24.201.12",
            "switch_port": "SW-201-A:Gi1/0/2",
            "configuration_json": {"watched_services": ["dockerd", "sshd"], "seat_zone": "Row A"},
        },
        {
            "id": "ws-201-03",
            "hostname": "ws-201-03.lab.edu",
            "role": "student_workstation",
            "os_name": "Windows 11 Education",
            "cpu_model": "Intel Core i7-13700",
            "cpu_cores": 16,
            "total_memory_gb": 32.0,
            "total_disk_gb": 512.0,
            "ip_address": "10.24.201.13",
            "switch_port": "SW-201-A:Gi1/0/3",
            "configuration_json": {"watched_services": ["lab-agent"], "seat_zone": "Row A"},
        },
        {
            "id": "ws-201-04",
            "hostname": "ws-201-04.lab.edu",
            "role": "student_workstation",
            "os_name": "Ubuntu 24.04 LTS",
            "cpu_model": "Intel Core i7-12700",
            "cpu_cores": 12,
            "total_memory_gb": 16.0,
            "total_disk_gb": 512.0,
            "ip_address": "10.24.201.14",
            "switch_port": "SW-201-A:Gi1/0/4",
            "configuration_json": {"watched_services": ["dockerd", "clangd"], "seat_zone": "Row B (Memory Leak Scenario)"},
        },
        {
            "id": "ws-201-06",
            "hostname": "ws-201-06.lab.edu",
            "role": "student_workstation",
            "os_name": "Ubuntu 24.04 LTS",
            "cpu_model": "Intel Core i7-12700",
            "cpu_cores": 12,
            "total_memory_gb": 16.0,
            "total_disk_gb": 256.0,
            "ip_address": "10.24.201.16",
            "switch_port": "SW-201-B:Gi1/0/6",
            "configuration_json": {"watched_services": ["nfs-client", "sshd"], "seat_zone": "Row B (Disk & NAS Contention)"},
        },
        {
            "id": "gpu-201-01",
            "hostname": "gpu-201-01.lab.edu",
            "role": "gpu_compute",
            "os_name": "Ubuntu 24.04 LTS",
            "cpu_model": "AMD Ryzen 9 7950X",
            "cpu_cores": 32,
            "total_memory_gb": 64.0,
            "total_disk_gb": 2048.0,
            "ip_address": "10.24.201.21",
            "switch_port": "SW-201-B:Gi1/0/21",
            "configuration_json": {"watched_services": ["slurm-node", "dockerd"], "rack": "Compute Rack 1"},
        },
        {
            "id": "gpu-201-02",
            "hostname": "gpu-201-02.lab.edu",
            "role": "gpu_compute",
            "os_name": "Ubuntu 24.04 LTS",
            "cpu_model": "AMD Ryzen 9 7950X",
            "cpu_cores": 32,
            "total_memory_gb": 64.0,
            "total_disk_gb": 2048.0,
            "ip_address": "10.24.201.22",
            "switch_port": "SW-201-B:Gi1/0/22",
            "configuration_json": {"watched_services": ["slurm-node", "dockerd"], "rack": "Compute Rack 1 (Thermal Spike)"},
        },
        {
            "id": "nas-201-01",
            "hostname": "nas-201-01.lab.edu",
            "role": "shared_nas",
            "os_name": "Debian 12 Storage",
            "cpu_model": "Intel Xeon E-2388G",
            "cpu_cores": 16,
            "total_memory_gb": 64.0,
            "total_disk_gb": 8192.0,
            "ip_address": "10.24.201.5",
            "switch_port": "SW-201-CORE:Te1/0/1",
            "configuration_json": {"watched_services": ["nfs-kernel-server", "smbd"], "rack": "Core Closet"},
        },
        {
            "id": "lic-201-01",
            "hostname": "lic-201-01.lab.edu",
            "role": "license_server",
            "os_name": "Rocky Linux 9",
            "cpu_model": "Intel Xeon E-2336",
            "cpu_cores": 12,
            "total_memory_gb": 32.0,
            "total_disk_gb": 512.0,
            "ip_address": "10.24.201.6",
            "switch_port": "SW-201-CORE:Te1/0/2",
            "configuration_json": {"watched_services": ["flexnet-daemon", "chronyd"], "rack": "Core Closet"},
        },
    ]


def generate_demo_dataset(anchor_time: datetime | None = None) -> tuple[list[TelemetryPointIn], list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Generate deterministic 24-hour (48 x 30m intervals) telemetry + logs + confirmed/inferred topology links.
    Deliberately includes 2 missing-value cells, 1 duplicate timestamp, and 1 out-of-range spike
    so the DataQualityLog accurately reflects real pipeline sanitization.
    """
    end_ts = (anchor_time or datetime.now(UTC)).replace(minute=0, second=0, microsecond=0)
    steps = 48
    start_ts = end_ts - timedelta(minutes=30 * (steps - 1))

    machines = build_demo_machines_spec()
    telemetry: list[TelemetryPointIn] = []
    logs: list[dict[str, Any]] = []

    for m_idx, m in enumerate(machines):
        mid = m["id"]
        for step in range(steps):
            ts = start_ts + timedelta(minutes=30 * step)
            phase = (step / steps) * 2.0 * math.pi
            diurnal = max(0.0, math.sin(phase - 0.8))  # higher daytime class load
            wave = math.sin(step * 0.7 + m_idx) * 3.5

            # Baseline healthy curves
            cpu = 18.0 + diurnal * 26.0 + wave
            mem = 38.0 + diurnal * 14.0 + math.cos(step * 0.3 + m_idx) * 2.5
            disk = 44.0 + m_idx * 2.1 + (step * 0.015)
            disk_io = 9.0 + diurnal * 14.0 + abs(math.sin(step + m_idx)) * 4.0
            net_kbps = 320.0 + diurnal * 540.0 + abs(wave) * 35.0
            uptime_hours = 112.0 + step * 0.5
            temp_c: float | None = 44.0 + diurnal * 11.0 + abs(wave) * 0.7
            proc_count = int(112 + diurnal * 45)
            service_health = {svc: "healthy" for svc in m["configuration_json"].get("watched_services", [])}

            if m["os_name"].startswith("Windows"):
                # Simulate unavailable sensor temperature on Windows workstation
                temp_c = None

            # Scenario 1: ws-201-04 monotonic memory leak + swap escalation in final 12 intervals
            if mid == "ws-201-04":
                if step >= 32:
                    prog = step - 32
                    mem = min(95.4, 52.0 + prog * 2.85)
                    cpu = 34.0 + min(26.0, prog * 1.4)
                    disk_io = 18.0 + prog * 9.5
                    proc_count = 148 + prog * 7
                    if step in {38, 41, 44, 46, 47}:
                        logs.append(
                            {
                                "machine_id": mid,
                                "timestamp": ts,
                                "raw_message": f"kernel: Memory cgroup out of memory risk: swap allocation spike on {mid} pid={4200 + step} rss=94%",
                                "severity": "critical" if step >= 45 else "warning",
                            }
                        )

            # Scenario 2: gpu-201-02 sustained compute & thermal spike in last 10 intervals
            elif mid == "gpu-201-02":
                if step >= 37:
                    prog = step - 37
                    cpu = min(97.2, 83.0 + prog * 1.45)
                    mem = 64.0 + prog * 1.1
                    temp_c = min(91.5, 76.0 + prog * 1.65)
                    net_kbps = 620.0 + prog * 40.0
                    proc_count = 190 + prog * 4
                    if step in {40, 43, 45, 47}:
                        logs.append(
                            {
                                "machine_id": mid,
                                "timestamp": ts,
                                "raw_message": f"thermal_zone0: CPU package temperature {temp_c:.1f}C exceeding threshold, clock throttle active on {mid}",
                                "severity": "error" if step >= 45 else "warning",
                            }
                        )

            # Scenario 3: ws-201-06 + nas-201-01 correlated disk I/O & storage contention in last 8 intervals
            elif mid == "ws-201-06":
                disk = 84.5 + step * 0.14
                if step >= 39:
                    prog = step - 39
                    disk = min(93.8, 89.2 + prog * 0.55)
                    disk_io = 128.0 + prog * 18.0
                    net_kbps = 1950.0 + prog * 140.0
                    cpu = 58.0 + prog * 2.2
                    if step in {41, 44, 46, 47}:
                        logs.append(
                            {
                                "machine_id": mid,
                                "timestamp": ts,
                                "raw_message": f"nfs-client: high iowait latency 284ms communicating with shared storage 10.24.201.5 on {mid}",
                                "severity": "error" if step >= 45 else "warning",
                            }
                        )

            elif mid == "nas-201-01":
                disk = 73.2 + step * 0.04
                if step >= 39:
                    prog = step - 39
                    disk_io = 215.0 + prog * 22.0
                    net_kbps = 4200.0 + prog * 260.0
                    cpu = 61.0 + prog * 2.4
                    if step in {42, 45, 47}:
                        logs.append(
                            {
                                "machine_id": mid,
                                "timestamp": ts,
                                "raw_message": "nfs-kernel-server: write queue congestion nvme0n1 iowait threshold exceeded from 10.24.201.16",
                                "severity": "warning",
                            }
                        )

            # Scenario 4: lic-201-01 transient daemon stall around steps 28-35, then partially recovered
            elif mid == "lic-201-01":
                if 28 <= step <= 35:
                    cpu = 74.0 + (step - 28) * 1.8
                    net_kbps = 1600.0
                    service_health["flexnet-daemon"] = "degraded"
                    if step in {30, 33}:
                        logs.append(
                            {
                                "machine_id": mid,
                                "timestamp": ts,
                                "raw_message": f"systemd[1]: flexnet-daemon service checkout timeout, daemon restarted on {mid}",
                                "severity": "warning",
                            }
                        )
                elif step >= 45:
                    service_health["flexnet-daemon"] = "degraded"
                    net_kbps = 1480.0
                    logs.append(
                        {
                            "machine_id": mid,
                            "timestamp": ts,
                            "raw_message": "flexnet-daemon: license checkout retry timeout from subnet 10.24.201.0",
                            "severity": "warning",
                        }
                    )

            # Benign routine logs on healthy machines
            if mid in {"ws-201-01", "ws-201-02", "gpu-201-01"} and step in {12, 36}:
                logs.append(
                    {
                        "machine_id": mid,
                        "timestamp": ts,
                        "raw_message": f"systemd[1]: Completed scheduled classroom container image verification on {mid}",
                        "severity": "info",
                    }
                )

            load_1m = round((cpu / 100.0) * (m["cpu_cores"] * 0.42), 2)

            # Deliberate realistic data quality artifacts on early benign timestamps
            cpu_val: float | None = round(cpu, 2)
            mem_val: float | None = round(mem, 2)
            if mid == "ws-201-01" and step == 5:
                cpu_val = None  # missing cell to test imputation
            if mid == "ws-201-02" and step == 10:
                mem_val = 104.2  # minor sensor spike > 100% to test outlier clipping

            telemetry.append(
                TelemetryPointIn(
                    machine_id=mid,
                    timestamp=ts,
                    cpu_pct=cpu_val,
                    memory_pct=mem_val,
                    disk_pct=round(disk, 2),
                    disk_io_mbps=round(disk_io, 2),
                    network_kbps=round(net_kbps, 2),
                    uptime_hours=round(uptime_hours, 2),
                    load_avg_1m=load_1m,
                    temperature_c=round(temp_c, 1) if temp_c is not None else None,
                    process_count=proc_count,
                    service_health=service_health,
                )
            )

            # Inject 1 exact duplicate timestamp row to verify duplicate collapsing
            if mid == "ws-201-03" and step == 14:
                telemetry.append(
                    TelemetryPointIn(
                        machine_id=mid,
                        timestamp=ts,
                        cpu_pct=round(cpu, 2),
                        memory_pct=round(mem, 2),
                        disk_pct=round(disk, 2),
                        disk_io_mbps=round(disk_io, 2),
                        network_kbps=round(net_kbps, 2),
                        uptime_hours=round(uptime_hours, 2),
                        load_avg_1m=load_1m,
                        temperature_c=None,
                        process_count=proc_count,
                        service_health=service_health,
                    )
                )

    confirmed_topology = [
        # Confirmed physical switch edges
        {
            "source_node_id": "sw-201-a",
            "target_node_id": "ws-201-01",
            "source_type": "switch",
            "target_type": "machine",
            "relationship_type": "subnet_switch",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Configured access switch port SW-201-A:Gi1/0/1 on VLAN 201.",
        },
        {
            "source_node_id": "sw-201-a",
            "target_node_id": "ws-201-02",
            "source_type": "switch",
            "target_type": "machine",
            "relationship_type": "subnet_switch",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Configured access switch port SW-201-A:Gi1/0/2 on VLAN 201.",
        },
        {
            "source_node_id": "sw-201-a",
            "target_node_id": "ws-201-03",
            "source_type": "switch",
            "target_type": "machine",
            "relationship_type": "subnet_switch",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Configured access switch port SW-201-A:Gi1/0/3 on VLAN 201.",
        },
        {
            "source_node_id": "sw-201-a",
            "target_node_id": "ws-201-04",
            "source_type": "switch",
            "target_type": "machine",
            "relationship_type": "subnet_switch",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Configured access switch port SW-201-A:Gi1/0/4 on VLAN 201.",
        },
        {
            "source_node_id": "sw-201-b",
            "target_node_id": "ws-201-06",
            "source_type": "switch",
            "target_type": "machine",
            "relationship_type": "subnet_switch",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Configured access switch port SW-201-B:Gi1/0/6 on VLAN 201.",
        },
        {
            "source_node_id": "sw-201-b",
            "target_node_id": "gpu-201-01",
            "source_type": "switch",
            "target_type": "machine",
            "relationship_type": "subnet_switch",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Configured compute rack port SW-201-B:Gi1/0/21.",
        },
        {
            "source_node_id": "sw-201-b",
            "target_node_id": "gpu-201-02",
            "source_type": "switch",
            "target_type": "machine",
            "relationship_type": "subnet_switch",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Configured compute rack port SW-201-B:Gi1/0/22.",
        },
        {
            "source_node_id": "sw-201-a",
            "target_node_id": "nas-201-01",
            "source_type": "switch",
            "target_type": "resource",
            "relationship_type": "shared_nas",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Confirmed NFS/SMB mount configuration between Row A/B workstations and nas-201-01.",
        },
        {
            "source_node_id": "sw-201-b",
            "target_node_id": "nas-201-01",
            "source_type": "switch",
            "target_type": "resource",
            "relationship_type": "shared_nas",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Confirmed NFS mount dependency between Row B / GPU rack and nas-201-01.",
        },
        {
            "source_node_id": "sw-201-a",
            "target_node_id": "lic-201-01",
            "source_type": "switch",
            "target_type": "resource",
            "relationship_type": "license_dependency",
            "epistemic_status": "confirmed",
            "confidence": 1.0,
            "evidence_summary": "Configured campus CAD/compiler FlexNet license endpoint.",
        },
    ]

    return telemetry, logs, confirmed_topology
