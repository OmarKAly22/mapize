#!/usr/bin/env python3
"""Generate the importable n8n workflow (mapize.workflow.json) with the website embedded.

  python3 n8n/build_workflow.py --out n8n/mapize.workflow.json [--invite-code CODE]

The workflow serves two public webhooks:
  GET  {base}/webhook/mapize       the website
  POST {base}/webhook/mapize-api   the API (signup, login, propose, build)
"""
import argparse, json, pathlib, uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent


def build_site(base_url, invite_code):
    html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    tpl = (ROOT / "skills/mapize/scripts/template.html").read_text(encoding="utf-8")
    iso = json.loads((ROOT / "skills/mapize/assets/iso_codes.json").read_text(encoding="utf-8"))
    iso = {"by_key": iso["by_key"], "atlas_names": iso["atlas_names"]}
    esc = lambda s: s.replace("</", "<\\/")
    return (html.replace("__API_BASE__", (base_url.rstrip("/") + "/webhook/mapize-api") if base_url else "")
                .replace("__ISO_JSON__", esc(json.dumps(iso, ensure_ascii=False, separators=(",", ":"))))
                .replace("__MAP_TEMPLATE_JSON__", esc(json.dumps(tpl, ensure_ascii=False)))
                .replace("__INVITE_REQUIRED__", "true" if invite_code else "false"))


def node(name, type_, version, params, pos, **extra):
    n = {"parameters": params, "id": str(uuid.uuid4()), "name": name, "type": type_, "typeVersion": version, "position": pos}
    n.update(extra)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="", help="optional: full n8n URL; by default the page finds its API next to itself")
    ap.add_argument("--out", default=str(ROOT / "n8n" / "mapize.workflow.json"))
    ap.add_argument("--invite-code", default="")
    ap.add_argument("--test-llm-url", default="", help="TESTING ONLY: send the groq provider to this URL instead")
    a = ap.parse_args()

    dispatch = (ROOT / "n8n/code/dispatch.js").read_text(encoding="utf-8").replace("__INVITE_CODE__", a.invite_code.replace("\\", "").replace("'", ""))
    if a.test_llm_url:
        dispatch = dispatch.replace("https://api.groq.com/openai/v1/chat/completions", a.test_llm_url)
    finish = (ROOT / "n8n/code/finish.js").read_text(encoding="utf-8")
    page = build_site(a.base_url, a.invite_code)

    nodes = [
        node("Webhook Page", "n8n-nodes-base.webhook", 2, {"httpMethod": "GET", "path": "mapize", "responseMode": "responseNode", "options": {}}, [0, 0], webhookId=str(uuid.uuid4())),
        node("Serve page", "n8n-nodes-base.respondToWebhook", 1.4, {"respondWith": "text", "responseBody": page,
             "options": {"responseHeaders": {"entries": [{"name": "Content-Type", "value": "text/html; charset=utf-8"}, {"name": "Cache-Control", "value": "no-store"}, {"name": "Referrer-Policy", "value": "no-referrer"}]}}}, [300, 0]),
        node("Webhook API", "n8n-nodes-base.webhook", 2, {"httpMethod": "POST", "path": "mapize-api", "responseMode": "responseNode", "options": {"allowedOrigins": "*"}}, [0, 300], webhookId=str(uuid.uuid4())),
        node("Random token", "n8n-nodes-base.crypto", 2, {"action": "generate", "dataPropertyName": "token", "encodingType": "hex", "stringLength": 64}, [200, 300]),
        node("Random salt", "n8n-nodes-base.crypto", 2, {"action": "generate", "dataPropertyName": "salt", "encodingType": "hex", "stringLength": 32}, [400, 300]),
        node("Dispatch", "n8n-nodes-base.code", 2, {"language": "javaScript", "mode": "runOnceForAllItems", "jsCode": dispatch}, [600, 300]),
        node("Needs LLM?", "n8n-nodes-base.if", 2.2, {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
             "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.kind }}", "rightValue": "llm", "operator": {"type": "string", "operation": "equals"}}], "combinator": "and"}, "options": {}}, [600, 300]),
        node("Call LLM", "n8n-nodes-base.httpRequest", 4.2, {"method": "POST", "url": "={{ $json.req.url }}", "sendHeaders": True, "specifyHeaders": "json",
             "jsonHeaders": "={{ JSON.stringify($json.req.headers) }}", "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.req.body) }}",
             "options": {"timeout": 120000, "response": {"response": {"fullResponse": True, "neverError": True}}}}, [900, 220], onError="continueRegularOutput"),
        node("Finish", "n8n-nodes-base.code", 2, {"language": "javaScript", "mode": "runOnceForAllItems", "jsCode": finish}, [1200, 220]),
        node("Respond", "n8n-nodes-base.respondToWebhook", 1.4, {"respondWith": "json", "responseBody": "={{ $json.body }}", "options": {"responseCode": "={{ $json.status }}"}}, [1500, 300]),
    ]
    c = lambda n: [[{"node": n, "type": "main", "index": 0}]]
    connections = {
        "Webhook Page": {"main": c("Serve page")},
        "Webhook API": {"main": c("Random token")},
        "Random token": {"main": c("Random salt")},
        "Random salt": {"main": c("Dispatch")},
        "Dispatch": {"main": c("Needs LLM?")},
        "Needs LLM?": {"main": [[{"node": "Call LLM", "type": "main", "index": 0}], [{"node": "Respond", "type": "main", "index": 0}]]},
        "Call LLM": {"main": c("Finish")},
        "Finish": {"main": c("Respond")},
    }
    wf = {"name": "Mapize", "nodes": nodes, "connections": connections,
          "settings": {"executionOrder": "v1", "saveDataErrorExecution": "none", "saveDataSuccessExecution": "none",
                       "saveManualExecutions": False, "saveExecutionProgress": False},
          "staticData": None}
    pathlib.Path(a.out).write_text(json.dumps(wf, ensure_ascii=False), encoding="utf-8")
    print("wrote", a.out, pathlib.Path(a.out).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
