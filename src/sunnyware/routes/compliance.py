"""Compliance API: AI transparency, inventory, registers, security.txt."""
from fastapi import APIRouter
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


@router.get("/api/compliance/transparency", response_class=PlainTextResponse)
async def transparency():
    p = ROOT / "COMPLIANCE.md"
    if p.exists():
        return p.read_text(encoding="utf-8")
    return "Transparency report unavailable."


@router.get("/.well-known/security.txt", response_class=PlainTextResponse)
@router.get("/security.txt", response_class=PlainTextResponse)
async def security_txt():
    p = CDIR / "security.txt"
    if p.exists():
        return p.read_text(encoding="utf-8")
    return "Contact: mailto:shamiur@engineer.com\nPreferred-Languages: en\n"
