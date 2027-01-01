# Local drafting

## Sprints 5–9

The network action carries typed topology, ordered resistance values, reference and units. The server corroborates source quantities and reconstructs topology. No generated commands or citations. Live inference remains unverified. [Walkthrough and limits](SPRINTS_5_9.md)


## Sprint 4

The connected builder reads RAYNEOPS_AI_CHAT_MODEL with rayneops-gem as the default. Choose Offline for local deterministic actions. Selecting Gateway requests a structured action plan with accepted assembly facts, selected view and source text. Each action must refer to a supported operation and verifiable source quantities. No silent fallback. Settings can request GET /v1/models. This proves visibility only. The time of the last valid structured response is cached in memory for ten minutes under a configuration fingerprint. Live inference remains unverified. Use the isolated synthetic HTTP test in tests/engineering/builder_journey.py via pytest tests/engineering/test_builder.py. Do not route real requests without separate eligibility, cost and owner approval.

For an explicitly configured private API, review the resolved database first as described in [local setup](SPRINT_4.md). From apps/api use `python -m uvicorn main:app --env-file .env --host 127.0.0.1 --port 8000`. No global dotenv imports.


ForgeMind starts offline. The assistant accepts explicit template and single-target instructions locally. In Experiments choose RayneOps Gateway and Extract draft to request a structured design. Review spans and defaults, resolve conflicts, confirm, then generate. Changing the form invalidates approval. The backend checks owner, project, model head, parent, timestamp and signed content. The receipt lives for 15 minutes and expires on API restart. No model output runs as code. Task planning stays local.

Only configure apps/api/.env. Preserve the local SECRET_KEY, DATABASE_URL and CORE_STORE. Use a dedicated development application key issued by the Gateway. Do not use admin credentials, provider credentials or cookies.

```dotenv
RAYNEOPS_AI_BASE_URL=http://127.0.0.1:4100/v1
RAYNEOPS_AI_API_KEY=
RAYNEOPS_AI_CHAT_MODEL=rayneops-gem
```

Leave the key empty for this demo. The only web variable here is NEXT_PUBLIC_API_URL=http://127.0.0.1:8000/api in apps/web/.env.local. Uvicorn loads dotenv explicitly. No worker dotenv import. Worker environment is limited to OS paths and numerical controls. The API filters ALLOWED_ORIGINS to exact http loopback port 3000 entries. Only CORE_BROWSER_TEST=1 adds 127.0.0.1 port 3127.

## Status

Offline uses deterministic forms. Gateway configured means a loopback /v1 endpoint and nonempty key. Live unverified means no inference or account eligibility was established. Unavailable includes missing configuration, cooldown and failed requests. Redirects, consumer fallback and web/API ports are excluded. Mock verified describes a test result only. The sibling checkout exposes chat completions and JSON response format. No running live service was verified.

With port 4100 free, from the root run

```powershell
$env:MOCK_PORT="4100"
python -m pytest tests/engineering/test_gateway.py -q
Remove-Item Env:MOCK_PORT
```

The test starts a private HTTP server, checks the authenticated POST path and body, returns a synthetic structured response through the real transport, then shuts down. It never uses a real key. Additional tests use doubles for corrections, timeouts, cooldown, redirects and malformed results. Never include prompts or keys in diagnostic captures.
