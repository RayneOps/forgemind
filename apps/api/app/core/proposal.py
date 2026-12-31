"""Offline examples and optional structured corroboration. Never trust model verdicts."""
from typing import Literal,Protocol
from pydantic import Field, ValidationError
from .provenance import verify, INJECTION
from .contracts import Design,Strict

class Draft(Strict):
    status:Literal["draft"]
    design:Design
    source_id:Literal["request"]
    spans:dict[str,str]

class Clarification(Strict):
    status:Literal["needs clarification","unsupported"]
    reason:str = Field(min_length=1, max_length=500)

class Provider(Protocol):
    def __call__(self,request:str,correction:bool)->str: ...


def extract(request: str, provider: Provider) -> Draft | Clarification:
    if not 1 <= len(request.strip()) <= 2000 or INJECTION.search(request):
        return Clarification(status="unsupported", reason="Use only engineering quantities and constraints.")
    for correction in (False, True):
        try:
            raw = provider(request,correction)
            if len(raw.encode())>12000:
                break
            try:
                response = Clarification.model_validate_json(raw)
                return Clarification(status=response.status,reason="Check the model, units and required quantities.")
            except ValidationError:
                draft = Draft.model_validate_json(raw)
        except ValidationError:
            continue
        except TimeoutError:
            break
        try:
            verify(request,draft.design,draft.spans)
        except ValueError as exc:
            return Clarification(status="needs clarification",reason=f"Check {exc}. Quote each value with its role and units.")
        return draft
    return Clarification(status="needs clarification",reason="The gateway did not provide a valid structured draft.")


def corroborate(request: str, accepted: Design, provider: Provider) -> Draft | Clarification:
    draft = extract(request,provider)
    if isinstance(draft,Draft) and draft.design != accepted:
        return Clarification(status="needs clarification",reason="The draft differs from the reviewed form.")
    return draft
