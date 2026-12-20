# CivicLens evidence pack

Start with [Codex Evidence Pack](CODEX-EVIDENCE-PACK.md). The report explains the project, development lifecycle, evidence and limitations. The supporting files provide the audit trail.

- [Five-minute judge guide](JUDGE-READING-GUIDE.md) and [quality review](EVIDENCE-QUALITY-REVIEW.md)
- [Lifecycle timeline](LIFECYCLE-TIMELINE.md) and [structured timeline](lifecycle.csv)
- [Codex capabilities](CODEX-CAPABILITIES.md)
- [Model and reasoning discipline](MODEL-AND-REASONING-DISCIPLINE.md)
- [Application AI evaluation](APPLICATION-AI-EVALUATION.md)
- [Engineering decisions](ENGINEERING-DECISIONS.md)
- [Verification summary](VERIFICATION-SUMMARY.md)
- [Judging traceability](JUDGING-TRACEABILITY.md)
- [Evidence index](EVIDENCE-INDEX.md) and [limitations](LIMITATIONS.md)

## PDF

From the repository root, run `python3 submission/evidence-pack/render_pdf.py` with ReportLab installed. The script writes the report PDF to the ignored local outputs/pdf directory. The PDF is a standalone reading copy with a contents page and repository-relative source paths. The repository contains the source evidence and detailed references.

The final PDF also maps Understand, Plan, Build, Test, Review, Document, Ship and Automate to the recorded work and includes the Docker Hub acceptance.
