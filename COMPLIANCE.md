# Sunnyware Compliance & Regulatory Alignment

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
