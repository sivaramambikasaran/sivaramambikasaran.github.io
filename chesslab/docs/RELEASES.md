# Independently verifiable and releasable courses

Author request, 10 December 2026. A course is a unit of chess correctness, training verification, generated-data publication and deployment identity. Shared catalogue integration is a distinct gate. GitHub Pages is still a single static website; independent course publication does not mean separate hosting or that arbitrary source-code merges are hidden from Pages.

## Workflow map

| Scope | Workflow | Gate |
|---|---|---|
| KPK (v02) | .github/workflows/chesslab.yml | Reproducibility (or explicit rebuild), exhaustive independent Syzygy, PGNs, challenge and browser tests, seal, guarded course publication, live identity |
| KPKP | .github/workflows/chesslab-kpkp-release.yml | Six-theme regeneration, independent tablebase/clock/PGN/rules/tactics checks, full offline browser test, seal, guarded course publication, live identity |
| KPKP existing corpus | .github/workflows/chesslab-kpkp.yml | Read-only verification, including PR checks; does not publish or use obsolete manual regeneration |
| Catalogue | .github/workflows/chesslab-catalogue.yml | Corpus IDs, progress, filters, deep links, navigation, mobile layout |
| Live | .github/workflows/chesslab-live.yml | Independently reported catalogue/KPK/KPKP exact-byte checks (manual scope selector) |

Workflow permissions default to read-only; only the course publication job gets contents:write. Publication is limited to master workflows and runs only after the corresponding audit passes. The KPK workflow's manual rebuild option regenerates tables and PGNs in its isolated checkout; normal pushes require reproduction of the committed generated tables. KPKP uses its existing six-way staging pipeline.

## Course dependencies and publication algorithm

Canonical executable registry: `chesslab/course_release.py`. It enumerates course scopes and exact permitted output paths. Fingerprints hash sorted Git tree records (path, mode, blob ID) at the audited commit, including existing generated outputs and prior release identity. This deliberately protects against concurrent releases of the same course. For current HTML/JS/Python courses Markdown notes are excluded from dependencies; if a future course uses Markdown as source lesson content, it MUST be included, not treated as documentation.

- KPK: all tracked files under `chesslab/v02/` except Markdown notes, legacy seed `chesslab/positions.json`, KPK workflow, shared release helper and guard tests.
- KPKP: all tracked files under `chesslab/kpkp/` except Markdown notes, shared `v02/style.css` and `v02/pieces/`, KPKP release workflow, shared release helper and guard tests.
- Catalogue and personal academic website changes do not invalidate a course's audited source. A shared stylesheet/artwork change invalidates both affected courses. Update this dependency inventory and triggers whenever new shared dependencies are introduced.

After tests, seal the exact allowed generated output set into an isolated bundle with SHA-256 hashes, source commit, source fingerprint, course ID and audit run ID. Verify stable ordered root ID/FEN/objective identity against the source snapshot. Publication validates every artifact file and rejects missing/extra paths, mismatched identity or digest. It fetches current master, rechecks the course dependency fingerprint, creates a temporary checkout at that latest commit, copies only allowlisted course outputs and the course release identity JSON, and commits. A normal non-force fast-forward push is the atomic race check. If another independent release or unrelated change wins the race, fetch again, recheck the scope and retry (bounded). If any relevant dependency changed, refuse publication and rerun that course's audit on the current source. Never force-push or overlay unrelated website files.

The published `release-identity.json` in each course directory records the sealed output hashes and source/audit identity. It is a release receipt, not a separate security signature. Trust the audited workflow and same-run artifacts. The post-publication live job checks the precise published commit and shared runtime dependencies over HTTPS. A failed live check does not mean the corpus audit failed; report publication and actual deployment separately. Token pushes may not trigger GitHub Pages; if needed use an authorised site deployment mechanism or a subsequent normal deploy-triggering commit, without bypassing the audit. The global live workflow can be dispatched per scope independently.

## Regression and maintenance

`python chesslab/test_course_release.py` creates disposable real Git repositories and checks that personal-site/documentation/other-course updates are compatible; shared, same-course, added/deleted source and generated-output updates invalidate the correct scopes; unrelated concurrent commits survive the publication overlay; stale same-course publication is rejected; artifact tampering, wrong run IDs, extra files and altered root IDs are rejected. Run these tests whenever changing the publisher. CI verifies independently of chess logic.

New courses must register their directory, explicit output allowlist, transitive dependencies, correctness oracle, test suite, stable root identity and course-specific release workflow/concurrency group. Generalise the root-identity adapter and live verifier for the new corpus format. Do not copy existing scopes blindly. Catalogue root index changes require a deliberate catalogue migration and integration verification; the existing automatic release is a stable-root regeneration, not automatic enrollment of a new course or changed exercise inventory. Preserve URLs and local storage. Adhere to [PHILOSOPHY.md](PHILOSOPHY.md).

## Migration evidence

Policy 6 was published successfully by the previous guard, before this migration: run 48498165392, commit b7c578074c21d252a421b5f01c62aa1a33a83d5a. 240 roots, 7479 plies, 58461 cache entries, 8 changed references, zero unresolved, all independent and offline browser gates passed. New guard/workflow execution and publication receipts require separate confirmation. Do not infer new infrastructure success from the earlier release. The former whole-master restriction is superseded only when the new workflows are merged and tested.


The shared `difficulty.js` and `test_difficulty.cjs` are now declared common release dependencies. Both course audit triggers and live checks include the applicable difficulty module; see [DIFFICULTY.md](DIFFICULTY.md).


Shared `completion.js` and `test_completion.cjs` are common course dependencies; both independent releases and live identity checks include them. See [COMPLETION.md](COMPLETION.md).


Shared `examination.js` and `test_examination.cjs` are common course release dependencies; both release audits and live identity checks include them.
