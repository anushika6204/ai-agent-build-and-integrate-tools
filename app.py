from __future__ import annotations

import os
import uuid
from flask import Flask, jsonify, request, render_template_string
from build_and_integrate_tools.contract import Actor, ToolRequest
from build_and_integrate_tools.core import ToolGateway, TOOL_REGISTRY
from build_and_integrate_tools.policy import Policy

app = Flask(__name__)
gateway = ToolGateway()
ACTORS = {
    "agent-001": Actor("agent-001", "support_refund_preparer", frozenset({"orders:read", "refunds:prepare"})),
    "agent-002": Actor("agent-002", "support_readonly", frozenset({"orders:read"})),
}
NOTICE = "DEMO ONLY — synthetic fixture identities and orders; not real authentication or payment processing."

PAGE = r"""
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tool Gateway | Agent Operations</title><style>
:root{font-family:Inter,ui-sans-serif,system-ui;color:#172033;background:#f4f6fb}*{box-sizing:border-box}body{margin:0}.shell{display:flex;min-height:100vh}.side{width:245px;background:#111b31;color:#e9eefb;padding:28px 18px}.brand{font-size:19px;font-weight:750;margin:0 0 8px}.muted{color:#9eacc5;font-size:12px}.nav{display:grid;gap:7px;margin-top:32px}.nav button{background:transparent;border:0;color:#c6d0e3;text-align:left;padding:12px;border-radius:9px;cursor:pointer;font-size:14px}.nav button.active,.nav button:hover{background:#253653;color:white}.main{flex:1;min-width:0;padding:30px;max-width:1500px;margin:auto}.top{display:flex;justify-content:space-between;gap:20px;align-items:center;margin-bottom:22px}.top h1{font-size:25px;margin:0}.notice{background:#fff4d8;color:#745314;border:1px solid #f0d995;border-radius:10px;padding:12px 15px;font-size:13px;margin-bottom:20px}.tab{display:none}.tab.active{display:block}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px}.card{background:white;border:1px solid #e3e8f1;border-radius:13px;padding:18px;box-shadow:0 2px 8px #17203308}.card h3{margin:0 0 8px;font-size:14px;color:#5d6980}.metric{font-size:28px;font-weight:750}.sub{color:#718096;font-size:12px;margin-top:5px}.row{display:flex;gap:12px;flex-wrap:wrap}.field{display:grid;gap:6px;margin:12px 0;min-width:180px;flex:1}label{font-size:12px;font-weight:650;color:#536078}input,select,textarea{padding:11px;border:1px solid #d8deea;border-radius:8px;font:inherit;background:#fff}textarea{min-height:75px}button.primary{background:#3159c9;color:white;border:0;border-radius:8px;padding:11px 16px;font-weight:650;cursor:pointer}button.secondary{background:#eef2fb;color:#27428c;border:0;border-radius:8px;padding:10px 14px;cursor:pointer}.result{white-space:pre-wrap;background:#101a2c;color:#dbe7ff;padding:15px;border-radius:10px;overflow:auto;font:12px ui-monospace,monospace;margin-top:14px;min-height:80px}table{width:100%;border-collapse:collapse;font-size:13px}td,th{text-align:left;border-bottom:1px solid #edf0f5;padding:10px}th{color:#66748c}.pill{display:inline-block;padding:4px 8px;background:#edf2ff;color:#3159b7;border-radius:20px;font-size:11px}.section{margin:18px 0}.section h2{font-size:17px}.wide{grid-column:1/-1}.req{display:flex;justify-content:space-between;padding:12px 0;border-bottom:1px solid #edf0f5;font-size:13px}.ok{color:#14845b}@media(max-width:800px){.shell{display:block}.side{width:auto}.nav{grid-template-columns:repeat(2,1fr);margin-top:15px}.main{padding:18px}.grid{grid-template-columns:1fr}.top{align-items:flex-start;flex-direction:column}}
</style></head><body><div class="shell"><aside class="side"><div class="brand">◈ Tool Gateway</div><div class="muted">AGENT OPERATIONS CONSOLE</div><nav class="nav">
<button class="active" data-tab="overview">Overview</button><button data-tab="playground">Tool Playground</button><button data-tab="policy">Policy & Controls</button><button data-tab="evidence">Evidence & Traces</button><button data-tab="history">Execution History</button><button data-tab="requirements">Requirements</button></nav><div class="muted" style="margin-top:35px">BUILD · INTEGRATE · VERIFY</div></aside>
<main class="main"><div class="top"><h1 id="heading">Overview</h1><span class="pill">DETERMINISTIC DEMO</span></div><div class="notice">⚠ {{notice}} This public demo uses selectable fixture roles; it is not an authenticated production system.</div>
<section id="overview" class="tab active"><div class="grid"><div class="card"><h3>REGISTERED TOOLS</h3><div class="metric">2</div><div class="sub">Read + preparation-only write</div></div><div class="card"><h3>REFUND EXECUTION</h3><div class="metric">Disabled</div><div class="sub">Requests can only be prepared</div></div><div class="card"><h3>POLICY VERSION</h3><div class="metric">v1</div><div class="sub">Backend-enforced role and scope checks</div></div><div class="card wide"><h3>Available tools</h3><div id="tools"></div></div></div></section>
<section id="playground" class="tab"><div class="card"><h2>Invoke a registered tool</h2><div class="row"><div class="field"><label>Fixture actor</label><select id="actor"><option value="agent-001">agent-001 · refund preparer</option><option value="agent-002">agent-002 · read-only</option></select></div><div class="field"><label>Tool</label><select id="tool"><option value="search_orders">search_orders</option><option value="prepare_refund">prepare_refund</option></select></div><div class="field"><label>Order ID</label><input id="order" value="O-100"></div></div><div id="refundFields" class="row"><div class="field"><label>Refund amount (USD)</label><input id="amount" type="number" step=".01" value="49.99"></div><div class="field"><label>Reason</label><input id="reason" value="item_not_received"></div></div><div class="field"><label>Idempotency key (required for preparation)</label><input id="idem" value="demo-001"></div><button class="primary" id="invoke">Run through backend gateway</button><div class="result" id="result">Results will appear here. All requests pass through ToolGateway.invoke().</div></div></section>
<section id="policy" class="tab"><div class="grid"><div class="card"><h3>Role: support_readonly</h3><p>orders:read</p></div><div class="card"><h3>Role: support_refund_preparer</h3><p>orders:read · refunds:prepare</p></div><div class="card"><h3>Refund ceiling</h3><p>$500 USD (also capped by order total)</p></div><div class="card wide"><h3>Execution limits</h3><div id="limits"></div></div></div></section>
<section id="evidence" class="tab"><div class="card"><h2>Evidence records</h2><p class="sub">Correlation-linked gateway decisions and adapter results.</p><div id="evidenceData">No evidence yet. Invoke a tool in the playground.</div></div></section>
<section id="history" class="tab"><div class="card"><h2>Execution history</h2><div id="historyData">No calls yet.</div></div></section>
<section id="requirements" class="tab"><div class="card"><h2>Assessment coverage</h2><div id="requirementsData"></div></div></section>
</main></div><script>
const tabs=document.querySelectorAll('.nav button');tabs.forEach(b=>b.onclick=()=>{tabs.forEach(x=>x.classList.remove('active'));document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));b.classList.add('active');document.getElementById(b.dataset.tab).classList.add('active');document.getElementById('heading').textContent=b.textContent});
const tool=document.getElementById('tool');tool.onchange=()=>document.getElementById('refundFields').style.display=tool.value==='prepare_refund'?'flex':'none';
let history=[],evidence=[];
async function load(){const r=await fetch('/api/dashboard');const d=await r.json();document.getElementById('tools').innerHTML='<table><tr><th>Tool</th><th>Scope</th><th>Effect</th></tr>'+d.tools.map(t=>'<tr><td>'+t.name+'</td><td>'+t.scope+'</td><td>'+t.effect+'</td></tr>').join('')+'</table>';document.getElementById('limits').innerHTML=Object.entries(d.limits).map(([k,v])=>'<div class="req"><span>'+k.replaceAll('_',' ')+'</span><b>'+v+'</b></div>').join('');document.getElementById('requirementsData').innerHTML=['Typed tool registry and contracts','Backend authorization before adapter invocation','Actor role, scope and order ownership checks','Rate limiting and idempotency for prepared writes','Explicit outcomes and safe recovery guidance','Bounded execution and output controls','Correlation-linked evidence and redaction','Deterministic synthetic adapter; no live payment action'].map(x=>'<div class="req"><span>'+x+'</span><b class="ok">Implemented in core</b></div>').join('')}
document.getElementById('invoke').onclick=async()=>{const name=tool.value,args={order_id:document.getElementById('order').value};if(name==='prepare_refund'){args.amount=Number(document.getElementById('amount').value);args.reason=document.getElementById('reason').value}const body={actor_id:document.getElementById('actor').value,tool_name:name,arguments:args,idempotency_key:document.getElementById('idem').value,correlation_id:'web-'+crypto.randomUUID()};const res=await fetch('/api/invoke',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const data=await res.json();document.getElementById('result').textContent=JSON.stringify(data,null,2);history.unshift(data);evidence=data.evidence||evidence;document.getElementById('historyData').innerHTML=history.map(x=>'<div class="req"><span>'+x.tool_name+' · '+x.correlation_id+'</span><b>'+x.status+'</b></div>').join('')||'No calls yet';document.getElementById('evidenceData').innerHTML=evidence.length?'<pre>'+JSON.stringify(evidence,null,2)+'</pre>':'No evidence returned for this outcome.'};
load();
</script></body></html>
"""

