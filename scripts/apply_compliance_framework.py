#!/usr/bin/env python3
"""Add AI/software compliance framework to Sunnyware.

Adds:
  - COMPLIANCE.md + docs/compliance/*.md  (policies, legal mapping)
  - compliance/*.json  (AI inventory, risk register, DPR, subprocessors, model cards, control matrix, SBOM)
  - compliance/security.txt
  - src/sunnyware/routes/compliance.py  (read-only API)
  - scripts/compliance_check.py  (validator, wired into ship.py)
  - scripts/generate_sbom.py
  - patches: main.py (router + X-AI-Generated headers), static/chat.html (AI notice + lang + meta), scripts/ship.py (compliance_check step)

Idempotent. Run: python scripts/apply_compliance_framework.py [--ship]
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def w(rel: str, content: str) -> bool:
    p = REPO / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and p.read_text(encoding="utf-8") == content:
        return False
    p.write_text(content, encoding="utf-8")
    return True


# ─────────────────────────────────────────────────────────────────────
# Documents
# ─────────────────────────────────────────────────────────────────────

COMPLIANCE_MD = """# Sunnyware Compliance & Regulatory Alignment

> Living document. Last reviewed: 2026-12-18. **Not legal advice** — review with counsel.
> Owner: AI Governance Lead / Security Lead.

## 1. Scope and role

Sunnyware is a SaaS AI assistant / multi-tool agent. It is a **provider of an AI system** and
a **deployer of third-party general-purpose AI (GPAI) models**. Sunnyware does **not** train or
release GPAI models and is **not** a high-risk AI provider under Annex III of the EU AI Act by
design.

## 2. Applicability matrix

| Regime | Key dates | Applies | Implementation |
|---|---|---|---|
| EU AI Act | Art. 50 from 2 Aug 2026; Annex III high-risk deferred to 2 Dec 2027; Annex I 2 Aug 2028 | Limited-risk AI system; deployer of GPAI | AI notice, content marking, AI literacy, transparency endpoint, human oversight, incidents |
| EU GDPR | In force; 72h breach | If EU users | DPA summary, DSR, Art. 22 human oversight, retention, subprocessor register |
| EU CRA | Reporting 11 Sep 2026; main obligations 11 Dec 2027 | Software product | SBOM, CVD, security.txt, vuln handling, updates, incident reporting |
| EU NIS2 | Transposition 17 Oct 2024 | If in-scope entity / supplier | 24h/72h/1-month incident timelines; supply-chain security |
| EU DORA | 17 Jan 2025 | Financial customers / ICT supplier | Third-party register, clauses, incident support |
| EU PLD 2024/2853 | Applies 9 Dec 2026 | Software/AI as product | Defect/incident records, secure-by-default, updates |
| EU Data Act | Most from 12 Sep 2025; switching charges gone 12 Jan 2027 | SaaS | Export/portability, no lock-in |
| EU Accessibility Act | 28 Jun 2025 | If EU consumers | Accessibility statement, WCAG 2.1 AA target |
| Colorado AI Act (SB 24-205 → SB 26-189) | Effective 1 Jan 2027 | High-risk/ADMT | Risk assessments, impact assessments, notices |
| California SB 53 (TFAIA) | 1 Jan 2026 | Frontier model developers | Sunnyware is not one; statement maintained |
| California SB 942 | 2 Aug 2026 | GenAI >1M monthly users | Content labels, detection roadmap |
| Texas TRAIGA / Utah AI | Texas 1 Jan 2026; Utah 2024/2025 | AI interaction disclosure | Visible AI notice |
| CCPA/CPRA ADMT | Risk assessments 2027; annual attestation | If thresholds met | ADMT risk register, annual review |
| China labeling | 1 Sep 2025 | If serving China | Explicit + implicit labels; no tampering |
| South Korea AI Basic Act | 22 Jan 2026 | If serving Korea | AI-use notice, generative/deepfake labels; 1-year grace |
| Japan AI Promotion Act | Sep 2025 | Soft law | Transparency, governance |
| India AI Guidelines / IT Rules | Nov 2025 / 2026 | If India users | Risk-based governance, content rules, DPDP |
| Brazil PL 2338 | Pending | Monitor | Risk-based AI bill |
| Canada AIDA | Lapsed Jan 2025 | No comprehensive law | PIPEDA applies |
| UK | No AI Act | Sectoral / soft law | UK GDPR Art. 22 |
| ISO/IEC 42001:2023 | Voluntary | AIMS | Clauses 4–10; Annex A controls |
| NIST AI RMF 1.0 / AI 600-1 | Voluntary | AI risk | Govern / Map / Measure / Manage |

## 3. High-risk and prohibited-use policy

Sunnyware is not intended for Annex III high-risk uses (biometrics, critical infrastructure,
education, employment, essential services, law enforcement, migration, justice) without
additional customer safeguards. Customers using Sunnyware in such contexts are the deployer
and must implement human oversight, legal review, and required conformity assessment.
**Prohibited uses:** social scoring, manipulation, untargeted scraping, real-time biometrics,
emotion recognition in workplace/education, unlawful discrimination.

## 4. Transparency

- Users are told they are interacting with an AI system in the chat UI.
- AI responses carry `X-AI-Generated: true`, `X-AI-System: Sunnyware` headers.
- `/api/compliance/transparency` publishes this document.
- Users must verify important information; AI output is not a substitute for professional advice.

## 5. Governance and evidence

- AI governance: `docs/compliance/AI_GOVERNANCE.md`
- Privacy/data: `docs/compliance/PRIVACY_AND_DATA_GOVERNANCE.md`
- Cyber/CRA/NIS2/DORA: `docs/compliance/CYBERSECURITY_CRA_NIS2_DORA.md`
- Accessibility: `docs/compliance/ACCESSIBILITY.md`
- US/international: `docs/compliance/US_AND_INTERNATIONAL.md`
- Control matrix: `compliance/control_matrix.json`
- Evidence: `docs/compliance/EVIDENCE_AND_VERIFICATION.md`

## 6. References

EU AI Act https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai ·
AI Act Service Desk https://ai-act-service-desk.ec.europa.eu/ ·
CRA https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act ·
NIS2 https://digital-strategy.ec.europa.eu/en/policies/nis2-directive ·
DORA https://www.eiopa.europa.eu/digital-operational-resilience-act-dora_en ·
PLD 2024/2853 https://eur-lex.europa.eu/eli/dir/2024/2853/oj ·
Data Act https://digital-strategy.ec.europa.eu/en/policies/data-act ·
EAA https://commission.europa.eu/strategy-and-policy/policies/justice-and-fundamental-rights/disability ·
Colorado https://leg.colorado.gov/bills/sb24-205 ·
California SB 53 https://www.gov.ca.gov/ ·
Texas https://capitol.texas.gov/ ·
China https://www.gov.cn/ ·
Korea https://www.msit.go.kr/ ·
Japan https://www.japaneselawtranslation.go.jp/ ·
India https://www.pib.gov.in/ ·
ISO/IEC 42001 https://www.iso.org/standard/42001 ·
NIST AI RMF https://www.nist.gov/itl/ai-risk-management-framework

