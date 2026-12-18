# Cybersecurity, CRA, NIS2, DORA, PLD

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
