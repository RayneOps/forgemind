"""Configuration-scoped diagnostic metadata. Permissions never prove inference."""
import hashlib
import json
import os
import time
import httpx
from .gateway import endpoint, availability, GatewayError

_accepted: dict[str,float]={}


def accepted():
    _accepted[configuration()]=time.monotonic()


_verified: dict[str,float] = {}


def configuration() -> str:
    values = [os.getenv(k,"") for k in ("RAYNEOPS_AI_API_KEY","RAYNEOPS_AI_BASE_URL","RAYNEOPS_AI_CHAT_MODEL")]
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def verified() -> None:
    _verified[configuration()] = time.monotonic()


def diagnostic(probe: bool=False) -> dict:
    state = availability()
    status = dict(configured=state!="unconfigured", key=None, alias=None, state=state,
                  structured=time.monotonic()-_verified.get(configuration(),-1000)<600,
                  model=os.getenv("RAYNEOPS_AI_CHAT_MODEL") or "rayneops-gem",
                  accepted=time.monotonic()-_accepted.get(configuration(),-1000)<600,
                  inference="Unverified")
    if not probe or not status["configured"] or state=="cooldown":
        return status
    try:
        url = endpoint().removesuffix("chat/completions")+"models"
        headers = {"Authorization":"Bearer "+os.environ["RAYNEOPS_AI_API_KEY"].strip()}
        with httpx.stream("GET",url,headers=headers,trust_env=False,timeout=5,follow_redirects=False) as response:
            if response.status_code!=200:
                status.update(key=False if response.status_code in (401,403) else None,state="Unavailable")
                return status
            body = bytearray()
            start = time.monotonic()
            for chunk in response.iter_bytes(4096):
                body.extend(chunk)
                if len(body)>65536 or time.monotonic()-start>8:
                    raise ValueError
            names = [row["id"] for row in json.loads(body)["data"]]
            status.update(key=True,alias=(os.getenv("RAYNEOPS_AI_CHAT_MODEL") or "rayneops-gem") in names)
    except (GatewayError,httpx.HTTPError,KeyError,TypeError,ValueError,RecursionError):
        status.update(state="Unavailable")
    return status
