# Lesson 33 — safe recall, review hold and correction history

## Reproduced flaws
After a new corroborated but contrary public-count candidate was staged, a
later chat could silently return the previous cached number. Also, a reviewer
with an incorrect expected revision could change a record's status to
review_required before the optimistic concurrency check.

## Improvements
- If the explicitly operator-configured separate review queue contains a
  valid pending corroborated candidate with a contrary count, suspend recall
  of the earlier seed or ledger answer. The baseline uses retrieval dates,
  not an inflated review date. Repeats, why-questions, and explicit refreshes
  cannot bypass the hold. A later approved record with all selected source
  captures genuinely newer than the candidate can supersede it. Unavailable
  or corrupt configured queues fail closed for previously supported answers.
  No chat writes or automatic approvals. If the queue is disabled, absent
  or not separate, no cross-request hold is available.
- Operator may explicitly dismiss a mistaken pending candidate; a durable
  dismissal record is kept and identical content cannot silently reappear.
  New dated evidence may be reviewed separately. Dismissing a candidate does
  not reset a ledger already marked review_required.
- Operator may explicitly approve replacement using a positive exact
  expected revision, after reviewing evidence. Reject wrong revisions before
  any mutation; keep old value, evidence, status and timestamp in a
  transactional append-only fact_history table. An identical reordered
  evidence set on the same review date does not generate a false revision.
- Older stores open read-only without schema migration during a chat.
  The authorized writer adds tables without deleting old data.
- Changes are limited to the public-count teacher route. No personal memory
  data accessed, no live database touched, no research/review feature flags
  enabled. Queue initially stages only corroborated contrary candidates;
  one-versus-one live conflict is still refused in the current response,
  not independently recorded as a durable hold. This is not autonomous
  learning, neural weight training, or a replacement for operator review.

## Operator commands (only after inspecting the exact candidate)
The existing CLI is still local operator-only:
- list: python -m eagle_teacher.review --queue QUEUE --list
- dismiss: add --dismiss-id ID --dismiss-reviewed
- replacement: add --approve-id ID --knowledge-db DB --approve-reviewed --replace-reviewed --expected-revision N
The latter is compare-and-swap; if an ordinary approval marks a record
review_required, use the returned current revision after inspection.
No production paths or credentials are provided by these examples.

## Validation
106 previous tests plus 13 new memory tests, including process-restart holds,
legacy schemas, current vs stale candidates, false revision handling, accepted
correction and preserved audit history, unauthorized approval/dismissal, and
no chat mutation. Real Flask route test with Android JSON and temporary
databases included in CI. The data and any changed counts are fictional
fixtures, not claims about real astronomical facts.
