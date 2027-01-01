# Local file review

Read-only inventory at 8b101c5. No deletions or moves. SHA-256 comparison against tools/forgemind_sprint2, excluding caches.

| Recommendation | Material |
|---|---|
| Retain | Product under apps, tests, migrations, docs and reviewed synthetic evidence. Keep sanitised .env.example templates. |
| Optional archive outside checkout after review | Root RC_Demo.html, generate.py, ideal_parts.csv, report.py and six examples/*.json match preview. forge_sprint/models.py, __init__.py and __main__.py match preview/forge_sprint. rc_batch.py matches rc_benchmark. Keep the references available until the older benchmark is no longer needed. |
| Investigate before moving | Root CODEX.md, benchmark.py, tests.log, forge_sprint/gateway.py and solver.py differ. results.txt and test_sprint.py have no direct same-name match. The local tools packages have additional bridges, checks, standalone output and READMEs. Reference scripts import each other. Product modules do not import these packages. No blanket ignores for examples, tools or source. |
| Private runtime | Nested .env files, private stores, uploads, temporary builds, database sidecars, profiles and coverage. Only the local root tests.log is ignored among the duplicate reference outputs. |

Tracked sensitive path identified by name only: apps/api/forgemind.db. Ignore rules cannot remove it from Git. Owner only, optional: stop all writers, make a private backup including sidecars and associated private storage, verify the backup in an isolated environment and confirm the original is safe. Then the owner can run `git rm --cached -- apps/api/forgemind.db` to remove only the index entry, check status and commit separately. This does not remove copies in history or other checkouts. Review prior exposure privately and rotate affected credentials if warranted. Never publish the backup.


## Reproduce the ignore audit

From the repository root run

```powershell
git --no-optional-locks ls-files -- apps/api/forgemind.db
git --no-optional-locks check-ignore -v --no-index apps/api/.env apps/web/.env.local apps/api/forgemind.db apps/api/dev.sqlite-wal apps/api/uploads/a docs/demo/original.step docs/sprint2/run.json tests/engineering/test_core.py examples/rc.json apps/api/migrations/versions/assembly_v1.py apps/api/.env.example apps/web/.env.example apps/web/.env.local.example
```

Observed positive matches for secrets, database, WAL and uploads. The example templates matched explicit exclusions beginning with !. Demo STEP, historical JSON, source tests, reference fixture and migration did not match. The sandbox reported an unreadable user-global ignore file. Repository rules were checked independently. Redacted scans cannot establish whether any database content was previously exposed.
