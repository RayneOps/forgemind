"""Bind a short-lived draft to the active owner, project, parent and exact form."""
import hashlib
import hmac
import json
import secrets
import time
from .contracts import Design

# Invalidate outstanding proposals after restart. Reviewed revisions stay in the DB.
_key = secrets.token_bytes(32)


def receipt(project: str, owner: str, parent: str | None, head: str | None, request: str,
            design: Design, spans: dict[str,str], issued: int) -> str:
    data = json.dumps([project,owner,parent,head,request,design.model_dump(),spans,issued],
                      sort_keys=True,allow_nan=False).encode()
    return hmac.new(_key,data,hashlib.sha256).hexdigest()


def valid(token: str, expected: str, issued: int) -> bool:
    return 0 <= time.time()-issued < 900 and hmac.compare_digest(token,expected)
