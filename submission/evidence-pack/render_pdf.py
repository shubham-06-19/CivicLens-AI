"""Render the standalone evidence reading copy with ReportLab from the repository root."""
from pathlib import Path
from xml.sax.saxutils import escape
import csv
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parent
OUT = Path("outputs/pdf/CivicLens-Codex-Evidence-Pack.pdf")
OUT.parent.mkdir(parents=True, exist_ok=True)
W, H = A4
c = canvas.Canvas(str(OUT), pagesize=A4)
c.setTitle("CivicLens AI | Codex Evidence Pack")
navy, teal, ink, muted = map(colors.HexColor, ("#153449", "#006a68", "#20394b", "#506878"))
body = ParagraphStyle("body", fontName="Helvetica", fontSize=10.5, leading=15, textColor=ink)
small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=12, textColor=muted)
y = 0
page = 0

def safe(s):
    return str(s).replace("—", "-").replace("–", "-").replace("·", "|").replace("°", " degrees").replace("²", "2")

def para(s, style=body):
    global y
    p = Paragraph(escape(safe(s)), style)
    _, height = p.wrap(W-96, H)
    if y-height < 48:
        raise ValueError(f"Content overflow on page {page}: {s[:45]}")
    p.drawOn(c, 48, y-height)
    y -= height+7

def begin(title, kicker):
    global page, y
    page += 1
    c.setFillColor(teal)
    c.rect(48, H-40, 30, 3, fill=1, stroke=0)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(84, H-42, safe(kicker).upper())
    c.setFillColor(navy)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(48, H-76, title)
    y = H-100

def end():
    c.setStrokeColor(colors.HexColor("#d7e2e5"))
    c.line(48, 38, W-48, 38)
    c.setFillColor(muted)
    c.setFont("Helvetica", 8)
    c.drawString(48, 25, "CivicLens AI | Evidence review | 20 Dec 2026")
    c.drawRightString(W-48, 25, str(page))
    c.showPage()

def section(label, text, ref=None):
    global y
    y -= 3
    c.setFillColor(teal)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(48, y-10, safe(label))
    y -= 17
    para(text)
    if ref:
        para("Source: " + ref, small)

begin("CivicLens AI", "Codex evidence pack")
y -= 30
c.setFillColor(navy)
c.setFont("Helvetica-Bold", 26)
c.drawString(48, y-25, "Development evidence")
y -= 53
para("A traceable account of the CivicLens development lifecycle, engineering decisions and verification.")
para("Public history was sanitized for privacy. Commit references identify sanitized equivalents; original-to-public mapping is in docs/release/commit-mapping.json. Historical test conditions remain unchanged.", small)
y -= 14
para("Intended for government authorities and administrative departments seeking evidence-backed civic oversight. The platform brings environmental observations, public infrastructure inspection and welfare-service review into a shared workflow. Human review and uncertainty remain visible.")
para("This is a product vision. No government endorsement, legal authority or independently validated scientific accuracy is claimed.")
y -= 16
section("Reading this pack", "Pages 2-10 provide a five-criterion guide, lifecycle, Codex activities, model discipline, application AI, corrective actions and verification. Repository paths refer to the source checkout.")
para("Sanitized review baseline 0857708aa26e50572e633da7fe0b59bcef1d894f. Detailed records: submission/evidence-pack/README.md.", small)
end()

begin("Judge reading guide", "Contents | 2")
para("Contents: 3-5 Lifecycle | 6 Codex capabilities | 7 Model discipline | 8 Application AI | 9 Corrections | 10 Verification and limits", small)
para("Lifecycle mapping: Understand requirements; Plan architecture; Build modules; Test acceptance; Review security; Document evidence; Ship release; Automate CI and loaders.", small)
section("Lifecycle Coverage and Depth | 30", "Follow real-data access failures through geometry correction, architecture freeze and independent installation. The timeline on pages 3-5 records representative commits.", "submission/evidence-pack/LIFECYCLE-TIMELINE.md; evidence/CL-D01-003F-02-GEOMETRY.md (7bdb5ce); evidence/CL-D06-029B.md (0e8d27f)")
section("Codex Capability Use and Fit | 25", "Inspect focused fixes, test authoring, shell checks, browser validation and integration. Owner-operated steps and autonomous orchestration are distinguished on page 6.", "submission/evidence-pack/CODEX-CAPABILITIES.md; evidence/CL-D02-011-R2.md (7d0d1eb)")
section("Model and Reasoning-Effort Discipline | 20", "The ledger records names for some tasks; effort is generally unavailable. Owner-reported settings do not establish individual executions.", "evidence/model-usage.csv; submission/evidence-pack/MODEL-AND-REASONING-DISCIPLINE.md")
section("Working Result and Engineering Craft | 15", "Authenticated local workflows and reproducible installation were checked separately. See page 10 for counts and conditions.", "evidence/CL-D05-028.md (d4cc4a3); evidence/CL-D06-029B.md (0e8d27f)")
section("Problem Worth Solving and Originality | 10", "The intended value is shared, independently inspectable civic evidence and human accountability. No adoption or comparative market study is established.", "evidence/CL-D01-002.md (8848a69); evidence/CL-D03-019.md (8c69b4e)")
end()

