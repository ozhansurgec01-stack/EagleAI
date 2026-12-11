"""Opt-in experimental Brain endpoint; returns evidence, not generated answers."""
import os
from pathlib import Path
from flask import Blueprint, jsonify, request, current_app

brain_api = Blueprint("brain_api", __name__)

def retrieve(question):
    from eagle_knowledge_store import KnowledgeStore
    from eagle_brain import EagleBrain
    root = Path(os.environ.get("EAGLE_BRAIN_DATA", str(Path.home() / "eagle-brain-data")))
    path = root / "knowledge.sqlite"
    if not path.is_file():
        raise RuntimeError("Knowledge database unavailable")
    store = KnowledgeStore(path)
    if not store.documents():
        return []
    brain = EagleBrain.with_local_e5(store, root / "api-vectors.sqlite")
    return brain.search(question, limit=3)

@brain_api.post("/api/brain/sohbet")
def brain_chat():
    if os.environ.get("EAGLE_BRAIN_ENABLED") != "1" or not request.remote_addr in ("127.0.0.1", "::1"):
        return jsonify(ok=False, error="Brain deneme modu kapalı."), 404
    data = request.get_json(silent=True)
    question = data.get("message") if isinstance(data, dict) else None
    if not isinstance(question, str) or not question.strip() or len(question) > 500:
        return jsonify(ok=False, error="1-500 karakterlik soru gerekli."), 400
    try:
        rows = retrieve(question.strip())
    except Exception:
        current_app.logger.exception("Brain retrieval failed")
        return jsonify(ok=False, error="Brain bilgi motoruna erişilemedi."), 503
    if not rows:
        return jsonify(ok=False, error="Onaylanmış bilgi bulunamadı.", evidence=[])
    evidence = [dict(title=d["title"], text=d["text"], source=d["source"], score=s)
                for s,d in rows]
    if os.environ.get("EAGLE_BRAIN_GENERATE") == "1":
        try:
            from eagle_brain_generator import generate
            answer = generate(question.strip(), evidence)
        except Exception:
            current_app.logger.warning("Brain generation unavailable")
            return jsonify(ok=False, error="Doğal cevap üretilemedi.", evidence=evidence), 503
        return jsonify(ok=True, mode="generated", answer=answer, evidence=evidence)
    return jsonify(ok=True, mode="retrieval_only", evidence=evidence,
                   answer="İlgili bilgi parçaları bulundu; doğal cevap üretimi henüz bağlı değil.")
