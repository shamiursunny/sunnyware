# AI Governance (ISO/IEC 42001 & EU AI Act)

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
