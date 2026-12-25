"""Compliance API: AI transparency, inventory, registers, security.txt."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from pathlib import Path
import json, datetime

router = APIRouter()
ROOT = Path(__file__).resolve().parents[3]
CDIR = ROOT / "compliance"


def _load(name):
    p = CDIR / name
    if not p.exists():
        return {"error": "missing", "file": name}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "file": name}


@router.get("/api/compliance/status")
async def compliance_status():
    required = [
        "COMPLIANCE.md", "docs/compliance/AI_GOVERNANCE.md",
        "docs/compliance/PRIVACY_AND_DATA_GOVERNANCE.md",
        "docs/compliance/CYBERSECURITY_CRA_NIS2_DORA.md",
        "docs/compliance/ACCESSIBILITY.md",
        "docs/compliance/US_AND_INTERNATIONAL.md",
        "compliance/ai_system_inventory.json",
        "compliance/ai_risk_register.json",
        "compliance/data_processing_register.json",
        "compliance/subprocessors.json",
        "compliance/model_cards.json",
        "compliance/control_matrix.json",
        "compliance/sbom.cdx.json",
        "compliance/security.txt",
    ]
    present = [f for f in required if (ROOT / f).exists()]
    return {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "ai_system": "Sunnyware",
        "risk_classification": "limited-risk AI assistant; not intended for Annex III high-risk uses without additional safeguards",
        "transparency_notice": "You are interacting with an AI system. AI-generated content may be inaccurate; verify important information.",
        "artifacts_present": len(present),
        "artifacts_required": len(required),
        "missing": [f for f in required if f not in present],
        "links": {
            "transparency": "/api/compliance/transparency",
            "ai_inventory": "/api/compliance/ai-inventory",
            "risk_register": "/api/compliance/risk-register",
            "model_registry": "/api/compliance/model-registry",
            "security_txt": "/.well-known/security.txt",
        },
    }


@router.get("/api/compliance/ai-inventory")
async def ai_inventory():
    return _load("ai_system_inventory.json")


@router.get("/api/compliance/risk-register")
async def risk_register():
    return _load("ai_risk_register.json")


@router.get("/api/compliance/model-registry")
async def model_registry():
    return _load("model_cards.json")


@router.get("/api/compliance/data-processing")
async def data_processing():
    return _load("data_processing_register.json")


@router.get("/api/compliance/subprocessors")
async def subprocessors():
    return _load("subprocessors.json")


@router.get("/api/compliance/control-matrix")
async def control_matrix():
    return _load("control_matrix.json")


@router.get("/api/compliance/sbom")
async def sbom():
    return _load("sbom.cdx.json")


@router.get("/api/compliance/ai-disclosure")
async def ai_disclosure():
    return {
        "ai_system": "Sunnyware",
        "notice": "You are interacting with an AI system. AI-generated content may be inaccurate, incomplete, or biased. Verify important information and keep a human in the loop for consequential decisions.",
        "content_marking": "Responses from /api/agent* and /api/chat* carry X-AI-Generated: true and X-AI-System: Sunnyware headers.",
        "prohibited_uses": [
            "social scoring", "manipulation", "untargeted scraping",
            "real-time biometrics", "emotion recognition in workplace/education",
            "unlawful discrimination", "high-risk decisions without human oversight",
        ],
        "human_oversight": "Users can edit, stop, or escalate; HITL/approval config is available.",
        "contact": "shamiur@engineer.com",
    }


@router.get("/api/compliance/transparency")
async def transparency(request: Request):
    from fastapi.responses import HTMLResponse

    p = ROOT / "COMPLIANCE.md"
    raw = p.read_text(encoding="utf-8") if p.exists() else "Transparency report unavailable."
    accept = request.headers.get("accept", "").lower()
    fmt = request.query_params.get("format", "").lower()

    if "text/html" not in accept or fmt in {"md", "markdown", "txt"}:
        return PlainTextResponse(raw, headers={"Vary": "Accept"})

    return HTMLResponse(
        render_compliance_page(raw),
        headers={"Vary": "Accept", "Cache-Control": "public, max-age=300"},
    )


@router.get("/.well-known/security.txt", response_class=PlainTextResponse)
@router.get("/security.txt", response_class=PlainTextResponse)
async def security_txt():
    p = CDIR / "security.txt"
    if p.exists():
        return p.read_text(encoding="utf-8")
    return "Contact: mailto:shamiur@engineer.com\nPreferred-Languages: en\n"


# --- Compliance page rendering ---
_PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sunnyware — Compliance &amp; Regulatory Alignment</title>
<style>
  :root { --bg:#0b1120; --border:#263247; --text:#e5edf7; --muted:#93a4bb; --accent:#38bdf8; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--text);
         font:16px/1.65 system-ui,sans-serif; }
  .page { max-width:1040px; margin:0 auto; padding:32px 20px 56px; }
  .card { background:#111827; border:1px solid var(--border); border-radius:16px;
          padding:clamp(18px,3vw,34px); }
  .md h1,.md h2 { letter-spacing:-.02em; }
  .md h2 { border-bottom:1px solid var(--border); padding-bottom:.45rem; }
  .md table { width:100%; border-collapse:collapse; display:block; overflow-x:auto; }
  .md th,.md td { padding:10px 12px; border:1px solid var(--border); text-align:left; }
  .md th { background:#162033; }
  .md code { background:#0f172a; border:1px solid #1f2d42; border-radius:5px; padding:.14em .38em; }
</style>
</head>
<body>
<main class="page">
  <article class="card md">{{CONTENT}}</article>
</main>
</body>
</html>"""


def render_compliance_page(raw_markdown: str) -> str:
    try:
        import markdown
        body = markdown.markdown(raw_markdown, extensions=["tables", "fenced_code"])
    except Exception:
        import html
        body = "<pre>" + html.escape(raw_markdown) + "</pre>"
    return _PAGE_TEMPLATE.replace("{{CONTENT}}", body)
