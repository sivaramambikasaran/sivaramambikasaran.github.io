# ChessLab course catalogue and content policy

## Purpose

The landing page is an academy/course catalogue rather than a single trainer. Organisation: platform → academy → course → concepts/chapters → exercises. Original courses and responsibly sourced public-domain classic-book courses are distinct content categories, not separate platforms.

## Mandatory training standard

> **The computer must not merely preserve the theoretical outcome; it must make achieving that outcome as challenging as reasonably possible for the learner.**

Every course, including public-domain adaptations, must comply with [PHILOSOPHY.md](PHILOSOPHY.md). Preserve historical attribution and illustrative variations, but independently verify and supply challenging interactive replies; do not force historical moves or artificially weaken the opponent. Document the correctness oracle, opposition policy, search limits, and practical-resistance regression evidence for each course.

## Files and extension contract

- `index.html`: accessible entry point, branding, search/filter, catalogue container, method and fallback links.
- `catalogue.css`: responsive cards and board artwork, shared visual palette. Art uses original position compositions and existing licensed Cburnett SVG assets; retain artwork credits.
- `catalogue.js`: `COURSES` registry (id, academy, title, number, level, status, origin, count, description, board FEN, themes, trainer URL, local-storage key). Add one entry per course. Available and planned courses are grouped under their academy, with search and source filters. Planned cards have no playable link. Counts are not inflated by planned material.
- `course-index.json`: generated lightweight map from course ID to actual ordered stable exercise IDs. No cached positions, game history, credentials or progress data. Run `python chesslab/build_course_index.py` after changes to roots; extend the generator with any new available course's authoritative corpus loader. Tests check exact equality with the published corpora. Keep IDs and ordering stable across policy-only updates. Do not load entire tablebase caches on the landing page.
- `test_catalogue.py`: real-origin Chromium/Playwright catalogue regression. Included in `.github/workflows/chesslab.yml`. Test new course adapters, counts, links, data and assets before release.

Available course routes remain `/chesslab/v02/` and `/chesslab/kpkp/`. No migration of existing local storage (`chesslab-v2`, `chesslab-kpkp-v1`) is required. The catalogue only reads; trainers retain existing write semantics. A new course needs a unique persistent key and stable corpus IDs, and a compatible adapter; do not overwrite another course's progress.

## Progress definitions

Attempted = distinct current corpus IDs with a valid recorded latest result. Solved unassisted = latest recorded success=true (not ever-solved, cumulative attempts, mastery or lifetime accuracy). Latest-result accuracy = solved / attempted. Review due = attempted IDs whose due timestamp is at or before now. New = no recorded result. The review link includes both due and new (same as trainer due semantics), prioritising scheduled reviews on entry. Continue opens the first root whose latest result is not successful, otherwise a due root or the first root. It starts a new attempt at that root; no partial board/history resume. Direct links without query retain ordinary course entry. All stats are on the same browser/origin only; absent storage shows fresh progress, inaccessible/corrupt storage shows unavailable. Exclude obsolete IDs. Do not write, migrate or clear existing records on the catalogue.

## Original and public-domain classic courses

Original courses: independently generated positions, analysis and instructional text. Verify legal positions, accepted moves, complete terminal lines, pedagogy and corpus provenance. Do not copy protected collections or their selection/ordering.

Classic courses: before importing any content, document the exact author, title, language, publication year, edition, publisher, source scan/archive URL, source access date, relevant jurisdictions, rights basis and evidence. A work being old, available online or labelled free is not sufficient. Verify public-domain status for the precise material and intended distribution, including translations, later editorial notes, annotations, diagrams and typographic additions. Exclude later protected material unless separately licensed. When jurisdiction/rights are uncertain, hold the course unpublished and seek review rather than infer clearance. Attribute original text and positions, distinguish original commentary/engine corrections from historical material, and retain a per-chapter/page/position source ledger. Verify transcribed positions and moves independently; historical analysis may be incorrect. Keep title, source attribution, rights notes, edition and corrections visible to learners. Extend registry metadata and rendering with a source/rights panel before the first classic becomes available. Do not label any course public-domain without evidence. No classic course is published at this checkpoint.

## Independent release unit

Each available course is an independently verifiable and releasable unit. Register its transitive dependencies, output allowlist, stable root identity, oracle, verification workflow and deployment scope as specified in [RELEASES.md](RELEASES.md). Catalogue integration is separate; inventory changes require a deliberate index migration. Shared dependencies invalidate affected courses, not unrelated content.

## Release checklist

1. Add registry metadata and verified corpus index, stable IDs, accessible artwork and source metadata.
2. Verify all course counts and real progress semantics, direct URLs, deep links, mobile layout and keyboard navigation; no network dependence for landing statistics beyond the small local index.
3. Verify trainer chess logic and practical-resistance acceptance tests independently; keep course-specific QA separate from catalogue checks. Confirm deployment and actual live assets.
4. Update handover, status, verification and roadmap documents with evidence, limitations and next tasks. Never advertise planned material as available.


## Played-line review standard

Added Review my line beside Show line in both KPK and KPKP trainers. Capture the actual accepted White moves and Black replies with their exact position/clock history, including off-reference branches; replay Start/Previous/Next/End and return to the original exercise or solution demonstration. Display legal alternatives and absolute outcomes with side-to-move best-move highlighting after each half-move, clearing at terminal positions. KPK uses the existing local table convention; KPKP reuses validated history-specific outcomes obtained during play, never guesses or queries during replay. If a lookup was unavailable, say so and allow return to retry. Review is read-only apart from marking an unfinished unrecorded attempt assisted; completed results and persistence are untouched. Preserve the actual line when showing the solution, clear on reset/new exercise; no new persistent move-history schema. Rejected incorrect attempts do not enter the played line. Future courses should provide equivalent replay; examination must restrict tablebase review until completion.


## Difficulty and expansion gate

All courses must follow [DIFFICULTY.md](DIFFICULTY.md). Display explicitly provisional difficulty evidence, separate theoretical correctness from human difficulty and never force quotas or remove stable roots simply to raise difficulty. Current new-course expansion is deferred until existing-course upgrade gates pass.


## Educational completion

Each future course must specify objective-specific stopping predicates, separate from WDL and formal game adjudication; see [COMPLETION.md](COMPLETION.md). A routine conversion is sufficient for a pawn technique exercise but not for a dedicated mating-technique exercise. Preserve full reference evidence, optionally continue, and keep timed-cycle conventions comparable.


Every course must define examination grading and feedback isolation, per [EXAMINATION.md](EXAMINATION.md). Assess actual best available outcomes after legal mistakes; keep assessment history separate from practice.
