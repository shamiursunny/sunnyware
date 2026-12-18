# Privacy & Data Governance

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
