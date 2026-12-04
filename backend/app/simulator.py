"""Deterministic scenario estimates based on current telemetry and explicit assumptions."""


def compare(machine: dict, intervention: str, workload_reduction: float = 20) -> dict:
    current={key:float(machine.get(key) or 0) for key in ("cpu","memory","disk","latency")}
    reduction=max(0,min(60,float(workload_reduction)))/100
    options={
      "reduce_workload": {"title":"Reduce simulated workload","changes":{"cpu":reduction*.75,"memory":reduction*.45,"latency":reduction*.12},"assumption":"Workload reduction affects CPU, some memory use, and a smaller share of latency."},
      "add_memory": {"title":"Add hypothetical memory capacity","changes":{"memory":.18},"assumption":"More capacity reduces utilization by 18% relative; it does not reduce CPU, disk, or network load."},
      "move_workload": {"title":"Move a workload to a peer","changes":{"cpu":.28,"memory":.20,"latency":.15},"assumption":"A share of load moves to a peer with spare capacity; peer capacity is assumed available."},
      "tune_threshold": {"title":"Adjust an alert threshold","changes":{},"assumption":"Changes alert sensitivity only; resource measurements do not change."},
    }
    if intervention not in options: raise ValueError("Choose a listed intervention.")
    chosen=options[intervention]
    def outcome(changes):
        projected={k:round(v*(1-changes.get(k,0)),1) for k,v in current.items()}
        score=round(sum(max(0,projected[k]-limit) for k,limit in (("cpu",75),("memory",78),("disk",82),("latency",60)))/4,1)
        return {"projected":projected,"pressure_index":score}
    alternatives=[]
    for key,config in options.items():
        result=outcome(config["changes"])
        alternatives.append({"id":key,"title":config["title"],**result,"assumption":config["assumption"],"selected":key==intervention})
    return {"machine":machine.get("name"),"baseline":outcome({}),"scenarios":alternatives,
      "selected":next(item for item in alternatives if item["id"]==intervention),
      "method":"Pressure index is the average excess above illustrative CPU 75%, memory 78%, disk 82%, and latency 60 ms guide levels.",
      "uncertainty":"These are deterministic estimates from current utilization and stated assumptions, not observed outcomes.",
      "guardrail":"The simulator never connects to or changes the machine."}
