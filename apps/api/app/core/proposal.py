"""Offline examples and optional structured corroboration. Never trust model verdicts."""
from typing import Literal,Protocol
from pydantic import ValidationError
from .contracts import Design,Strict

class Draft(Strict):
    status:Literal["draft"]
    design:Design
    source_id:Literal["request"]
    spans:dict[str,str]

class Clarification(Strict):
    status:Literal["needs clarification","unsupported"]
    reason:str

class Provider(Protocol):
    def __call__(self,request:str,correction:bool)->str: ...

def corroborate(request:str,accepted:Design,provider:Provider)->Draft|Clarification:
    """Testable provider boundary. A provider may never change accepted constraints."""
    for retry in (False,True):
        try:
            raw=provider(request,retry)
            if len(raw)>12000:
                break
            try:
                return Clarification.model_validate_json(raw)
            except ValidationError:
                draft=Draft.model_validate_json(raw)
            if (draft.design!=accepted or set(draft.spans)!=set(accepted.model_dump())
                or any(not span or span not in request for span in draft.spans.values())):
                break
            return draft
        except ValidationError:
            continue
        except TimeoutError:
            break
    return Clarification(status="needs clarification",reason="Check the accepted form. Provider data could not be confirmed.")