## 7. Contact

Security: shamiur@engineer.com · Compliance: shamiur@engineer.com
"""

INDEX_MD = """# Compliance Documentation Index

- [AI Governance](AI_GOVERNANCE.md)
- [Privacy & Data Governance](PRIVACY_AND_DATA_GOVERNANCE.md)
- [Cybersecurity / CRA / NIS2 / DORA](CYBERSECURITY_CRA_NIS2_DORA.md)
- [Vulnerability Disclosure](VULNERABILITY_DISCLOSURE.md)
- [Accessibility](ACCESSIBILITY.md)
- [US & International AI Laws](US_AND_INTERNATIONAL.md)
- [Control Matrix](CONTROL_MATRIX.md)
- [Evidence & Verification](EVIDENCE_AND_VERIFICATION.md)
- [AI Terms Addendum](AI_TERMS_ADDENDUM.md)
- [AI Literacy](AI_LITERACY.md)
- [Roadmap](ROADMAP.md)
- Root: [COMPLIANCE.md](../../COMPLIANCE.md)

Registers live in `compliance/`.
"""

AI_GOV_MD = """# AI Governance (ISO/IEC 42001 & EU AI Act)

> Not legal advice.

## 1. AI policy
Sunnyware provides a general-purpose AI assistant for productivity, research and analysis.
It is limited-risk and decision-support — not an autonomous decision-maker for legal,
employment, credit, housing, education or similar consequential decisions.

## 2. Roles
- **AI Governance Lead** — AI policy, risk register, transparency report, incidents.
- **Security Lead** — CRA/NIS2/DORA controls, vulnerability handling, SBOM.
- **Engineering** — human oversight, logging, tool permissions, evaluation.
- **Privacy/DPO** — DPA, DSR, DPIA, retention.

## 3. ISO/IEC 42001 AIMS mapping
| Clause / Annex A | Implementation |
|---|---|
| 4 Context | Scope, interested parties, AI inventory |
| 5 Leadership | AI policy, roles, management review |
| 6 Planning | Risk register, treatment, impact assessment |
| 7 Support | AI literacy, docs, version control |
| 8 Operation | Human oversight, permissions, logging, evals |
| 9 Performance | compliance_check, evals, audit chain, metrics |
| 10 Improvement | Incidents, post-mortems, roadmap |
| A.2 Policies | This doc, AI terms addendum |
| A.3 Internal org | Roles above |
| A.4 Resources | Models, tools, infra, data |
| A.5 Impacts | Risk register, DPIA |
| A.6 Life cycle | Model cards, change mgmt, pipeline |
| A.7 Data | Data governance, provenance, retention |
| A.8 Information | Transparency, notices, docs |
| A.9 Use | Human oversight, acceptable use |
| A.10 Third parties | Subprocessor register, model cards |

## 4. EU AI Act obligations
- Art. 4 AI literacy — training + documentation.
- Art. 50 transparency — AI notice, content marking, public-interest disclosure by deployer.
- Art. 9–15 (high-risk) — not high-risk by design; customer must comply if it embeds Sunnyware in high-risk use.
- Art. 26, 72–73 (deployer/post-market) — monitoring, incidents, cooperation.
- GPAI Art. 53–55 — Sunnyware is a deployer, not a provider.

## 5. Transparency
- UI: AI notice + AI-generated footer.
- API: `X-AI-Generated: true`, `X-AI-System: Sunnyware`.
- `/api/compliance/transparency`, `/api/compliance/ai-disclosure`.

## 6. Human oversight
AI is decision support; users can edit, ignore, stop, escalate. HITL/approval available.
No solely automated decisions with legal/significant effects without human in the loop.

## 7. AI literacy (Art. 4)
Audience: staff, contractors, customer admins. Topics: capability/limits, hallucination,
prompt injection, privacy, bias, oversight, incident reporting. See AI_LITERACY.md.

## 8. Incidents & post-market
Preserve logs, notify security@, assess reportability, root cause, corrective action.
Post-market: compliance_check, evals, chat audit, metrics.
"""

PRIVACY_MD = """# Privacy & Data Governance

> GDPR / CCPA / EU Data Act / DPDP / PIPL readiness. Not legal advice.

## 1. Roles
Customer = controller for customer content; Sunnyware = processor for that content and
controller for account/security/billing. Privacy contact: privacy@sunnyware.app
(forwarded to owner).

## 2. Data categories
- Account/auth: email, user ID, API key, 2FA.
- Chat/AI: prompts, responses, tool calls, session metadata.
- Files/RAG: uploaded docs, chunks, embeddings.
- Billing: org, plan, invoice, Paddle IDs (no card data).
- Security/audit: IP, UA, request IDs, audit chain.
- Telemetry: usage, latency, errors.

## 3. Lawful basis
Contract (service, billing); legitimate interest (security, fraud prevention, improvement);
legal obligation (tax, lawful requests); consent (optional analytics/marketing).

## 4. Retention
Chat: until user deletes. Files: until user deletes. Audit: 365 days. Billing: 7 years.
Backups: per infra.

## 5. Data subject rights
Access, correction, deletion, export, restriction, objection. Request via
privacy@sunnyware.app or `/api/compliance/data-processing`. Verify identity; respond
within GDPR 1 month / CCPA 45 days.

## 6. GDPR Art. 22
No solely automated decisions with legal/significant effects. AI output is decision support;
human can review/override. Customer high-risk use must add human intervention, express
viewpoint, contest.

## 7. DPIA
Required for high-risk processing. Template/record: compliance/ai_risk_register.json.

## 8. International transfers
Providers with DPAs/SCCs/IDTA. See subprocessor register.

## 9. Subprocessors
See `compliance/subprocessors.json`. Material changes notified.

## 10. EU Data Act
Chat/file export in JSON/Markdown. Switching support; no switching charges from 12 Jan 2027.

## 11. AI training
Sunnyware does not train foundation models on customer data. Third-party LLM providers
process prompts under their terms. Local model runs in-space.

## 12. Breach
Notify DPA within 72h where required; notify affected customers/data subjects if high risk.
See incident response in CYBERSECURITY_CRA_NIS2_DORA.md.
"""

CRA_MD = """# Cybersecurity, CRA, NIS2, DORA, PLD

> Not legal advice. CRA reporting from 11 Sep 2026; main obligations 11 Dec 2027.

