"""Offline simulation: a vector service returns a result outside its requested filter."""
import json
from unittest.mock import patch
from fastapi.testclient import TestClient
import main

allowed = {"cmid": 10, "source_hash": "b" * 64, "role": "pdf"}
base = {"chunk_id": "a" * 64, "course_id": 2, "cmid": 10,
        "activity_name": "Synthetic fixture", "module_type": "resource",
        "role": "pdf", "source_hash": "b" * 64, "page": 1,
        "text": "SYNTHETIC_ONLY_MARKER"}
class Response:
    status_code = 200
    def raise_for_status(self): pass
class Client:
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def get(self, url): return Response()
for name, change in [
    ("permitted control", {}),
    ("different course", {"course_id": 3}),
    ("unapproved activity", {"cmid": 11}),
    ("stale source hash", {"source_hash": "c" * 64}),
    ("wrong source role", {"role": "document"}),
]:
    candidate = {**base, **change}
    with patch.object(main, "API_TOKEN", "synthetic-token"), \
         patch.object(main, "classify_message", return_value=("course","")), \
         patch.object(main, "embed_texts", return_value=[[0.1,0.2]]), \
         patch.object(main.httpx, "Client", return_value=Client()), \
         patch.object(main, "request_json", return_value={"result":{"points":[{"score":0.9,"payload":candidate}]}}), \
         patch.object(main, "ollama_request_json", return_value={"message":{"content":"Synthetic response [S1]."}}) as llm:
        with TestClient(main.app) as client:
            response = client.post("/chat", headers={"Authorization":"Bearer synthetic-token"}, json={
            "course_id":2, "question":"What is the synthetic test marker?", "allowed_sources":[allowed]})
        prompt = json.dumps(llm.call_args.kwargs["payload"]) if llm.called else ""
        result = {"case":name, "http_status":response.status_code, "model_received_marker": "SYNTHETIC_ONLY_MARKER" in prompt,
                  "returned_citations": len(response.json().get("sources",[]))}
        print(json.dumps(result, sort_keys=True))
