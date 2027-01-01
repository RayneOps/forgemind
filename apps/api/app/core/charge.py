"""Ideal SI charging model and independent reference at the requested instant."""
import math
from typing import NamedTuple
from .rc_batch import integrate_batch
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

SCALAR = "rc_scalar.v1"
BATCH = "rc_batch.v1"
SETTINGS = "rk45.v1"


class Case(NamedTuple):
    k: float
    i: int
    a: int
    b: int
    r: float
    c: float

    @property
    def tau(self) -> float:
        return self.r * self.c


def parameters(d: Charge, k: float, i: int, a: int, b: int) -> Case:
    return Case(k, i, a, b, k * 1000 * (1 + a * d.tolerance_R),
                d.C * 1e-6 * (1 + b * d.tolerance_C))


def scalar(d: Charge, case: Case) -> tuple[float, float, list[float]]:
    value, trace = integrate(d, case.tau, False)
    refined, _ = integrate(d, case.tau, True)
    return value, refined, trace


def assess(d: Charge, case: Case, v: float, fine: float, trace: list[float]) -> dict:
    k, i, a, b, r, c = case
    tau = case.tau
    ref=d.Vs+(d.V0-d.Vs)*math.exp(-d.at_ms/1000/tau)
    error=max(abs(v-fine),abs(ref-v),abs(ref-fine))
    margin=min(v-d.lower_V,d.upper_V-v)
    uncertain=error>1e-6 or min(abs(v-d.lower_V),abs(v-d.upper_V))<=1e-6
    outcome="inconclusive" if uncertain else "below" if v<d.lower_V else "above" if v>d.upper_V else "pass"
    return dict(case=i,kOhm=k,corner=[a,b],R_ohm=r,C_F=c,tau_s=tau,V=v,refined_V=fine,
                reference_V=ref,error_V=error,tolerance_V=1e-6,current_A=(d.Vs-v)/r,margin_V=margin,
                requirement="Q1",source="UP2-10.6",fixture="RC100",outcome=outcome,trace=trace)

def evaluate(d: Charge, k: float, i: int, a: int, b: int) -> dict:
    case = parameters(d, k, i, a, b)
    return assess(d, case, *scalar(d, case))


def solve(d: Charge, solver: str = SCALAR) -> dict:
    corners = [(0, 0), *product([-1, 1], repeat=2)]
    inputs = [parameters(d, k, i, a, b) for k in d.R for i, (a, b) in enumerate(corners)]
    if solver == SCALAR:
        values = [scalar(d, case) for case in inputs]
    elif solver == BATCH:
        values = integrate_batch(d, [case.tau for case in inputs])
    else:
        raise ValueError("Unknown RC solver")
    cases = [assess(d, case, *row) for case, row in zip(inputs, values, strict=True)]
    return rank(d, cases, solver)


def rank(d: Charge, cases: list[dict], solver: str) -> dict:
    ranking = [(-min(c["margin_V"] for c in cases if c["kOhm"] == k), k) for k in d.R]
    loss,k=min(ranking)
    unsure=any(item["outcome"]=="inconclusive" for item in cases)
    return dict(cases=cases,selected=None if unsure or loss>0 else k,closest=None if unsure else k,
        numerical="inconclusive" if unsure else "passed",verdict="inconclusive" if unsure else "fail" if loss>0 else "pass",
        solver_version=solver, settings_version=SETTINGS,
        settings="RK45 rtol 1e-8 atol 1e-10 step <= " + ("min(RC)" if solver == BATCH else "RC")
                 + "/100. Repeat tolerances /10 and step /2. Exact measurement, 121 plot samples.")