## 1. EU Cyber Resilience Act
- **SBOM**: compliance/sbom.cdx.json (regenerate: `python scripts/generate_sbom.py`).
- **Vulnerability handling**: triage → risk → remediation → advisory.
- **CVD**: VULNERABILITY_DISCLOSURE.md + security.txt.
- **Security updates**: support period; update policy.
- **Incident reporting**:
  - Actively exploited vulnerability: early warning 24h, notification 72h, final 14 days after fix.
  - Severe incident: final 1 month.
- **Technical documentation / risk assessment**: this folder.
- **CE marking**: roadmap.

## 2. NIS2
If in-scope: early warning 24h; notification 72h; final 1 month. Supply-chain security,
MFA, encryption, logging, BCP, vulnerability handling, management accountability.

## 3. DORA
ICT third-party register (subprocessors.json). Contractual clauses: access, audit,
information rights, sub-outsourcing, exit, data return. Incident support for customer's
DORA reporting. Resilience: backups, failover, multi-provider LLM fallback.

## 4. EU PLD 2024/2853 (applies 9 Dec 2026)
Software/AI is a product. Maintain defect/incident records; secure-by-default; update and
recall process. Review liability insurance and contract terms.

## 5. Secure development
CI: pre_push_check, SonarCloud, security_pre_deploy, security_post_deploy. Code review,
dependency pinning, SBOM, secrets scanning, audit chain, OTS proofs. Least privilege,
sandboxed python_eval, tool permissions, rate limits, HITL.

## 6. Vulnerability disclosure
See VULNERABILITY_DISCLOSURE.md; security.txt at `/.well-known/security.txt`.

## 7. Incident response
Detect → triage → contain → eradicate → recover. Preserve logs/audit chain; open incident
ticket; notify security@. Assess GDPR 72h, CRA 24h/72h/14d/1mo, NIS2 24h/72h/1mo,
DORA customer timelines. Post-incident review.
"""

VULN_MD = """# Vulnerability Disclosure Policy (CVD)

## Scope
Sunnyware web app, APIs, Hugging Face Space, Cloudflare Worker, repository.

## How to report
Email shamiur@engineer.com (subject "VULNERABILITY"), or use `/.well-known/security.txt`.
Include reproduction steps, impact, affected URL/commit, contact.

## What to expect
Acknowledgment within 3 business days. Triage and severity. Aim to remediate critical/high
within 30 days where feasible. Coordinated disclosure: default 90 days or agreed timeline.
Please do not access other users' data, disrupt service, or disclose before coordination.

## Safe harbour
No legal action for good-faith research that respects this policy and applicable law.

## CRA reporting
Actively exploited vulnerabilities: early warning 24h, notification 72h, final report 14
days after fix; severe incidents within 1 month.
"""

ACCESS_MD = """# Accessibility Statement (EAA / WCAG 2.1 AA)

Sunnyware aims to meet WCAG 2.1 Level AA and EN 301 549 for web UI.

## Measures
- `lang="en"` on the document.
- Keyboard-operable controls; visible focus where applicable.
- AI disclosure `role="note"`.
- Text alternatives for meaningful icons.
- Colour contrast target; responsive zoom; no reliance on colour alone.

## Known limitations / roadmap
- Full WCAG 2.1 AA external audit on roadmap.
- Some complex charts/tool outputs may lack full text alternatives.
- Third-party embeds have own statements.

## Feedback
shamiur@engineer.com. Target response: 10 business days.
"""

US_MD = """# US & International AI Law Readiness

> Dates can change; verify current status. Not legal advice.

## United States
- **Colorado AI Act** (SB 24-205, replaced by SB 26-189; 1 Jan 2027): risk management,
  impact assessments, notices. Sunnyware maintains risk register + notice; customers using
  high-risk/ADMT must complete impact assessments.
- **California SB 53 (TFAIA)** (1 Jan 2026): frontier-model developers. Sunnyware is not one.
- **California SB 942** (2 Aug 2026): GenAI >1M monthly users. Below threshold; implements
  content labels + provenance roadmap.
- **Texas TRAIGA (HB 149)** (1 Jan 2026) / **Utah AI amendments**: AI interaction notice,
  no deceptive AI, no social scoring. Implemented via UI notice.
- **CCPA/CPRA ADMT** (risk assessments 2027): maintain assessments if thresholds met.

## China
AI-generated synthetic content labeling measures (1 Sep 2025): explicit + implicit labels;
no malicious removal/tampering. Implemented globally.

## South Korea
AI Basic Act (22 Jan 2026): pre-notice for high-impact/generative AI; label generative
output/deepfakes; 1-year grace. Implemented via notice + content marking.

## Japan
AI Promotion Act (Act No. 53 of 2025; Sep 2025): soft law; transparency + innovation.

## India
AI Governance Guidelines (Nov 2025); IT Rules 2026 for AI-generated/deepfake content;
DPDP Act 2023. Risk-based governance; labels; grievance contact.

## Brazil
PL 2338/2023: pending; monitor.

## Canada
AIDA lapsed Jan 2025; no comprehensive law; PIPEDA + provincial privacy law apply.

## UK
No AI Act; sectoral / soft law; UK GDPR Art. 22 + ICO guidance.
"""

MATRIX_MD = """# Control Matrix (summary)

| ID | Control | Laws | Evidence |
|---|---|---|---|
| C-01 | AI policy & governance roles | ISO 42001, AI Act Art. 4/17 | AI_GOVERNANCE.md |
| C-02 | AI risk classification & register | AI Act Art. 6/Annex III, NIST MAP | ai_risk_register.json |
| C-03 | AI interaction notice | AI Act Art. 50(1), TX/UT/KR | chat.html, /api/compliance/ai-disclosure |
| C-04 | AI content marking | AI Act Art. 50(2), CA SB942, CN | X-AI-Generated, UI notice |
| C-05 | Human oversight | AI Act Art. 14, GDPR Art. 22 | HITL, docs |
| C-06 | AI literacy | AI Act Art. 4 | AI_LITERACY.md |
| C-07 | Data governance / DPIA | GDPR Art. 35, AI Act Art. 10 | PRIVACY_AND_DATA_GOVERNANCE.md |
| C-08 | Technical documentation | AI Act Art. 11/Annex IV | docs/compliance/ |
| C-09 | Logging / record-keeping | AI Act Art. 12 | audit chain, chat audit |
| C-10 | Accuracy/robustness/cybersecurity | AI Act Art. 15, CRA | CI, security docs |
| C-11 | SBOM | CRA | compliance/sbom.cdx.json |
| C-12 | CVD / security.txt | CRA/NIS2 | security.txt |
| C-13 | Incident response | CRA/NIS2/DORA/GDPR/AI Act | CRA doc |
| C-14 | Supply-chain security | NIS2/DORA/CRA | subprocessors.json |
| C-15 | Data subject rights | GDPR/CCPA | DSR process |
| C-16 | Accessibility | EAA | ACCESSIBILITY.md |
| C-17 | Model/provider governance | AI Act GPAI | model_cards.json |
| C-18 | Post-market monitoring | AI Act Art. 72 | compliance_check, evals |
"""

EVIDENCE_MD = """# Evidence & Verification

