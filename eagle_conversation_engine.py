"""Central request-scoped conversation state; never shared across clients."""
from dataclasses import dataclass
from eagle_context_engine import resolve

@dataclass(frozen=True)
class ConversationState:
    original: str
    resolved: str
    topic: str = ""
    domain: str = ""
    inherited: bool = False
    previous_user: str = ""
    previous_assistant: str = ""
    pending_clarification: bool = False

def build_state(message, history=None):
    original = str(message or "").strip()
    turns = []
    for item in (history[-20:] if isinstance(history, list) else []):
        if not isinstance(item, dict):
            continue
        role = "assistant" if item.get("role") == "model" else item.get("role")
        if role not in {"user", "assistant"}:
            continue
        value = item.get("text", item.get("content", ""))
        if isinstance(value, str) and value.strip():
            turns.append({"role": role, "text": value.strip(),
                          "needs_clarification": item.get("needs_clarification") is True})
    if turns and turns[-1]["role"] == "user" and turns[-1]["text"] == original:
        turns.pop()
    prior_user = next((t["text"] for t in reversed(turns) if t["role"] == "user"), "")
    prior_assistant = turns[-1]["text"] if turns and turns[-1]["role"] == "assistant" else ""
    result = resolve(original, turns)
    from eagle_arastirma_v2 import konu_ayir
    from eagle_spor_niyeti import normalize
    topic = result.topic or konu_ayir(original) or ""
    last = turns[-1] if turns and turns[-1]["role"] == "assistant" else {}
    pending = bool(last.get("needs_clarification")) or "hangi anlamini arastirmami istersin" in normalize(prior_assistant)
    return ConversationState(original, result.resolved, topic, result.domain,
                             result.inherited, prior_user, prior_assistant, pending)
