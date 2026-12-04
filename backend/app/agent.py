"""Opt-in collector: only aggregate operating-system metrics are sent to LabSense."""
from __future__ import annotations

import argparse
import getpass
import os
import platform
import time
import urllib.error
import urllib.request
import json


def snapshot(name: str, room: str="Local computer") -> dict:
    try: import psutil
    except ImportError as exc: raise SystemExit("Install the optional collector package with: python -m pip install psutil") from exc
    disk=psutil.disk_usage("/")
    net=psutil.net_io_counters()
    io=psutil.disk_io_counters()
    return {"machine_name":name,"room":room,"os":f"{platform.system()} {platform.release()}",
      "cpu":psutil.cpu_percent(interval=1),"memory":psutil.virtual_memory().percent,"disk":disk.percent,
      "network_rx":net.bytes_recv,"network_tx":net.bytes_sent,"latency":None,"uptime":time.time()-psutil.boot_time(),
      "disk_read":io.read_bytes if io else 0,"disk_write":io.write_bytes if io else 0,"source":"local-agent"}


def run(api: str, name: str, room: str, interval: int, token: str) -> None:
    endpoint=api.rstrip("/")+"/api/telemetry/ingest"
    print(f"Collecting aggregate metrics for {name}; destination: {endpoint}. Press Ctrl+C to stop.")
    while True:
        body=json.dumps(snapshot(name,room)).encode()
        request=urllib.request.Request(endpoint,data=body,headers={"Content-Type":"application/json","X-Agent-Token":token},method="POST")
        try:
            with urllib.request.urlopen(request,timeout=10) as response: print(response.read().decode())
        except (urllib.error.URLError,TimeoutError) as exc: print(f"Snapshot not sent: {exc}")
        time.sleep(interval)


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api",default="http://127.0.0.1:8000")
    parser.add_argument("--name",default=platform.node() or "Local computer")
    parser.add_argument("--room",default="Local computer")
    parser.add_argument("--interval",type=int,default=60)
    parser.add_argument("--token",default=os.getenv("LABSENSE_AGENT_TOKEN"),help="Device token; if omitted, it is requested privately when the collector starts.")
    args=parser.parse_args()
    if args.interval<15: parser.error("--interval must be at least 15 seconds")
    token=args.token or getpass.getpass("One-time device token: ")
    if not token.strip(): parser.error("A device token is required.")
    run(args.api,args.name,args.room,args.interval,token.strip())


if __name__=="__main__": main()