@app.get("/")
def index():
    return render_template_string(PAGE, notice=NOTICE)

@app.get("/healthz")
def health():
    return jsonify({"status": "ok", "service": "tool-gateway-demo"})

@app.get("/api/dashboard")
def dashboard():
    policy = gateway.policy
    limits = {k: getattr(policy.limits, k) for k in policy.limits.__dataclass_fields__}
    tools = [{"name": s.name, "scope": s.required_scope, "effect": s.side_effect} for s in TOOL_REGISTRY.values()]
    return jsonify({"tools": tools, "limits": limits, "policy_version": policy.version,
                    "notice": NOTICE, "actors": [{"id": a.actor_id, "role": a.role, "scopes": sorted(a.scopes)} for a in ACTORS.values()]})

@app.post("/api/invoke")
def invoke():
    payload = request.get_json(silent=True) or {}
    actor = ACTORS.get(str(payload.get("actor_id", "")))
    if actor is None:
        return jsonify({"status": "rejected", "reason": "unknown demo fixture actor"}), 400
    try:
        req = ToolRequest(
            tool_name=str(payload.get("tool_name", "")),
            arguments=payload.get("arguments", {}),
            actor=actor,
            correlation_id=str(payload.get("correlation_id") or f"web-{uuid.uuid4()}"),
            idempotency_key=payload.get("idempotency_key"),
            expected_order_version=payload.get("expected_order_version"),
        )
        result = gateway.invoke(req)
        body = result.to_dict()
        body["safe_next_action"] = gateway.explain_recovery(result)
        body["evidence"] = [e.to_dict() for e in gateway.evidence if e.correlation_id == req.correlation_id]
        return jsonify(body)
    except (TypeError, ValueError) as exc:
        return jsonify({"status": "rejected", "reason": str(exc)}), 400

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "10000")))
