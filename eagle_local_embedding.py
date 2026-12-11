"""Local-only E5 adapter for an explicitly started llama-server."""
import json
import urllib.request
from eagle_semantic_engine import normalize_vector

class LocalE5:
    model_id = "TwinSunsLLC/multilingual-e5-small-gguf:Q8_0:mean:v1"

    def _embed(self, text):
        req = urllib.request.Request(
            "http://127.0.0.1:8091/v1/embeddings",
            data=json.dumps({"input": text}).encode("utf-8"),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as response:
            vector = json.load(response)["data"][0]["embedding"]
        if len(vector) != 384:
            raise ValueError("Unexpected E5 embedding dimension")
        return normalize_vector(vector)

    def query(self, text):
        return self._embed("query: " + text)

    def passage(self, text):
        return self._embed("passage: " + text)
