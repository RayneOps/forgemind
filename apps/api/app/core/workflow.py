"""Order the fixed execution stages. Failed prerequisites block dependent operations."""
from graphlib import TopologicalSorter
from typing import Callable

def stages(graph:dict[str,tuple[str,...]],actions:dict[str,Callable[[],None]],states:dict[str,str]):
    order=tuple(TopologicalSorter(graph).static_order())
    if set(order)!=set(actions):
        raise ValueError("Missing stage implementation")
    failure=None
    for name in order:
        if any(states[key]!="completed" for key in graph[name]):
            states[name]="dependency_failed"
            continue
        try:
            actions[name]()
            states[name]="completed"
        except Exception as exc:
            states[name]="failed"
            failure=exc
    if failure:
        raise failure
