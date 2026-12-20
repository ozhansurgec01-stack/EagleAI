# EagleAI teacher training release readiness (2026-12-20)

## Repository state
GitHub compare main to experiment/teacher-training-lessons-21-22 showed
main 77d7c747caa96a45c5f575464da05332627685a8, branch 7 commits ahead,
0 behind, 104 changed paths, all in training-lab/. This final lesson adds
another experimental commit, no main edit. Merging a training archive alone
does NOT cause any trained capability to run in /api/sohbet.

The current main requirements.txt (read from GitHub) has Flask, requests,
beautifulsoup4, gunicorn, sympy, langdetect and edge-tts, but does not declare
scikit-learn/numpy. We created a public stable count runtime with only stdlib
and frozen weights; Python 3.12 on training host works without site packages.
Termux / Python 3.13, Android and the actual production service are not tested.

## Actual earlier regressions rerun

See release_regression_summary.json: nine earlier scripts ran to completion.
Logic 24/24, causal 12/12 (prior real diagnostic 20/24), base memory 24/24,
new guarded contexts 9/10 and repeated 20/20, research scope 14/14 and repeated
22/22. Other previously documented diagnostics still have failures: rule
scope abstention on 4/20, memory paraphrase, incomplete deletion status,
preference alias and unrelated correction status. Tests record failures even
when exit code 0; these are not all green and not proof of general intelligence.
Production Flask tests not run here: Python environment lacks pytest/Flask/
requests. No dependencies installed or actual endpoint called.

## Recommended next step, not executed here

1. Create integration branch from main with the cumulative training archive;
   verify compare and run the full existing suite in the actual dependency
   environment. Keep the original /api/sohbet behavior available. Check that
   existing CI and application packaging include the runtime/weights.
2. Integrate portable_research.py and portable_public_knowledge.py for public,
   stable-count questions behind an OFF-by-default server-side flag and
   trusted specialist dispatch. Do not route alarm, debt, market, EVA, images,
   calculations, current information or private/user memory to public search.
   Use current existing search_web through a bounded reader only on explicitly
   authorized questions, no URL redirection; review source identity, passage,
   date/scope and independence. No auto-learning of unreviewed data.
   The facade is a tested design sketch, not a wired Flask endpoint. The
   existing provider adapter needs runtime integration, real HTTP checks and
   review mechanism; all actual web-source examples are replay data.
3. Run shadow first (no user-visible answer, no mutation) with production-like
   requests and compare baseline accuracy, latency, privacy, error behavior.
   Then limited opt-in public serving only when corroborated, otherwise
   existing route/abstention; validate deployment, monitor, and turn flag off
   on regression. Keep SQLite public store separate and backed up.
4. For private context and memory: establish trusted authenticated owner and
   session boundary, review lifecycle/expiry and persistence, scope-safe
   parsing for writes, authorization/consent and deletion. Current private
   read-only shadow facade is not authentication; never enable private writes
   or automatic execution until these tests pass. Export the older learned
   classifiers / verify dependency compatibility, then incrementally connect
   reasoning, context, research and personal memory.
5. Keep specialist alarm/debt/EVA/Eagle Ajan actions under existing routes
   and authorization. Do not turn language predictions into action permission.
   Run full regression, actual API smoke tests, platform tests, and PR review
   before merge. Plan rollback by disabling feature flags and restoring prior
   deployment, not by deleting user's data.
   
No claim that every learned skill is production safe or that every test passes.
No guarantee of general-purpose human-level intelligence.