## Commands
- `python scripts/compliance_check.py`
- `python scripts/generate_sbom.py`
- `python scripts/verify_attestations.py`
- `python scripts/verify_chain.py`

## Endpoints
- `/api/compliance/status`
- `/api/compliance/ai-inventory`
- `/api/compliance/risk-register`
- `/api/compliance/model-registry`
- `/api/compliance/transparency`
- `/api/compliance/ai-disclosure`
- `/api/compliance/data-processing`
- `/api/compliance/subprocessors`
- `/api/compliance/control-matrix`
- `/api/compliance/sbom`
- `/.well-known/security.txt`

## Evidence files
- `COMPLIANCE.md`, `docs/compliance/*.md`, `compliance/*.json`
- `reports/compliance/compliance_report.md` / `.json`
- `reports/latest/MANIFEST.json`, `reports/CHAIN.json`
- `proofs/ots_snapshot.txt` + `.ots`

## Updating
Edit docs under `docs/compliance/`; update registers under `compliance/`;
`python scripts/generate_sbom.py`; `python scripts/compliance_check.py`;
ship with `python scripts/ship.py`.
"""

TERMS_MD = """# AI Terms Addendum (customer-facing summary)

1. **AI system** — Sunnyware uses AI models and tools. Outputs may be inaccurate,
   incomplete, or biased. Verify before relying on them.
2. **No high-risk use without safeguards** — Do not use Sunnyware for biometrics, critical
   infrastructure, education, employment, essential services, law enforcement, migration,
   or justice decisions without your own legal review, human oversight, and conformity
   assessment.
3. **Human oversight** — Keep a human in the loop for decisions with legal or similarly
   significant effects; you must be able to review, override, and contest AI outputs.
4. **Prohibited uses** — No social scoring, manipulation, untargeted scraping, real-time
   biometrics, emotion recognition in workplace/education, unlawful discrimination.
5. **Transparency** — We tell users they interact with AI and mark AI-generated content.
   Do not remove or tamper with labels.
6. **Data** — We do not train foundation models on your data. Third-party model providers
   process prompts under their terms; see subprocessors.
7. **Compliance** — You are responsible for your jurisdiction-specific obligations
   (e.g. Colorado, California, China, Korea, EU high-risk). We provide docs to support you.
8. **Contact** — shamiur@engineer.com.
"""

ROADMAP_MD = """# Compliance Roadmap

- C2PA/content-credential watermarking for images/audio/video.
- ISO/IEC 42001 certification and internal audit cycle.
- SOC 2 Type II audit.
- CRA CE marking/conformity assessment.
- Automated DSR portal and DPIA workflow.
- CRA/NIS2/DORA incident-reporting automation and authority templates.
- Full WCAG 2.1 AA external audit.
- China/Korea localization and local legal review.
- High-risk AI conformity assessment if scope changes.
- Annual AI risk/impact assessment and management review.
"""

LITERACY_MD = """# AI Literacy (EU AI Act Art. 4)

Audience: staff, contractors, customer admins.

## Topics
- Capabilities and limits of the AI system.
- Hallucination and how to verify outputs.
- Prompt injection and adversarial inputs.
- Data privacy and confidential-data handling.
- Bias, fairness, and prohibited uses.
- Human oversight and escalation.
- Incident reporting to security@.

