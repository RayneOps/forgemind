"""Cheap downstream nodes are pure projections of the exact bound jobs."""
from .assembly import Assembly
from .pcb import inspect_board

GRAPH={"loss":["circuit"],"thermal":["loss","thermal inputs"],"routing":["layout","nets"],
       "fit":["enclosure","board"],"package":["circuit","routing","fit","thermal"]}


def evaluate(a: Assembly, checks: dict, result: dict) -> dict:
    rows=[]
    def row(name,state,detail,required=True,margin=None,unit="",source="accepted geometry"):
        rows.append(dict(name=name,state=state,detail=detail,required=required,margin=margin,unit=unit,source=source))
    for key,c in checks.items():
        status=c["state"]
        if status=="completed":
            status="failed" if c.get("verdict") in ("fail","inconclusive") or c.get("numerical")=="inconclusive" else "passed"
        if status in ("waiting","queued","never run"):
            status="pending"
        if status=="unsupported":
            status="blocked"
        if key=="fit" and c.get("clearance_mm"):
            x,y,z=c["clearance_mm"]
            row(key,status,f"End {x:g}, side {y:g}, required {a.board.clearance:g} mm. Top {z:g} mm.",
                margin=min(x-a.board.clearance,y-a.board.clearance,z),unit="mm",source=checks["enclosure"].get("job"))
        else:
            row(key,status,c.get("logs") or "Awaiting engineering evidence",source=c.get("job") or "snapshot")
    if a.board:
        pcb=inspect_board(a)
        row("routing","passed" if pcb["verdict"]=="pass" else "failed",
            f"{len(pcb['air'])} airwires. "+", ".join(pcb["errors"]),source="board.1 · synthetic")
    job=checks.get("circuit",{}).get("job")
    watts=None
    if result.get("numerical")=="passed":
        m=result.get("metrics",{})
        watts=m.get("loss_W")
        if "power_mW" in m:
            watts=m["power_mW"]/1000
        if result.get("cases") and a.target:
            k=result.get("selected") or result.get("closest")
            cases=[c for c in result["cases"] if c["kOhm"]==k]
            if cases:
                worst=min(cases,key=lambda c:c["margin_V"])
                row("Q1","passed" if worst["margin_V"]>=0 else "failed",
                    f"{worst['V']:.6g} V at {a.target.at_ms:g} ms vs {a.target.lower_V:g}–{a.target.upper_V:g} V",
                    margin=worst["margin_V"],unit="V",source=job)
    if a.dc_band:
        band=a.dc_band
        limits=result.get("dc_range_V")
        if limits and result.get("output_net")=="OUT":
            margin=min(limits[0]-band.low,band.high-limits[1])
            row("DC output","passed" if margin>=0 else "failed",
                f"OUT {limits[0]:.6g}–{limits[1]:.6g} V vs {band.low:g}–{band.high:g} V",
                margin=margin,unit="V",source=job)
        else:
            row("DC output","blocked","Requires an OUT prediction")
    if a.parts:
        row("loss","passed" if watts is not None else "blocked",
            f"{watts:.8g} W nominal DC" if watts is not None else "Need a steady resistive solution",False,source=job)
    t=a.thermal
    estimate=None
    if watts is not None and t and t.ambient_C is not None and t.resistance_K_W is not None:
        estimate=t.ambient_C+watts*t.resistance_K_W
        margin=t.limit_C-estimate if t.limit_C is not None else None
        row("thermal","failed" if margin is not None and margin<0 else "passed",
            f"{estimate:.6g} °C · "+(f"limit {t.limit_C:g} °C" if margin is not None else "no threshold"),
            margin is not None,margin,"°C",job)
    else:
        row("thermal","blocked","Supply ambient °C, K/W and steady DC loss",bool(t and t.limit_C is not None))
    states={r["state"] for r in rows if r["required"]}
    overall=next((s for s in ("failed","stale","cancelled","blocked","running","pending") if s in states),
                 "passed" if states=={"passed"} else "blocked")
    return dict(version="system.1",dependencies=GRAPH,rows=rows,state=overall,loss_W=watts,temperature_C=estimate,
                scope="Educational checks only. One-way steady lumped estimate, no fields or measured validation.")
