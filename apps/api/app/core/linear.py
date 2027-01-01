"""Dirichlet nodal analysis. V, A, W and seconds internally. Geometry is never an input."""
from collections import Counter
from itertools import product
from .assembly import Assembly, PARTS
from .contracts import Linear, Branch


def compile_network(a: Assembly) -> Linear:
    if a.target:
        raise ValueError("Remove the RC selection target before linear analysis.")
    pins={p.pin:p.net for p in a.pins}
    for part in a.parts:
        for role in PARTS[part.kind][1]:
            if part.ref+"."+role not in pins:
                raise ValueError("Disconnected pin "+part.ref+"."+role)
    source=[p for p in a.parts if p.kind=="source"]
    ground=[pins[p.ref+".0"] for p in a.parts if p.kind=="ground"]
    if len(source)!=1 or len(ground)!=1:
        raise ValueError("Need one ground and one source. Conflicting sources are unsupported.")
    v=source[0]
    if pins[v.ref+".-"]!=ground[0]:
        raise ValueError("Reference must meet source return")
    counts=Counter(pins.values())
    for name,count in counts.items():
        if count<2:
            raise ValueError("Isolated terminal on "+name)
    branches=[]
    for p in sorted(a.parts,key=lambda p:p.ref):
        if p.kind in ("source","connector","ground"):
            continue
        if len(p.values)!=1:
            raise ValueError("Select one nominal value per branch")
        branches.append(Branch(ref=p.ref,kind=p.kind,value=p.values[0],tolerance=p.tolerance,
                               a=pins[p.ref+".1"],b=pins[p.ref+".2"]))
    if any(c.net not in {n for b in branches for n in (b.a,b.b)} for c in a.pins):
        raise ValueError("Floating connector or isolated source")
    return Linear(branches=branches,high=pins[v.ref+".+"],ground=ground[0],source=v.ref,
                  volts=v.values[0],duration_ms=a.duration_ms)


def solve(d: Linear) -> dict:
    import numpy as np
    nodes=sorted({n for b in d.branches for n in (b.a,b.b)}-{d.ground,d.high})
    labels=nodes+[d.high,d.ground]
    n=len(nodes)
    matrix=np.zeros((len(d.branches),len(labels)))
    for i,b in enumerate(d.branches):
        matrix[i,labels.index(b.a)]=1
        matrix[i,labels.index(b.b)]=-1
    base=matrix[:,:n]
    fixed=matrix[:,n]*d.volts
    def dc(signs):
        signs=iter(signs)
        conductance=np.array([0. if b.kind=="capacitor" else
            1/(1000*b.value*(1+(next(signs) if b.tolerance else 0)*b.tolerance)) for b in d.branches])
        g=(base.T*conductance)@base
        rhs=-base.T@(conductance*fixed)
        if n and np.linalg.cond(g)>1e12:
            raise ValueError("Ill-conditioned conductance matrix")
        x=np.linalg.solve(g,rhs) if n else np.array([])
        currents=conductance*(base@x+fixed)
        error=float(np.max(np.abs(base.T@currents),initial=0))
        if not np.isfinite(x).all() or error>1e-9:
            raise ValueError("KCL residual above 1 nA")
        return x,currents,g,rhs,error
    k=sum(bool(b.tolerance) and b.kind!="capacitor" for b in d.branches)
    x,i,g,rhs,error=dc([0]*k)
    nodes_v=dict(zip(labels,map(float,[*x,d.volts,0])))
    out="OUT" if "OUT" in labels else labels[0]
    currents={b.ref:float(j) for b,j in zip(d.branches,i)}
    currents[d.source]=-float(matrix[:,n]@i)
    power={b.ref:float(j*drop) for b,j,drop in zip(d.branches,i,base@x+fixed)}
    loss=sum(power.values())
    power[d.source]=d.volts*currents[d.source]
    if abs(sum(power.values()))>1e-8*max(1,loss):
        raise ValueError("Power balance failed")
    outputs=[float([*dc(s)[0],d.volts,0][labels.index(out)]) for s in product((-1,1),repeat=k)]
    trace=[]
    caps=np.array([b.value*1e-6 if b.kind=="capacitor" else 0 for b in d.branches])
    if caps.any():
        # Grounded shunts, initially uncharged. Eliminate algebraic nodes.
        from scipy.linalg import expm
        c=np.diag((base.T*caps)@base)
        dyn=np.where(c>0)[0]
        alg=np.where(c==0)[0]
        lift=np.eye(n)[:,dyn]
        if len(alg):
            lift[alg]=-np.linalg.solve(g[np.ix_(alg,alg)],g[np.ix_(alg,dyn)])
        rate=-(g@lift)[dyn]/c[dyn,None]
        step=expm(rate*d.duration_ms/100000)
        half=expm(rate*d.duration_ms/200000)
        delta=-x[dyn]
        refined=delta.copy()
        for m in range(101):
            row=x+lift@delta
            if not np.isfinite(row).all() or not np.allclose(delta,refined,atol=1e-8,rtol=1e-7):
                raise ValueError("Transient refinement failed")
            trace.append([d.duration_ms*m/100,float([*row,d.volts,0][labels.index(out)])])
            delta=step@delta
            refined=half@(half@refined)
    return dict(model_id=d.model_id,solver_version="linear.v1",settings_version="expm.1",
                numerical="passed",verdict="not evaluated",nodes_V=nodes_v,current_A=currents,power_W=power,
                output_net=out,metrics=dict(output_V=nodes_v[out],loss_W=loss),trace_ms_V=trace,
                residual_A=error,dc_range_V=[min(outputs),max(outputs)],corners=len(outputs))