## Delivery
- Onboarding document (this file) + annual refresh.
- Training records retained.
- Customer admins directed to `docs/compliance/AI_TERMS_ADDENDUM.md`.
"""

DOCS = {
    "COMPLIANCE.md": COMPLIANCE_MD,
    "docs/compliance/README.md": INDEX_MD,
    "docs/compliance/AI_GOVERNANCE.md": AI_GOV_MD,
    "docs/compliance/PRIVACY_AND_DATA_GOVERNANCE.md": PRIVACY_MD,
    "docs/compliance/CYBERSECURITY_CRA_NIS2_DORA.md": CRA_MD,
    "docs/compliance/VULNERABILITY_DISCLOSURE.md": VULN_MD,
    "docs/compliance/ACCESSIBILITY.md": ACCESS_MD,
    "docs/compliance/US_AND_INTERNATIONAL.md": US_MD,
    "docs/compliance/CONTROL_MATRIX.md": MATRIX_MD,
    "docs/compliance/EVIDENCE_AND_VERIFICATION.md": EVIDENCE_MD,
    "docs/compliance/AI_TERMS_ADDENDUM.md": TERMS_MD,
    "docs/compliance/ROADMAP.md": ROADMAP_MD,
    "docs/compliance/AI_LITERACY.md": LITERACY_MD,
}

# ─────────────────────────────────────────────────────────────────────
# JSON registers
# ─────────────────────────────────────────────────────────────────────

AI_INVENTORY = {
    "schema": "sunnyware.ai_inventory.v1",
    "updated_at": "2026-12-18",
    "systems": [
        {
            "id": "sunnyware-agent",
            "name": "Sunnyware AI Agent",
            "role": "provider",
            "description": "Multi-tool AI assistant with chat, RAG, sandboxed code, and workflow tools.",
            "risk_classification": "limited-risk",
            "annex_iii_high_risk": False,
            "transparency_measures": [
                "UI AI interaction notice",
                "X-AI-Generated response header",
                "AI transparency endpoint",
                "AI content provenance roadmap",
            ],
            "human_oversight": "Users can edit, stop, escalate; HITL/approval config available.",
            "model_providers": ["groq", "pollinations", "gemini", "openrouter", "huggingface",
                                "cerebras", "sambanova", "wusrouter", "orcarouter", "local"],
            "deployment": "Hugging Face Spaces + Cloudflare Worker",
            "data_categories": ["chat messages", "uploaded files", "tool outputs", "telemetry"],
        },
        {
            "id": "sunnyware-rag",
            "name": "Sunnyware RAG",
            "role": "provider",
            "description": "Retrieval-augmented generation over user documents.",
            "risk_classification": "limited-risk",
            "annex_iii_high_risk": False,
            "transparency_measures": ["RAG document provenance", "retrieval logs"],
            "human_oversight": "User reviews retrieved content and answers.",
        },
        {
            "id": "sunnyware-evals",
            "name": "Sunnyware Evals",
            "role": "provider",
            "description": "Quality evaluation suite for agent outputs.",
            "risk_classification": "minimal-risk",
            "annex_iii_high_risk": False,
            "transparency_measures": ["eval reports", "compliance_check"],
            "human_oversight": "Human review of eval results.",
        },
    ],
}

AI_RISKS = {
    "schema": "sunnyware.ai_risk_register.v1",
    "updated_at": "2026-12-18",
    "risks": [
        {"id": "R-01", "risk": "Hallucination / inaccurate output", "likelihood": "high",
         "impact": "high", "mitigation": "Disclaimers, human verification, eval suite, citations",
         "owner": "AI Governance"},
        {"id": "R-02", "risk": "Prompt injection / tool misuse", "likelihood": "high",
         "impact": "high", "mitigation": "Sandbox, AST validation, allowlists, HITL, logging",
         "owner": "Security"},
        {"id": "R-03", "risk": "Sensitive data leakage via prompts/logs", "likelihood": "medium",
         "impact": "high", "mitigation": "Tenant isolation, retention, access control, redaction",
         "owner": "Privacy"},
        {"id": "R-04", "risk": "Third-party model outage/change", "likelihood": "medium",
         "impact": "medium", "mitigation": "Multi-provider fallback, local model, model registry",
         "owner": "Engineering"},
        {"id": "R-05", "risk": "Bias / discrimination", "likelihood": "medium",
         "impact": "medium", "mitigation": "Eval datasets, disclaimers, no high-risk decisions",
         "owner": "AI Governance"},
        {"id": "R-06", "risk": "IP / copyright", "likelihood": "medium", "impact": "medium",
         "mitigation": "Provider terms, no training, content labels", "owner": "Legal"},
        {"id": "R-07", "risk": "Supply-chain compromise", "likelihood": "medium",
         "impact": "high", "mitigation": "SBOM, pinning, CI checks, SonarCloud, OTS",
         "owner": "Security"},
        {"id": "R-08", "risk": "Excessive agency", "likelihood": "medium", "impact": "medium",
         "mitigation": "Approval flows, HITL, rate limits, tool permissions",
         "owner": "Engineering"},
        {"id": "R-09", "risk": "Availability / DoS", "likelihood": "medium", "impact": "medium",
         "mitigation": "Timeouts, circuit breakers, rate limits", "owner": "Engineering"},
        {"id": "R-10", "risk": "Regulatory change", "likelihood": "medium", "impact": "medium",
         "mitigation": "Compliance owner, quarterly review", "owner": "AI Governance"},
        {"id": "R-11", "risk": "Cross-border transfer", "likelihood": "medium",
         "impact": "medium", "mitigation": "DPAs/SCCs, subprocessor register", "owner": "Privacy"},
        {"id": "R-12", "risk": "Accessibility failure", "likelihood": "medium",
         "impact": "medium", "mitigation": "WCAG target, statement, audit roadmap",
         "owner": "Engineering"},
    ],
}

DPR = {
    "schema": "sunnyware.dpr.v1",
    "updated_at": "2026-12-18",
    "activities": [
        {"id": "P-01", "activity": "Account & authentication",
         "data": "email, user ID, API key, 2FA", "purpose": "Provide account, security",
         "lawful_basis": "Contract / legitimate interest",
         "recipients": "Hugging Face, Cloudflare", "retention": "Account lifetime + legal",
         "transfers": "EU/US"},
        {"id": "P-02", "activity": "Chat / AI inference",
         "data": "prompts, messages, tool calls, outputs", "purpose": "Provide AI assistant",
         "lawful_basis": "Contract / legitimate interest",
         "recipients": "LLM providers, Hugging Face", "retention": "User-controlled + logs 365d",
         "transfers": "Global"},
        {"id": "P-03", "activity": "Files / RAG",
         "data": "uploaded documents, chunks, embeddings", "purpose": "Document Q&A",
         "lawful_basis": "Contract", "recipients": "Hugging Face", "retention": "Until user deletes",
         "transfers": "EU/US"},
        {"id": "P-04", "activity": "Billing",
         "data": "org, plan, invoice, Paddle IDs", "purpose": "Payments",
         "lawful_basis": "Contract / legal", "recipients": "Paddle", "retention": "7 years",
         "transfers": "EU/US"},
        {"id": "P-05", "activity": "Security & audit",
         "data": "IP, UA, request IDs, audit chain", "purpose": "Security, compliance",
         "lawful_basis": "Legitimate interest / legal", "recipients": "Hugging Face, Cloudflare",
         "retention": "365 days", "transfers": "EU/US"},
        {"id": "P-06", "activity": "Telemetry/metrics",
         "data": "usage counters, latency, errors", "purpose": "Improve service",
         "lawful_basis": "Legitimate interest", "recipients": "Internal",
         "retention": "Aggregated / short", "transfers": "N/A"},
        {"id": "P-07", "activity": "Local model inference",
         "data": "prompts", "purpose": "Offline inference", "lawful_basis": "Contract",
         "recipients": "None (in-space)", "retention": "Ephemeral", "transfers": "None"},
    ],
}

SUBPROCESSORS = {
    "schema": "sunnyware.subprocessors.v1",
    "updated_at": "2026-12-18",
    "subprocessors": [
        {"name": "Hugging Face", "purpose": "Application hosting / Space", "region": "EU/US",
         "notes": "Primary hosting"},
        {"name": "Cloudflare", "purpose": "DNS, CDN, WAF, Worker proxy", "region": "Global",
         "notes": "Custom domain routing"},
        {"name": "Paddle", "purpose": "Payments and subscriptions", "region": "EU/US",
         "notes": "Card data handled by Paddle"},
        {"name": "GitHub", "purpose": "Source hosting, CI", "region": "US",
         "notes": "Repository and Actions"},
        {"name": "SonarCloud", "purpose": "Static code analysis", "region": "EU",
         "notes": "Code metadata"},
        {"name": "OpenTimestamps", "purpose": "Blockchain timestamp anchoring", "region": "Global",
         "notes": "Hashes only"},
        {"name": "Groq", "purpose": "LLM inference", "region": "US", "notes": "Prompt processing"},
        {"name": "Google Gemini", "purpose": "LLM inference", "region": "Global",
         "notes": "Prompt processing"},
        {"name": "OpenRouter", "purpose": "LLM routing", "region": "US", "notes": "Prompt processing"},
        {"name": "Hugging Face Inference", "purpose": "LLM inference", "region": "Global",
         "notes": "Prompt processing"},
        {"name": "Cerebras", "purpose": "LLM inference", "region": "US", "notes": "Prompt processing"},
        {"name": "SambaNova", "purpose": "LLM inference", "region": "US", "notes": "Prompt processing"},
        {"name": "Pollinations", "purpose": "Image generation", "region": "Global",
         "notes": "Prompt processing"},
        {"name": "Resend", "purpose": "Transactional email", "region": "US", "notes": "If configured"},
        {"name": "Slack", "purpose": "Notifications/integration", "region": "US",
         "notes": "If configured"},
    ],
}

MODEL_CARDS = {
    "schema": "sunnyware.model_cards.v1",
    "updated_at": "2026-12-18",
    "models": [
        {"id": "local-qwen2.5-0.5b", "type": "local",
         "model": "qwen2.5-0.5b-instruct-q4_k_m.gguf", "provider": "local llama.cpp",
         "purpose": "local fallback inference",
         "limitations": "small model; limited reasoning; verify outputs",
         "training_data": "not trained by Sunnyware",
         "license": "upstream model license; verify"},
        {"id": "third-party-llms", "type": "api",
         "providers": ["groq", "gemini", "openrouter", "huggingface", "cerebras", "sambanova",
                       "wusrouter", "orcarouter", "pollinations"],
         "purpose": "primary LLM inference",
         "limitations": "provider-dependent; terms and data handling vary",
         "training_data": "not trained by Sunnyware", "license": "provider terms"},
    ],
}

CONTROL_MATRIX = {
    "schema": "sunnyware.control_matrix.v1",
    "updated_at": "2026-12-18",
    "controls": [
        {"id": "C-01", "control": "AI policy & governance roles",
         "laws": ["ISO 42001", "EU AI Act Art. 4/17"],
         "evidence": ["docs/compliance/AI_GOVERNANCE.md"]},
        {"id": "C-02", "control": "AI risk classification & register",
         "laws": ["EU AI Act Art. 6/Annex III", "NIST MAP"],
         "evidence": ["compliance/ai_risk_register.json"]},
        {"id": "C-03", "control": "AI interaction notice",
         "laws": ["EU AI Act Art. 50(1)", "Texas TRAIGA", "Utah", "Korea"],
         "evidence": ["static/chat.html", "/api/compliance/ai-disclosure"]},
        {"id": "C-04", "control": "AI content marking",
         "laws": ["EU AI Act Art. 50(2)", "California SB 942", "China labeling"],
         "evidence": ["X-AI-Generated header", "UI notice"]},
        {"id": "C-05", "control": "Human oversight",
         "laws": ["EU AI Act Art. 14", "GDPR Art. 22"],
         "evidence": ["HITL config", "docs"]},
        {"id": "C-06", "control": "AI literacy", "laws": ["EU AI Act Art. 4"],
         "evidence": ["docs/compliance/AI_LITERACY.md"]},
        {"id": "C-07", "control": "Data governance / DPIA",
         "laws": ["GDPR Art. 35", "EU AI Act Art. 10"],
         "evidence": ["docs/compliance/PRIVACY_AND_DATA_GOVERNANCE.md"]},
        {"id": "C-08", "control": "Technical documentation",
         "laws": ["EU AI Act Art. 11/Annex IV"], "evidence": ["docs/compliance/"]},
        {"id": "C-09", "control": "Logging / record-keeping", "laws": ["EU AI Act Art. 12"],
         "evidence": ["audit chain", "chat audit"]},
        {"id": "C-10", "control": "Accuracy/robustness/cybersecurity",
         "laws": ["EU AI Act Art. 15", "CRA"], "evidence": ["CI checks", "security docs"]},
        {"id": "C-11", "control": "SBOM", "laws": ["CRA"],
         "evidence": ["compliance/sbom.cdx.json"]},
        {"id": "C-12", "control": "CVD / security.txt", "laws": ["CRA/NIS2"],
         "evidence": ["compliance/security.txt"]},
        {"id": "C-13", "control": "Incident response",
         "laws": ["CRA/NIS2/DORA/GDPR/AI Act"],
         "evidence": ["docs/compliance/CYBERSECURITY_CRA_NIS2_DORA.md"]},
        {"id": "C-14", "control": "Supply-chain security", "laws": ["NIS2/DORA/CRA"],
         "evidence": ["compliance/subprocessors.json"]},
        {"id": "C-15", "control": "Data subject rights", "laws": ["GDPR/CCPA"],
         "evidence": ["DSR process"]},
        {"id": "C-16", "control": "Accessibility", "laws": ["EAA"],
         "evidence": ["docs/compliance/ACCESSIBILITY.md"]},
        {"id": "C-17", "control": "Model/provider governance", "laws": ["EU AI Act GPAI"],
         "evidence": ["compliance/model_cards.json"]},
        {"id": "C-18", "control": "Post-market monitoring", "laws": ["EU AI Act Art. 72"],
         "evidence": ["compliance_check", "evals"]},
    ],
}

REGISTERS = {
    "compliance/ai_system_inventory.json": AI_INVENTORY,
    "compliance/ai_risk_register.json": AI_RISKS,
    "compliance/data_processing_register.json": DPR,
    "compliance/subprocessors.json": SUBPROCESSORS,
    "compliance/model_cards.json": MODEL_CARDS,
    "compliance/control_matrix.json": CONTROL_MATRIX,
}

SECURITY_TXT = """Contact: mailto:shamiur@engineer.com
Expires: 2027-12-31T23:59:59Z
Preferred-Languages: en
Canonical: https://sunnyware.app/.well-known/security.txt
Policy: https://sunnyware.app/api/compliance/transparency
Acknowledgments: https://sunnyware.app/api/compliance/status
"""

# ─────────────────────────────────────────────────────────────────────
# SBOM generator
# ─────────────────────────────────────────────────────────────────────

SBOM_PY = r'''#!/usr/bin/env python3
"""Generate CycloneDX-style SBOM from requirements files."""
import json, re, sys
from pathlib import Path
from importlib import metadata

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "compliance" / "sbom.cdx.json"

def version_of(name):
    try:
        return metadata.version(name)
    except Exception:
        return "UNKNOWN"

def license_of(name):
    try:
        md = metadata.metadata(name) or {}
        lic = md.get("License-Expression") or md.get("License") or ""
        lic = lic.splitlines()[0].strip() if lic else ""
        return lic or "NOASSERTION"
    except Exception:
        return "NOASSERTION"

def read_reqs(path):
    pkgs = {}
    if not path.exists():
        return pkgs
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+)(?:==([^;\s]+))?", line)
        if m:
            name = m.group(1)
            ver = m.group(2) or version_of(name)
            pkgs[name] = ver
    return pkgs

def main():
    pkgs = {}
    for req in ("requirements.txt", "requirements-ci.txt"):
        pkgs.update(read_reqs(REPO / req))
    for dist in metadata.distributions():
        name = (dist.metadata.get("Name") or "").strip()
        if name:
            pkgs.setdefault(name, dist.version or "UNKNOWN")

    components = []
    for name, ver in sorted(pkgs.items(), key=lambda x: x[0].lower()):
        purl = f"pkg:pypi/{name}@{ver}"
        components.append({
            "type": "library",
            "bom-ref": purl,
            "name": name,
            "version": ver,
            "purl": purl,
            "licenses": [{"license": {"name": license_of(name)}}],
        })

    try:
        init = (REPO / "src" / "sunnyware" / "__init__.py").read_text(encoding="utf-8")
        m = re.search(r'__version__\s*=\s*["\']([^"\']+)', init)
        ver = m.group(1) if m else "unknown"
    except Exception:
        ver = "unknown"

    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {"type": "application", "name": "sunnyware", "version": ver},
            "tools": [{"vendor": "Sunnyware", "name": "generate_sbom.py"}],
        },
        "components": components,
        "dependencies": [
            {"ref": f"sunnyware@{ver}",
             "dependsOn": [c["bom-ref"] for c in components]}
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(bom, indent=2), encoding="utf-8")
    print(f"SBOM written: {OUT} ({len(components)} components)")

if __name__ == "__main__":
    main()
'''

# ─────────────────────────────────────────────────────────────────────
# Compliance checker
# ─────────────────────────────────────────────────────────────────────

CHECK_PY = r'''#!/usr/bin/env python3
"""Validate compliance artifacts and controls."""
import json, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

REQUIRED = [
    "COMPLIANCE.md",
    "docs/compliance/README.md",
    "docs/compliance/AI_GOVERNANCE.md",
    "docs/compliance/PRIVACY_AND_DATA_GOVERNANCE.md",
    "docs/compliance/CYBERSECURITY_CRA_NIS2_DORA.md",
    "docs/compliance/VULNERABILITY_DISCLOSURE.md",
    "docs/compliance/ACCESSIBILITY.md",
    "docs/compliance/US_AND_INTERNATIONAL.md",
    "docs/compliance/CONTROL_MATRIX.md",
    "docs/compliance/EVIDENCE_AND_VERIFICATION.md",
    "docs/compliance/AI_TERMS_ADDENDUM.md",
    "docs/compliance/AI_LITERACY.md",
    "docs/compliance/ROADMAP.md",
    "compliance/ai_system_inventory.json",
    "compliance/ai_risk_register.json",
    "compliance/data_processing_register.json",
    "compliance/subprocessors.json",
    "compliance/model_cards.json",
    "compliance/control_matrix.json",
    "compliance/sbom.cdx.json",
    "compliance/security.txt",
]

def main():
    checks = []
    missing = [f for f in REQUIRED if not (REPO / f).exists()]
    checks.append(("required artifacts present", not missing,
                   f"missing={missing}" if missing else "ok"))

    json_ok = True
    json_errors = []
    for f in REQUIRED:
        if f.endswith(".json"):
            try:
                json.loads((REPO / f).read_text(encoding="utf-8"))
            except Exception as e:
                json_ok = False
                json_errors.append(f"{f}: {type(e).__name__}")
    checks.append(("JSON registers valid", json_ok,
                   "; ".join(json_errors) if json_errors else "ok"))

    try:
        bom = json.loads((REPO / "compliance/sbom.cdx.json").read_text(encoding="utf-8"))
        n = len(bom.get("components", []))
        checks.append(("SBOM has components", n >= 10, f"{n} components"))
    except Exception as e:
        checks.append(("SBOM has components", False, str(e)))

    try:
        chat = (REPO / "static/chat.html").read_text(encoding="utf-8", errors="replace")
        checks.append(("UI AI disclosure present",
                       ("AI system" in chat) and ("AI-generated" in chat or "AI generated" in chat),
                       "chat.html"))
        checks.append(("HTML lang attribute", ('lang="en"' in chat or "lang='en'" in chat),
                       "chat.html"))
    except Exception as e:
        checks.append(("UI AI disclosure present", False, str(e)))
        checks.append(("HTML lang attribute", False, str(e)))

    try:
        main_py = (REPO / "src/sunnyware/main.py").read_text(encoding="utf-8", errors="replace")
        checks.append(("compliance router registered", "compliance_routes" in main_py, "main.py"))
        checks.append(("X-AI-Generated header marker", "X-AI-Generated" in main_py, "main.py"))
    except Exception as e:
        checks.append(("compliance router registered", False, str(e)))
        checks.append(("X-AI-Generated header marker", False, str(e)))

    try:
        sec = (REPO / "compliance/security.txt").read_text(encoding="utf-8")
        checks.append(("security.txt has Contact", "Contact:" in sec, "compliance/security.txt"))
    except Exception as e:
        checks.append(("security.txt has Contact", False, str(e)))

    try:
        inv = json.loads((REPO / "compliance/ai_system_inventory.json").read_text(encoding="utf-8"))
        checks.append(("AI inventory has systems", len(inv.get("systems", [])) >= 1,
                       "ai_system_inventory.json"))
    except Exception as e:
        checks.append(("AI inventory has systems", False, str(e)))

    passed = sum(1 for _, ok, _ in checks if ok)
    total = len(checks)
    fails = [c for c in checks if not c[1]]

    print(f"Compliance checks: {passed}/{total} passed")
    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} — {detail}")

    report_dir = REPO / "reports" / "compliance"
    report_dir.mkdir(parents=True, exist_ok=True)
    md = "# Compliance Report\n\n" + "\n".join(
        f"- {'PASS' if ok else 'FAIL'}: {name} ({detail})" for name, ok, detail in checks
    ) + f"\n\nScore: {passed}/{total}\n"
    (report_dir / "compliance_report.md").write_text(md, encoding="utf-8")
    (report_dir / "compliance_report.json").write_text(
        json.dumps({"passed": passed, "total": total, "checks": [
            {"name": n, "ok": ok, "detail": d} for n, ok, d in checks
        ]}, indent=2), encoding="utf-8"
    )
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main())
'''

# ─────────────────────────────────────────────────────────────────────
# Compliance router
# ─────────────────────────────────────────────────────────────────────

ROUTE_PY = r'''"""Compliance API: AI transparency, inventory, registers, security.txt."""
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
'''

# ─────────────────────────────────────────────────────────────────────
# Patch main.py
# ─────────────────────────────────────────────────────────────────────

MAIN_BLOCK = '''

# --- Compliance routes and AI transparency headers ---
try:
    from .routes import compliance as _compliance_routes
    app.include_router(_compliance_routes.router)
except Exception as _e:
    print(f"[compliance] route load skipped: {type(_e).__name__}: {_e}")

try:
    @app.middleware("http")
    async def _ai_transparency_headers(request, call_next):
        response = await call_next(request)
        p = request.url.path
        if p.startswith("/api/agent") or p.startswith("/api/chat") or p.startswith("/api/compliance"):
            response.headers["X-AI-Generated"] = "true"
            response.headers["X-AI-System"] = "Sunnyware"
            response.headers["X-AI-Transparency"] = "https://sunnyware.app/api/compliance/transparency"
        return response
except Exception as _e:
    print(f"[compliance] middleware skipped: {type(_e).__name__}: {_e}")
'''


def patch_main():
    p = REPO / "src/sunnyware/main.py"
    if not p.exists():
        print("main.py missing; skipping")
        return
    src = p.read_text(encoding="utf-8")
    if "Compliance routes and AI transparency headers" in src:
        print("main.py already patched")
        return
    marker = "if __name__ == \"__main__\":"
    if marker in src:
        idx = src.rfind(marker)
        src = src[:idx] + MAIN_BLOCK + "\n\n" + src[idx:]
    else:
        src += "\n" + MAIN_BLOCK
    p.write_text(src, encoding="utf-8")
    print("main.py patched (router + headers)")


# ─────────────────────────────────────────────────────────────────────
# Patch static/chat.html
# ─────────────────────────────────────────────────────────────────────

def patch_chat():
    p = REPO / "static/chat.html"
    if not p.exists():
        print("chat.html missing; skipping")
        return
    src = p.read_text(encoding="utf-8")

    # lang attribute
    m = re.search(r"<html([^>]*)>", src, re.I)
    if m and "lang=" not in m.group(1).lower():
        src = src[:m.start()] + f'<html lang="en"{m.group(1)}>' + src[m.end():]

    # body data attribute
    if "<body" in src and "data-ai-generated" not in src:
        src = re.sub(r"<body", '<body data-ai-generated="true"', src, count=1, flags=re.I)

    # meta
    if 'name="ai-generated"' not in src:
        if "</head>" in src:
            src = src.replace("</head>", '  <meta name="ai-generated" content="true">\n</head>', 1)

    # footer text
    old = "Sunnyware Agent can make mistakes · Powered by Sunnyware Orchestrator · Tool calls are logged"
    new = ("AI-generated content — you are interacting with an AI system. "
           "Verify important information. · Powered by Sunnyware Orchestrator · Tool calls are logged")
    if old in src:
        src = src.replace(old, new, 1)

    # visible disclosure banner
    if 'id="ai-disclosure"' not in src:
        banner = (
            '<div id="ai-disclosure" role="note" style="position:fixed;left:8px;bottom:8px;'
            'z-index:9999;max-width:340px;padding:6px 10px;background:rgba(0,0,0,.78);'
            'color:#fff;font-size:11px;line-height:1.4;border-radius:6px;">'
            'AI-generated content — you are interacting with an AI system. '
            '<a href="/api/compliance/transparency" style="color:#9ecbff;text-decoration:underline;">'
            'Learn more</a></div>'
        )
        if "</body>" in src.lower():
            idx = src.lower().rfind("</body>")
            src = src[:idx] + banner + "\n" + src[idx:]
        else:
            src += "\n" + banner

    p.write_text(src, encoding="utf-8")
    print("chat.html patched (lang, meta, footer, banner)")


# ─────────────────────────────────────────────────────────────────────
# Patch ship.py
# ─────────────────────────────────────────────────────────────────────

def patch_ship():
    p = REPO / "scripts/ship.py"
    if not p.exists():
        print("ship.py missing; skipping")
        return
    src = p.read_text(encoding="utf-8")
    if "compliance_check" in src:
        print("ship.py already patched")
        return

    # add to CRITICAL
    src = src.replace(
        '"verify_hashes", "commit_and_tag", "push_remotes",',
        '"verify_hashes", "commit_and_tag", "push_remotes", "compliance_check",',
    )

    # add call after verify_chain
    anchor = 'results.append(("verify_chain", "PASS" if ok else "FAIL", dur, "" if ok else "see above"))'
    insert = (
        anchor + "\n\n"
        '    ok, dur = run("Compliance check", [sys.executable, "scripts/compliance_check.py"])\n'
        '    results.append(("compliance_check", "PASS" if ok else "FAIL", dur, "" if ok else "see above"))'
    )
    if anchor in src:
        src = src.replace(anchor, insert, 1)
    else:
        print("ship.py: verify_chain anchor not found — CRITICAL updated only")

    p.write_text(src, encoding="utf-8")
    print("ship.py patched (CRITICAL + compliance_check call)")


# ─────────────────────────────────────────────────────────────────────
# main
# ─────────────────────────────────────────────────────────────────────

def main():
    print("=" * 70)
    print("  Sunnyware: add AI / software compliance framework")
    print("=" * 70 + "\n")

    written = 0
    for rel, content in DOCS.items():
        if w(rel, content):
            written += 1
    print(f"✓ docs: {len(DOCS)} files ({written} written)")

    for rel, obj in REGISTERS.items():
        if w(rel, json.dumps(obj, indent=2) + "\n"):
            written += 1
    print(f"✓ registers: {len(REGISTERS)} files")

    if w("compliance/security.txt", SECURITY_TXT):
        written += 1
    print("✓ security.txt")

    if w("scripts/generate_sbom.py", SBOM_PY):
        written += 1
    if w("scripts/compliance_check.py", CHECK_PY):
        written += 1
    if w("src/sunnyware/routes/compliance.py", ROUTE_PY):
        written += 1
    print("✓ scripts + compliance route")

    # patch
    patch_main()
    patch_chat()
    patch_ship()

    # SBOM
    print("\n▸ Generating SBOM…")
    subprocess.run([sys.executable, "scripts/generate_sbom.py"], cwd=REPO, check=True)

    # compliance check
    print("\n▸ Running compliance check…\n")
    rc = subprocess.run(
        [sys.executable, "scripts/compliance_check.py"], cwd=REPO
    ).returncode
    if rc != 0:
        print("\n✗ compliance check failed — fix items above before shipping")
        return 1

    # commit
    print("\n▸ Committing…")
    subprocess.run(["git", "add", "."], cwd=REPO, check=True)
    status = subprocess.run(["git", "status", "--porcelain"], cwd=REPO,
                            capture_output=True, text=True)
    if status.stdout.strip():
        subprocess.run(
            ["git", "commit", "-m",
             "feat(compliance): add AI/software compliance framework (docs, registers, routes, check)"],
            cwd=REPO,
        )
    else:
        print("  nothing to commit")

    # self-archive
    arch = REPO / "scripts" / "_archive"
    arch.mkdir(parents=True, exist_ok=True)
    shutil.move(__file__, arch / Path(__file__).name)
    subprocess.run(["git", "add", "."], cwd=REPO, check=True)
    subprocess.run(["git", "commit", "-m", "chore: archive apply_compliance_framework.py"],
                   cwd=REPO)

    print("\n✓ done. Run: python scripts/ship.py")
    if "--ship" in sys.argv:
        print("\n▸ Running ship.py…\n")
        return subprocess.run([sys.executable, "scripts/ship.py"], cwd=REPO).returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())