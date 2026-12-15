# Education facility observation validation

CL-D03-017 implements human-assisted inspection of authorized facility-only photographs. No automated defect classifier is available. DINOv2 embeddings support similarity review and cannot establish a defect, safety, compliance, attendance or educational outcomes.

## Workflow

Register a facility in an owned AOI, grant a reviewer access, and submit an upright JPEG or PNG with capture date, category, viewpoint, rights basis, attribution and an explicit no-people attestation. A different authorized reviewer must inspect and approve privacy before processing. Rejected bytes are removed by the periodic quarantine cleanup; the audit hash remains. Uploaded metadata is stripped by re-encoding. Human review records normalized boxes, a reason, comparison to the facility's declared information and an immutable review version. Corrections create new versions. The summary links each reviewed observation to its photograph and job.

Comparisons require the same facility, category and declared viewpoint with ordered capture dates. The reviewer must confirm the physical viewpoints are comparable. Similarity and perceptual hashes are review signals only.

## Local validation

The source manifest records the Commons photograph, license, source date and downloaded thumbnail checksum. The empty classroom was visually inspected. Outputs and downloaded imagery belong under the ignored `experiments/education/output/` directory.

With an existing pinned model cache and the vision dependencies available, set `HF_HOME` to that cache, `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. Run the following from the repository root using the vision Python environment.

```sh
python experiments/education/validate_image.py experiments/education/output/empty-classroom.jpg --output experiments/education/output/validation.json
EDUCATION_DINO_ENABLED=true python experiments/education/validate_processor.py
PYTHONPATH=processor python -m pytest processor/tests/education -q
```

The first command reports quality, SHA-256, pHash, local inference time and a controlled resized/recompressed variant. The second exercises the actual Education processor and checks both artifact hashes. The processor command also needs the processor's Python dependencies.

## Central integration

- In `processor/app/main.py`, import `register as register_education` from `app.domains.education.processor` and call `register_education(registry, store)` alongside the other registrations. This registers `education/analysis`.
- In `frontend/src/main.tsx`, import `EducationDashboard` from `./features/education/EducationDashboard`, remove `education` from the placeholder route list and add `<Route path="education" element={<EducationDashboard/>}/>`.
- The backend component scan discovers the controller, result mapper and persistence hook. The central Flyway migrator applies `backend/src/main/resources/db/migration/V170__education_facility_observations.sql`; V170 is inside the reserved Education 170–179 band.
- Provision the pinned DINOv2 snapshot in the processor's read-only cache. Add the optional CPU runtime from `processor/requirements-education-vision.txt` to the processor image, using the PyTorch CPU wheel index for Linux CPU builds. Set `EDUCATION_DINO_ENABLED=true`, `HF_HOME`, `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. The Python 3.12 dependency pins require container verification. Without this configuration quality and hashing work, and embedding status is UNAVAILABLE. Enabling an unavailable model fails the job explicitly.
- Backend and processor must share the existing artifact volume and root. No new public processor endpoint, shared navigation or Compose change is included here. Run the full end-to-end workflow after central registration.

## Limits

Privacy attestations and human checks cannot guarantee that a submitted photograph contains no people. No person recognition is performed. Restrict access and use only photographs captured without people. Do not submit personal information. Quality metrics are heuristics, and no labeled defect accuracy or historical change validation has been established.
