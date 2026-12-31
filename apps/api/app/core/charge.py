"""Ideal SI charging model and independent reference at the requested instant."""
import math
from itertools import product
import numpy as np
from scipy.integrate import solve_ivp
from .contracts import Charge

def integrate(d: Charge,tau: float,refined: bool):
    scale=10 if refined else 1
    end=d.duration_ms/1000
    solution=solve_ivp(lambda t,v:(d.Vs-v)/tau,(0,end),[d.V0],dense_output=True,
        rtol=1e-8/scale,atol=1e-10/scale,max_step=tau/(200 if refined else 100))
    if not solution.success or solution.t[-1]!=end:
        raise ArithmeticError("Integration incomplete")
    samples=solution.sol(np.linspace(0,end,121))[0]
    value=float(solution.sol(d.at_ms/1000)[0])
    if not np.isfinite(samples).all() or not math.isfinite(value):
        raise ArithmeticError("Invalid sample")
    return value,samples.tolist()

def evaluate(d: Charge,k: float,i: int,a: int,b: int):
    r=k*1000*(1+a*d.tolerance_R)
    c=d.C*1e-6*(1+b*d.tolerance_C)
    tau=r*c
    v,trace=integrate(d,tau,False)
    fine,_=integrate(d,tau,True)
    ref=d.Vs+(d.V0-d.Vs)*math.exp(-d.at_ms/1000/tau)
    error=max(abs(v-fine),abs(ref-v),abs(ref-fine))
    margin=min(v-d.lower_V,d.upper_V-v)
    uncertain=error>1e-6 or min(abs(v-d.lower_V),abs(v-d.upper_V))<=1e-6
    outcome="inconclusive" if uncertain else "below" if v<d.lower_V else "above" if v>d.upper_V else "pass"
    return dict(case=i,kOhm=k,corner=[a,b],R_ohm=r,C_F=c,tau_s=tau,V=v,refined_V=fine,
                reference_V=ref,error_V=error,tolerance_V=1e-6,current_A=(d.Vs-v)/r,margin_V=margin,
                requirement="Q1",source="UP2-10.6",fixture="RC100",outcome=outcome,trace=trace)

def solve(d: Charge):
    cases=[]
    ranking=[]
    for k in d.R:
        group=[evaluate(d,k,i,a,b) for i,(a,b) in enumerate([(0,0),*product([-1,1],repeat=2)])]
        cases.extend(group)
        ranking.append((-min(item["margin_V"] for item in group),k))
    loss,k=min(ranking)
    unsure=any(item["outcome"]=="inconclusive" for item in cases)
    return dict(cases=cases,selected=None if unsure or loss>0 else k,closest=None if unsure else k,
        numerical="inconclusive" if unsure else "passed",verdict="inconclusive" if unsure else "fail" if loss>0 else "pass",
        settings="RK45 dense, rtol 1e-8 atol 1e-10 step ≤ RC/100. Repeat tolerances /10 and step /2. 121 uniform plot samples.")
