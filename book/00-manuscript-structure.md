# Manuscript Structure & Editorial Conventions

## Recommended Directory Structure

```text
book/
├── 00-title-and-premise.md         # Phase 1 planning
├── 00-table-of-contents.md         # Phase 1 planning
├── 00-evidence-map.md              # Phase 1 planning
├── 00-verification-status.md       # Phase 1 planning
├── 00-manuscript-structure.md      # Phase 1 planning (this file)
├── 00-evidence-gaps.md             # Phase 1 planning
├── 00-file-index.md                # Phase 1 planning
├── 00-front-matter.md              # Phase 5 compilation (title, copyright, verification legend)
├── 01-the-operational-problem.md   # Part One: Operational Foundations
├── ...
├── 35-final-architecture-review.md # Part Twelve: Career, Publishing & Review
├── appendices/
│   ├── appendix-a-glossary.md
│   ├── appendix-b-evidence-and-verification.md
│   ├── appendix-c-runbooks.md
│   ├── appendix-d-interview-qa.md
│   └── appendix-e-aws-verification-checklist.md
├── diagrams/                       # Repository-grounded ASCII & Mermaid/SVG sources
├── evidence/                       # Redacted CI & local verification snapshots
├── sources/                        # Line-numbered citation index
└── revisions/                      # Chapter review notes & changelog
```

## Front Matter Plan (`00-front-matter.md`)
- Title page, subtitle, repository URL (`https://github.com/Attrivishal/server-health-check`, `main`), and target audience.
- Publication disclaimer: clearly states that AWS infrastructure is `[TERRAFORM SOURCE ONLY]` until live deployment evidence is added, and all telemetry/fault-injection demos use local/synthetic or polite public endpoints.
- Verification Legend explaining all 9 status labels.

## Chapter & Appendix Conventions
- **35 chapters** grouped into **12 parts**, written one chapter per file and reviewed individually in Phase 3 before Phase 4 verification and Phase 5 compilation.
- **Every chapter ends with the 9-part completion contract:**
  1. Chapter Summary
  2. Key Terms
  3. Architecture Decision
  4. Failure Model
  5. Production Exercise
  6. Interview Explanation
  7. Review Questions
  8. Next Chapter Link
  9. Sources and Evidence (file paths, symbols, config keys, workflows, tests, GitHub links, line numbers, evidence labels, and explicit statement of what was not verified).
- **Appendices:**
  - **Appendix A (Glossary):** Precise definitions of every SRE, Python, networking, Docker, K8s, AWS, and Terraform term introduced.
  - **Appendix B (Evidence & Verification Status):** Full table of verified vs. source-only vs. unverified claims.
  - **Appendix C (Production Runbooks):** Quick-reference incident response steps.
  - **Appendix D (Interview Q&A):** 30-second, 2-minute, and senior-level answers.
  - **Appendix E (AWS Verification Checklist):** Exact pre-flight, apply, smoke-test, RDS restore, and `terraform destroy` gates required before changing any `[TERRAFORM SOURCE ONLY]` label to live.

## Source & Revision Conventions
- All AWS account IDs in examples use documentation placeholders (`123456789012`), never real credentials or root ARNs.
- Screenshots and logs must be sanitized before inclusion.
- Whenever repository code changes, affected chapters and `00-verification-status.md` must be re-verified and stamped with the commit SHA.
