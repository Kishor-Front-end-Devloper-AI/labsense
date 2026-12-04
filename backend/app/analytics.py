"""Reproducible baseline training and explainable telemetry analysis."""
from __future__ import annotations

import json
import math
import random
import statistics
from datetime import datetime, timezone

from .database import connection


FEATURES = ("cpu", "memory", "disk", "latency")
MEANS = (50.0, 55.0, 48.0, 28.0)
SCALES = (28.0, 27.0, 30.0, 35.0)


def _sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-max(-30, min(30, x))))


def train_risk_model() -> dict:
    """Fit a tiny regularized logistic baseline to generated, threshold-labeled examples."""
    rng = random.Random(24061)
    examples = []
    for _ in range(800):
        load = rng.random()
        cpu = max(2, min(100, 18 + 75*load + rng.gauss(0, 12)))
        memory = max(5, min(100, 24 + 66*load + rng.gauss(0, 14)))
        disk = max(2, min(100, 25 + 60*load + rng.gauss(0, 16)))
        latency = max(1, 8 + 55*load + rng.gauss(0, 17))
        future_load=max(0.0,min(1.25,load+rng.gauss(0.025,0.10)))
        future_cpu=max(2,min(100,18+75*future_load+rng.gauss(0,12)))
        future_memory=max(5,min(100,24+66*future_load+rng.gauss(0,14)))
        future_disk=max(2,min(100,25+60*future_load+rng.gauss(0,16)))
        future_latency=max(1,8+55*future_load+rng.gauss(0,17))
        event = int(future_cpu > 90 or future_memory > 92 or future_disk > 95 or future_latency > 85)
        features = [1.0] + [(v-m)/s for v,m,s in zip((cpu,memory,disk,latency), MEANS, SCALES)]
        examples.append((features,event))
    weights = [0.0]*5
    rate, penalty = 0.12, 0.002
    for _ in range(550):
        grad = [0.0]*5
        for features,label in examples:
            error = _sigmoid(sum(a*b for a,b in zip(weights,features))) - label
            for j, value in enumerate(features): grad[j] += error*value/len(examples)
        for j in range(5): weights[j] -= rate*(grad[j] + (penalty*weights[j] if j else 0))
    metadata = {"features": list(FEATURES), "means": list(MEANS), "scales": list(SCALES),
      "weights": weights, "training_rows": len(examples), "label": "threshold-defined resource event within six hours",
      "data_source": "reproducibly generated synthetic examples; not real-world validation", "seed": 24061}
    with connection() as db:
        db.execute("INSERT INTO model_versions(name,version,metadata,trained_at) VALUES(?,?,?,?)",
          ("Resource event logistic baseline", "1.0.0", json.dumps(metadata), datetime.now(timezone.utc).isoformat()))
    return metadata


def latest_values(machine_id: str) -> dict | None:
    return rows("SELECT * FROM telemetry WHERE machine_id=? ORDER BY observed_at DESC LIMIT 1", (machine_id,))[0:1] or None


def risk_for(sample: dict, model: dict, cutoff: float = 0.58) -> dict:
    vals = [float(sample[key]) if sample.get(key) is not None else MEANS[i] for i,key in enumerate(FEATURES)]
    features = [1.0] + [(v-m)/s for v,m,s in zip(vals,MEANS,SCALES)]
    logit = sum(a*b for a,b in zip(model["weights"],features))
    probability = round(_sigmoid(logit), 3)
    quality = sum(sample.get(k) is not None for k in FEATURES)
    coverage = quality / len(FEATURES)
    maturity = min(1.0, max(0.0, float(sample.get("sample_count", 0))/12))
    confidence = round(min(0.94, 0.25 + 0.30*coverage + 0.40*maturity), 2)
    evidence = []
    for name,value,weight in zip(FEATURES,vals,model["weights"][1:]):
        contribution = weight*(value-MEANS[FEATURES.index(name)])/SCALES[FEATURES.index(name)]
        evidence.append({"signal":name,"value":round(value,1),"direction":"raises" if contribution>0 else "lowers",
          "contribution":round(contribution,3)})
    if confidence < cutoff:
        label = "Insufficient evidence"
    elif probability >= .68:
        label = "Elevated"
    elif probability >= .38:
        label = "Watch"
    else:
        label = "Low"
    return {"probability":probability,"label":label,"confidence":confidence,"abstained":confidence<cutoff,
      "event_window":"next six hours","important_signals":sorted(evidence,key=lambda x:abs(x["contribution"]),reverse=True)[:3],
      "limitation":"Synthetic training labels describe threshold events; this is not a validated failure prediction."}


