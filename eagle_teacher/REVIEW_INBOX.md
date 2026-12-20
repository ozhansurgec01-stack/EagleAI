# Public evidence review inbox

This optional service-side inbox is a staging area, not an automatically
trusted knowledge base. It covers only the teacher's supported public-count
questions. The standard public knowledge ledger remains read-only to chat.

## Enable (operator only)

Provision a persistent, private data directory outside the Git working tree.
Configure the existing teacher serve/web switches and set distinct paths, e.g.:

```sh
export EAGLE_TEACHER_MODE=serve
export EAGLE_TEACHER_WEB=1
export EAGLE_TEACHER_DB=/private/eagle/knowledge.sqlite
export EAGLE_TEACHER_REVIEW_DB=/private/eagle/candidates.sqlite
```

The example paths are placeholders; the deployment operator must provision
real writable persistent storage. Without EAGLE_TEACHER_REVIEW_DB, no inbox is
created. Only successful live research from the built-in, allowlisted provider
can stage a candidate. No conversational history, user messages, proposed
answers, attachments, or arbitrary URLs are stored. Source passages must pass
the bounded count extraction and two-publisher reconciliation policy.

## Inspect and approve

```sh
python -m eagle_teacher.review --queue "$EAGLE_TEACHER_REVIEW_DB" --list
python -m eagle_teacher.review --queue "$EAGLE_TEACHER_REVIEW_DB" \
  --approve-id CANDIDATE_SHA256 --knowledge-db "$EAGLE_TEACHER_DB" --approve-reviewed
```

Read the actual evidence and source publications before approving the exact
candidate ID. The operator flag is not web authentication: never expose this
CLI or approval operation via an unauthenticated HTTP route. Approval
revalidates the content hash, source policy, freshness and count agreement.
Stale, contradictory, invalid or modified entries do not become verified
facts. Existing ledger conflict/revision rules still apply; a changed count
is not silently substituted. The approved fact can be recalled by supported
paraphrases after restart. The inbox is not consulted as an answer source.

The inbox has a hard cap of 256 entries and deduplicates identical evidence
batches. A full or unavailable inbox cannot suppress an otherwise
corroborated response. Inspect/archive it operationally; no automatic deletion
or approval is implemented. The approval workflow uses two separate local DBs;
retry a pending entry if there is an interruption between ledger commit and
inbox status update. No neural-model parameter training is performed.

## Recheck expired or superseded evidence

```sh
python -m eagle_teacher.review --queue "$EAGLE_TEACHER_REVIEW_DB" \
  --refresh-id CANDIDATE_SHA256 --allow-public-research
```

This makes a bounded public-only research request for the candidate's
canonical entity and property. Old URLs are discovery hints only: all votes
must be newly retrieved. It stages a separate candidate ID when the new
evidence agrees internally; the output distinguishes agreement with the
previous candidate from a changed value requiring review. Neither the old
entry nor the approved knowledge ledger is modified by a refresh. The newly
staged ID must be inspected and approved independently.

For a stale approved ledger entry, normal explicit research can use old
publisher URLs to find current evidence. A freshly corroborated count that
agrees with the previous reviewed record can be reported with live sources.
A changed count is withheld pending review; the previously reviewed record is
not silently replaced. A corrupted record fails closed, even after expiry.
