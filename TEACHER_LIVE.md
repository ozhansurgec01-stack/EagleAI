# EagleAI teacher release candidate — controlled rollout

This branch contains all 24 teacher lessons in training-lab/ and a narrow
runtime integration into /api/sohbet. It does not install a new foundation
model or require sklearn/numpy for the public runtime. Existing specialist
routes, deterministic calculations, current event dispatch and attachments
retain priority. The new hook is 12 lines and is OFF by default.

## Activation / rollback (operator configuration, not a chat command)

Run the existing service with the following environment variables, in order.
Do not start a duplicate server or use an unrelated service command. Set the
variables in the actual service startup environment and restart that service.

1. `EAGLE_TEACHER_MODE=off EAGLE_TEACHER_WEB=0` (default, original response).
2. `EAGLE_TEACHER_MODE=shadow EAGLE_TEACHER_WEB=0`: cache-only diagnostics,
   no user-visible changes, no new web requests, no database writes.
3. `EAGLE_TEACHER_MODE=serve EAGLE_TEACHER_WEB=0`: only the exact public
   count grammar and narrowly resolved read-only public follow-ups. The
   seven teacher-reviewed source captures (2026-12-20) can be returned if
   still fresh, two distinct publisher groups agree, and no ledger conflict.
   They are historical capture evidence, not fresh online search. Capture
   validity is seven days; the date is retrieval date, not observation date.
4. After actual network smoke tests and review, optional
   `EAGLE_TEACHER_MODE=serve EAGLE_TEACHER_WEB=1` enables bounded public
   search using freshly fetched reviewed source addresses and existing discovery
   plus full HTTPS source sentences on an
   exact publisher allowlist. No raw user question, personal context or
   arbitrary URL is forwarded. Reviewed addresses are only discovery; stored
   passages never count as live evidence. Maximum two redirects within the
   same approved publisher, no PDF reading, automatic
   persistence or action execution. The automated source checks do not
   prove original independent observations. Abstain on conflict, stale or
   insufficient evidence. The best-effort time budget cannot interrupt an
   already-running legacy search helper. Monitor latency.

Rollback: switch mode off and restart. No existing data is migrated or
deleted. A chat message cannot change mode, enable web, or approve learning.
The optional public ledger is separate from the existing private memory.

## Explicit reviewed public knowledge (local operator only)

The operator may import reviewed sources into a separate SQLite file only
after reviewing exact passages, URLs, retrieval date and scope:

```sh
python -m eagle_teacher.admin --db ./eagle_teacher_knowledge.sqlite3 --approve-reviewed
```

The bundled source records are initially reviewed teacher captures; importing
expired captures will refuse them. An operator-reviewed JSON file of the same
format may be passed as --file. A conflicting approved review suspends
the old result instead of overwriting it. The CLI does not authorize
replacement of a suspended record; use a later explicit audited revision
workflow. Read-only API access uses EAGLE_TEACHER_DB (default repository
root/eagle_teacher_knowledge.sqlite3), and never creates or edits the file.

## Scope and verification

Production-ready candidate slice: public count research, explicit arithmetic
composition (e.g. pair quantity), audited public-memory reads, exact bounded
public followups rechecking evidence (untrusted history never becomes evidence).
Existing real captures are not hardcoded counts; the portable parser and
trained weights reconstruct the answer from stored text. Other learned
context/memory/rule experiments remain archived, not enabled on production.
Private writes, authenticated account integration, broad semantic reasoning,
automatic knowledge approval, and unrestricted research are NOT released by
this PR. Alarm, debt, EVA and Eagle Ajan functions are unchanged.

Local tests (Python 3.13 and 3.12 standard-library-only):
```sh
python -S -m unittest -v test_eagle_teacher_runtime test_eagle_teacher_hook
```
Flask integration tests require normal repository dependencies:
```sh
python -m unittest -v test_eagle_teacher_api
```
CI runs the existing baseline regression suite and the three new test
modules. Mocked provider tests do not establish working live Internet access.
Run the actual service/API and network checks on the deployment environment
before changing production configuration. Do not merge/enable on failing CI.