with (ROOT/"lifecycle.csv").open() as f:
    stages = list(csv.DictReader(f))
for start, stop, title in [(0, 7, "Lifecycle | discovery to design"), (7, 14, "Lifecycle | foundation to AI"), (14, 21, "Lifecycle | reliability to release")]:
    begin(title, f"Development record | {page+1}")
    para("Workstreams overlapped. Each entry names the objective, decision and representative evidence; full validation and limitations are in the timeline.", small)
    for i, s in enumerate(stages[start:stop], start+1):
        section(f"{i}. {s['stage']}", s["objective"] + ". " + s["decision"] + ".",
                f"evidence/{s['evidence']} | {s['commit'][:12]}")
    end()

begin("Codex capability fit", "Activity evidence | 6")
section("Inspection and documentation", "Repository setup, requirements and contract design linked scope to acceptance checks. Separate ownership reduced conflicts before integration.", "evidence/CL-D01-002.md; evidence/CL-D01-005C.md (0aeda22); docs/architecture/parallel-development.md")
section("Implementation and tests", "Backend job and authorization boundaries, processor adapters and frontend workflows were implemented in tracks. Tests and integration checks exercised those boundaries.", "backend/evidence/CL-D01-006A.md; evidence/CL-D01-006D.md (9a70ad0); evidence/CL-D03-019.md (8c69b4e)")
section("Shell execution and debugging", "Real raster windows, failed assertions and service responses guided targeted fixes. Float32 tolerance and OIDC callback corrections have specific execution records.", "evidence/CL-D01-003A.md (81a4c03); evidence/CL-D02-011-R2.md (7d0d1eb)")
section("Git, browser and release work", "Merge history and ownership records support parallel tracks. Browser checks and release scripts provide observable outcomes. Git merges alone do not prove autonomous agents.", "evidence/CL-D04-026.md; evidence/CL-D06-029A.md (5f04dbc); evidence/CL-D06-029B.md (0e8d27f)")
section("Attribution boundary", "The owner set scope and reported manual environment fixes and tests. Records do not capture every command actor or session setting. Treat owner-reported actions as reported unless independently verified.")
end()

begin("Model and effort discipline", "Development models | 7")
section("Recorded versus reported", "The committed ledger records Codex names, including GPT-6 and gpt-6.3-astra for selected tasks. Most exact revisions and reasoning settings are unavailable. The owner reports GPT-6 Medium for much implementation and High for selected architecture, UX and security tasks. Individual assignments are unverified.", "evidence/model-usage.csv; submission/evidence-pack/development-model-review.csv")
section("Task fit and recommendations", "For bounded fixes and test continuations, a moderate effort setting is a reasonable recommendation. For architecture, security and cross-service decisions, higher effort may help examine assumptions. These are retrospective recommendations, not verified historical settings.", "submission/evidence-pack/MODEL-AND-REASONING-DISCIPLINE.md")
section("Resource discipline", "Focused continuations reused acquired imagery and avoided repeating experiments. Separate worktrees and a feature freeze bounded integration. No token savings, costs or session durations were measured.")
section("Metadata reconciliation", "The working ledger differs from the committed release entry. The release record does not establish an exact model for that task. Both versions remain distinguishable; no unsupported setting has been inferred. Application inference is tracked separately.", "evidence/CL-D06-029A.md; evidence/model-usage.csv")
end()

begin("Application AI decisions", "Runtime models | 8")
section("DINOv2 and duplicates", "DINOv2 small produced 384-dimensional CPU embeddings on 20 attributed images with offline loading. SHA-256 detects exact duplicates; perceptual hashes can miss crops. Similarity assists review and does not identify civic defects or meals.", "evidence/CL-D01-004C.md; evidence/CL-D01-004.md | Apache-2.0")
section("OWL-ViT", "Eight initial sample uses yielded one rice suggestion at 0.1706 and otherwise abstentions. Scores are uncalibrated. Human confirmation is required and the visual overlay is excluded from the default release.", "evidence/CL-D04-020.md; docs/security/release-security-disposition.md | Apache-2.0")
section("Qwen and fallback", "Qwen2.5-1.5B-Instruct Q4_K_M orders approved claims on CPU. Integrated checks validated citations and numerical text. The adapter rejects altered claims and falls back to deterministic answers. The local model is optional.", "evidence/CL-D04-021.md; evidence/CL-D04-023.md | Apache-2.0")
section("Scientific boundaries", "Flood is exploratory without independent accuracy validation. Heat measures surface temperature. Atmospheric optical thickness does not establish surface PM or AQI. Visual domain classification is unvalidated.", "evidence/CL-D01-003F-04B.md; evidence/CL-D04-022.md")
end()