def anomaly_flags(samples: list[dict], sensitivity: float = 3.5) -> list[dict]:
    if len(samples) < 8: return []
    flags=[]
    for metric in ("cpu","memory","disk","latency"):
        values=[float(s[metric]) for s in samples if s.get(metric) is not None]
        if len(values)<8: continue
        baseline=values[:-1] or values
        median=statistics.median(baseline)
        mad=statistics.median(abs(x-median) for x in baseline)
        scale=max(1.0,1.4826*mad)
        current=values[-1]
        score=(current-median)/scale
        if abs(score)>=sensitivity:
            flags.append({"metric":metric,"value":round(current,1),"baseline":round(median,1),
              "score":round(score,2),"direction":"above" if score>0 else "below",
              "explanation":f"Latest {metric} is {abs(score):.1f} robust deviations {('above' if score>0 else 'below')} its recent median."})
    return flags


def investigation(incident: dict, machine: dict, samples: list[dict], model: dict, cutoff: float = 0.58) -> dict:
    latest=samples[-1] if samples else {}
    prediction=risk_for({**latest,"sample_count":len(samples)},model,cutoff) if latest else None
    anomalies=anomaly_flags(samples)
    evidence=[]
    for flag in anomalies:
        evidence.append({"type":"observed deviation","signal":flag["metric"],"finding":flag["explanation"],"supports":True})
    if latest:
        for metric,limit in (("cpu",90),("memory",92),("disk",95),("latency",85)):
            value=float(latest.get(metric) or 0)
            if value>limit:
                evidence.append({"type":"threshold comparison","signal":metric,"finding":f"Current {metric} ({value:.1f}) is above the demo threshold ({limit}).","supports":True})
    if not evidence:
        evidence.append({"type":"data quality","signal":"recent samples","finding":"No strong outlier is present in the latest window; investigate workload and network context.","supports":False})
    hypotheses=[
      {"name":"Workload pressure","score":min(.9,.3+sum(1 for e in evidence if e["signal"] in ("cpu","memory"))*.22),"basis":"CPU and memory changes can coincide with heavier application demand.","missing":"Application-level workload detail"},
      {"name":"Storage bottleneck","score":.52 if any(e["signal"]=="disk" for e in evidence) else .24,"basis":"Disk pressure can slow several applications on the same machine.","missing":"Disk queue and process-level activity"},
      {"name":"Shared network delay","score":.50 if any(e["signal"]=="latency" for e in evidence) else .20,"basis":"A latency increase may involve this machine or a shared network path.","missing":"Peer-machine and switch-side observations"},
    ]
    hypotheses.sort(key=lambda item:item["score"],reverse=True)
    return {"incident":incident,"machine":machine,"evidence":evidence,"hypotheses":hypotheses,
      "prediction":prediction,"anomalies":anomalies,
      "next_steps":["Compare the timestamp with the class schedule or recent software changes.","Check whether nearby machines show the same signal.","Review the process or network counters on the affected machine before making a change."],
      "causality_note":"These observations and scores can prioritize investigation; they do not prove a root cause."}


def summarize_log(text: str) -> dict:
    import re
    normalized=re.sub(r"\b\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(?:\.\d+)?\b", "<timestamp>", text.lower())
    normalized=re.sub(r"\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b", "<address>", normalized)
    patterns={"memory pressure":r"out of memory|memory pressure|oom", "storage":r"disk|i/o error|filesystem|storage",
      "network":r"timeout|network|connection reset|dns", "application":r"exception|traceback|crash|segfault",
      "authentication":r"permission denied|unauthorized|authentication|login failed"}
    matches=[label for label,pattern in patterns.items() if re.search(pattern,normalized)]
    category=matches[0] if matches else "unclassified"
    keywords=sorted(set(re.findall(r"\b[a-z][a-z0-9_-]{3,}\b",normalized)))[:10]
    return {"normalized":normalized[:2000],"category":category,"matched_categories":matches,
      "keywords":keywords,"note":"Local pattern matching only; the category is a clue, not a diagnosis."}
