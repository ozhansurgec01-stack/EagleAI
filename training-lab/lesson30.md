# Lesson 30 — local reasoning and contextual arithmetic
Observed device failures after Lesson 29: subject commas / "kimdir" comparison
questions, anatomy cause/effect, and arithmetic follow-ups falling through to
web search. Reproduced against the local teacher runtime.

## Skills
* Infer strict-order chains from user premises, including comma punctuation;
  reject disconnected graphs or contradictions. No person-name lookup.
* Replay bounded integer addition, subtraction and multiplication from the
  last contiguous user turns, never trust earlier model outputs. Distinguish
  changing an operand from using the previous result. Ask when ambiguous.
* Stable anatomy explanation: skeletal growth joins some initially distinct
  bone structures, decreasing the number counted. Do not introduce an exact
  newborn count. Educational references:
  - https://www.niams.nih.gov/health-topics/educational-resources/health-lesson-learning-about-bones
  - https://health.clevelandclinic.org/how-many-bones-does-a-baby-have
  These were reviewed during development, not fetched live for each response.

## Routing
The new bounded local route runs before the existing standalone calculator and
optional public web teacher. Off/shadow/serve retain their original meaning for
the optional research engine; they do not disable the new local reasoning
feature, which makes no network request, creates no memory and suppresses
the gallery. Attachments, explicit source requests, alarms and debt commands
are not claimed by the new route. No production setting changes or model
weights are involved.

## Verification
Run the old 82 teacher regression tests plus test_lesson30_reasoning (6 tests,
many held-out subcases), then the real Flask route test in repository CI.
Unseen examples change entity names, dimensions, numbers, history role/field
schemas and phrase patterns. Disconnected/contradictory premises, malformed or
unrelated history and action commands are negative controls. These tests prove
only this bounded coverage, not general neural reasoning or clinical advice.
