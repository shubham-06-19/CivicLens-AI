# Repository conventions

- Keep changes focused and explain non-obvious decisions in the relevant documentation.
- Use clear, consistent names; prefer small modules with explicit responsibilities.
- Do not add application functionality during project initialization tasks.
- Keep requirements, assumptions, proposals, and validated facts explicitly distinguished in product documentation.
- Use stable requirement IDs and preserve them across revisions; link acceptance criteria and validation methods to each requirement.
- Do not present a domain as operational until its acceptance criteria have evidence from a working implementation.
- Update documentation and examples when a change alters setup, behavior, or interfaces.
- Do not claim a command, test, benchmark, model, or environment detail was verified unless it was actually observed. State unavailable checks and their limits.
- Do not add generated files, local datasets, model weights, or build artifacts to source control.

# Evidence requirements

- For each task, add a dated execution record under `evidence/` using `evidence/task-execution-record-template.md`.
- Record commands and outcomes for checks that were run, plus any limitations or blockers.
- Link durable supporting artifacts from `evidence/evidence-index.md`; do not fabricate evidence or results.
- If any model is used, add a row to `evidence/model-usage.csv` with the model/provider, purpose, date, and relevant output or artifact reference. If no model was used, do not add a placeholder usage row.
- Record the actual model and reasoning effort only when supplied by reliable session metadata or a recorded execution artifact; state when metadata is unavailable.

# Security rules

- Never commit credentials, access tokens, private keys, personal data, or secrets. Keep local values in ignored files and provide placeholders only in tracked examples.
- Treat datasets as potentially sensitive. Check source, license, consent, and privacy constraints before use; keep local datasets out of Git unless they are explicitly approved, small, and appropriate to distribute.
- Do not commit model weights or other large binaries. Document retrieval, licensing, and checksums separately when models are selected.
- Validate and constrain untrusted input at system boundaries. Avoid logging secrets or sensitive content.
- Use least privilege for credentials and services. Do not disable security controls to make development easier.

# Development guidelines

- Prefer reproducible setup and validation commands; document prerequisites and platform limitations.
- Add tests for application behavior when functionality is introduced, and report exactly which checks were run. Do not imply tests passed when they were not run.
- Keep dependency changes deliberate and record why a dependency is needed.
- Do not install or upgrade system-level software as part of repository work without explicit approval.
- Review `git diff` and `git status` before committing. Use descriptive commit messages and never include unrelated or unreviewed files.