begin("Engineering corrections", "Decisions and limits | 9")
section("Provider access and geometry", "Planetary Computer metadata was accessible but signing returned 404. Authenticated ISRO EOS-04 access succeeded. The first baseline had a 10.7313 degree mean incidence difference; a May 22 replacement improved geometry support. Relative orbit was unavailable.", "evidence/CL-D01-003F-02-GEOMETRY.md (7bdb5ce)")
section("Reflectance and uncertainty", "A float32 residual required a justified test tolerance. Later screening excluded invalid corrected reflectance and near-zero denominators. Coverage, uncertainty and abstention were surfaced rather than claiming universal accuracy.", "evidence/CL-D01-003D.md; evidence/CL-D04-022.md (7bdb5ce)")
section("Runtime and integration", "Java 25 and Maven replaced the original proposal. PostGIS used AMD64 emulation on ARM64. Exact OIDC callback registration corrected a redirect failure while preserving PKCE. Shared contracts supported separate branches.", "evidence/CL-D01-006D.md; evidence/CL-D02-011-R2.md (7d0d1eb)")
section("Release risk", "Security remediation restricted the release to a trusted local profile. Optional visual dependencies remain excluded by default. A resumable attributed-photo loader and fresh extraction improved reproducibility.", "evidence/CL-D05-027C.md; evidence/CL-D06-029A.md (5f04dbc)")
end()

begin("Verification and limits", "Acceptance evidence | 10")
section("Feature freeze", "81 backend, 123 processor and 77 frontend tests: 281 passed, zero failed or skipped. Twelve migrations, 33 authenticated browser checks and 60 artifact integrity checks were recorded separately.", "evidence/CL-D05-028.md (d4cc4a3)")
section("Release acceptance", "12 focused loader tests and 18 focused packaging tests overlap. Four fresh demo jobs and 14 artifact paths passed. Independent extraction used fresh credentials and volumes on the same host with cached layers. Setup/build/start took 106.51 s, first load 20.64 s, repeat 1.90 s.", "evidence/CL-D06-029B.md (0e8d27f); evidence/CL-D06-029A.md")
section("Measurement conditions", "The performance record used ten memory snapshots on one ARM64 host, with private Qwen and no visual overlay. Sampled peaks are not continuous maxima or capacity guarantees.", "docs/testing/performance-benchmark.md (d4cc4a3)")
section("Remaining limits", "No fully uncached or separate-machine install was tested. Public hosting, formal assistive-technology assessment and sustained load remain open. Authored source is Apache-2.0. Provider credential revocation and optional media rights remain owner actions. Docker images were published; see page 11.", "submission/evidence-pack/LIMITATIONS.md; docs/security/release-security-disposition.md")
end()
begin("Lifecycle and release verification", "Public release | 11")
section("Understand and Plan", "Requirements framed civic evidence needs. Architecture defined domain boundaries, authorization and durable jobs.", "evidence/CL-D01-002.md; evidence/CL-D01-005C.md")
section("Build and Test", "Domain implementations and shared services were integrated. The feature freeze recorded 281 passing application tests; later focused checks are separate.", "evidence/CL-D05-028.md")
section("Review and Document", "Security, privacy and scientific limitations were reviewed. Task records and the model ledger distinguish observed evidence from unavailable historical metadata.", "evidence/CL-D05-027C.md; evidence/model-usage.csv")
section("Ship and Automate", "The release uses image-only Compose, automatic initialization and migrations. Five Docker Hub indexes were published with ARM64 and AMD64 manifests. Signed-out registry pulls, fresh login, 12 migrations, diagnostic artifacts and restart persistence passed on native ARM64 and emulated AMD64. The optional demo passed on ARM64.", "evidence/CL-D06-033B.md; release/docker/image-manifest.json")
para("Registry pulls may reuse cached layers. PostGIS requires AMD64 emulation on ARM64. The development ledger does not establish exact historical token counts or effort for every task.", small)
end()
c.save()
print(f"{OUT}: {page} pages")
