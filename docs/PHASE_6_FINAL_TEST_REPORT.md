# Phase 6 final Docker and submission verification

Audited on 30 November 2026 (IST). The anonymous clean checkout resolved public `main` to [`61aeab5b63b79bda2ef0bffd9de53ff593451b1c`](https://github.com/Mvignesh10/KadaiOS/tree/61aeab5b63b79bda2ef0bffd9de53ff593451b1c).

## Verdict

**NOT READY FOR SUBMISSION.** The local corrections are staged. Public `main` still tracks 6,690 files under `.venv-streamlit`, and its README continues to display the YouTube placeholder. The cleanup needs an approved commit, a normal push, and verification of the published tree. The video URL remains a manual submission task.

## Repository correction status

- The local branch was fast-forwarded to the public README commit. The staged README preserves all of that commit's content and adds the Phase 6 verification results to the testing baseline. The YouTube row and its comment are unchanged.
- The index drops all 6,690 virtual-environment files and two terminal pager artifacts. The local `.venv-streamlit` is preserved. The staged Git and EAS ignore rules exclude these local artifacts and other sensitive or generated files as applicable.
- The corrected index contains no tracked environment directories, dependency directories, private SQLite databases, or files matching the checked credential and generated-output patterns. Common private-key and API-token patterns returned no matches in staged text. The evaluation manifests and `.env.example` remain tracked.
- Public cleanup remains pending. The remote commit inspected for this correction is the same commit used for the Phase 6 tests.

## Repository and architecture

| Check | Evidence |
| --- | --- |
| Public checkout | Anonymous shallow clone succeeded. The checkout contained 6,933 tracked files, including 6,690 in the Windows virtual environment. It contained no tracked `node_modules` files. Two terminal pager artifacts also remain on public `main`. |
| Build files | Both Dockerfiles, `docker-compose.yml`, `.env.example`, and the package lock are present. The first numbered README section gives the judge command and default ports. |
| Sensitive data | The checked-out tree contained no tracked SQLite databases, private environment files, or secret files matching the checked filename patterns. A common private-key and API-token pattern scan of project text returned zero matches. The one vendored match was embedded Pillow font data, verified against an independently installed copy. The scan covered the checked-out commit and common formats. |
| README and documentation | All 10 relative README links resolve. Mermaid parsed the architecture flowchart as `flowchart-v2`. The published README lists the live demo and contains no YouTube URL. |
| Traffic paths | North–south traffic enters from browsers and native clients. Nginx sends east–west API traffic to FastAPI over the Compose network at `backend:8000`. Streamlit calls FastAPI through in-process HTTPX ASGI transport. FastAPI reads and writes an embedded SQLite file. Browser/device speech may contact an external provider. These paths match the Compose file, Nginx template and Streamlit adapter. |
| Coupling and blast radius | The README correctly identifies a modular monolith and the deliberately atomic dependency between billing and stock deduction. A local backend or volume failure can affect multiple features. Optional speech failures leave typed commands available. A Streamlit visitor reset affects that visitor's temporary database. |
| Dependencies, bottlenecks and baseline | The README documents runtime dependencies, typed fallback and the separate Docker evaluation path. It identifies SQLite write contention, growing analytics workloads, provider availability and free hosting as potential bottlenecks. The baseline describes functional fixtures. Saturation, p95 latency and real-world speech accuracy have no measured baseline in this audit. |

## Docker resource inventory

SQLite files in the nine existing KadaiOS volumes were inspected with read-only mounts in a separate no-network helper. The audit returned aggregate counts only. The databases were each named `kadaios.db`. No journal or WAL sidecars were observed in the audited mounts. The existing standalone `backend/data/kadaios.db` was inspected separately. It has a legacy six-table schema, zero non-demo shops, and no account table. Retain it because its provenance is independent of the test fixtures.

| Project or container | State at audit | Storage and networks | Retention |
| --- | --- | --- | --- |
| `kadaios-backend`, `kadaios-web` | Running on host ports 8000 and 3000 | `kadaios_sqlite_data` mounted by the backend at `/app/data`. Both on `kadaios_default`. | **Retain both and the volume.** The database has 5 accounts, 4 non-demo shops, and 3 demo shops. Treat its business records as important. |
| `kadaios-phase2-clean-{backend,web}`, `kadaios-phase2-test-{backend,web}` | Exited | Separate volumes `kadaios_phase2_clean_sqlite` and `kadaios_phase2_test_sqlite`, with one default network per project. | Test-only removal candidates later. Both databases have 3 demo shops and zero accounts or non-demo shops. |
| `kadaios-phase3-test-{backend,web}` | Exited | `kadaios_phase3_test_sqlite`, its own default network. | Test-only removal candidates later. Three demo shops and zero accounts or non-demo shops. |
| `kadaios-phase3verify-20261129-{backend,web}`, `kadaios-phase4verify-20261129-{backend,web}` | Running on loopback audit ports | `kadaios_phase3verify_20261129_data` and `kadaios_phase4verify_20261129_data`, with separate project networks. | Test-only removal candidates later. Both have 3 demo shops and zero accounts or non-demo shops. |
| `kadaios-railway-privateqa-{backend,web}` | Running, web on loopback port 13510 | `kadaios_railway_privateqa_data`, a private default network, and a dedicated ingress network attached only to its web service. | Test-only removal candidates later. Three demo shops and zero accounts or non-demo shops. |
| `kadaios-railway-localqa-{backend,web}` | Running on loopback ports 18511 and 13511 | `kadaios_railway_localqa_data`, its own default network. | Prior test environment with 3 demo shops, zero non-demo shops and 1 account. Retain until the account's test provenance is confirmed. |
| `kadaios-submission-audit-{backend,web}` | Running on loopback ports 18515 and 13515 | `kadaios_submission_audit_sqlite_data`, its own default network. | Test-only removal candidates later. Three demo shops and zero accounts or non-demo shops. |
| `kadaios-streamlit-sqlite-test`, `kadaios-phase6-volume-reader` | Exited | No application database of their own. The first used a read-only fixture bind, the second read-only mounts of existing KadaiOS volumes. Both used Docker's `none` network. | Test helper containers are candidates for later removal. Preserve existing volumes. |

Each pre-existing application backend had its own database volume. Each application stack shared a network only between its own services. No cross-project network membership was observed in the inspected KadaiOS networks. The volume reader temporarily mounted the existing volumes read-only. All existing containers and volumes were retained.

## Fresh Docker installation

The unmodified checkout defines fixed container names `kadaios-backend` and `kadaios-web`, host ports 8000 and 3000, and an explicit `kadaios_sqlite_data` volume name. Compose creates the default network for the project. A different project name alone leaves the fixed names, ports and database volume in conflict with the development stack.

The literal command `docker compose up` ran from the clean checkout. Process-local `COMPOSE_FILE` and `COMPOSE_PROJECT_NAME` selected the committed file plus an audit-only override stored outside the checkout. The override gave the test separate images and containers prefixed `kadaios-phase6-final`, a separate default network, a fresh `kadaios_phase6_final_sqlite_data` volume, and loopback-only ports 13516 for web and 18517 for FastAPI. The existing development application remained on ports 3000 and 8000.

- The backend installed its pinned requirements and the web image ran `npm ci` and produced the Expo web bundle. Neither a root `.env` nor a mobile `.env.local` existed. OpenAI, Google Cloud and Sarvam credentials were absent from both containers, and schema setup and seeding ran automatically.
- Chrome rendered the actual Expo welcome screen at `http://localhost:3000`. On the independent fresh stack, it opened Murugan Stores at `http://127.0.0.1:13516` and verified same-origin backend health. The new database seeded 3 demo shops and 45 products.
- A fictional cash sale saved one ₹56 receipt and deducted two milk packets, changing stock from 3 to 1. Bread stayed unchanged, the sale produced a matching `-2` stock movement, and cash receipts and sales each increased by ₹56. A replay returned the same receipt and an oversell attempt was rejected.
- After restarting only `kadaios-phase6-final-backend`, the same container ID had a new start timestamp and the same named volume was mounted. The receipt, movement, available stock, accounting totals and duplicate-confirmation result all persisted.

The new `kadaios-phase6-final-{backend,web}` containers and their named volume are audit resources. They contain only this run's seeded and fictional test records and are candidates for later removal. This audit did not remove any resources.

## Automated functionality results

| Suite | Result | Coverage |
| --- | --- | --- |
| Backend regression on the clean Windows checkout | 243 passed, 0 failed | Authentication and owner onboarding; seeded demo access; product registration and editing; stock, batches and expiry controls; Cash/UPI/Credit accounting; expenses and income; history; scoped shops; dashboard updates; duplicate prevention, overselling and atomic rollback; stockout, expiry rescue and Smart Tips. |
| Backend regression inside the fresh Linux container | 243 passed, 0 failed | Independent rerun of the same regression suite with temporary SQLite test files inside the isolated backend. |
| Streamlit integration on the clean checkout | 7 passed, 0 failed | Six languages, navigation, manual and assistant billing, cancellation, inventory, aliases, sample session isolation and reset. |
| Expo frontend checks | Locale check, TypeScript and ESLint passed | Fresh Windows `npm ci`, 6 locales with 525 matching keys, TypeScript `--noEmit`, and Expo's flat ESLint preset loaded from an isolated tools directory. The Expo package declares no separate frontend test-runner script. Chrome smoke tests exercised the built UI. |
| Multilingual assistant fixtures | 132 dataset cases passed within the backend total | Tamil 43, Tanglish 22, English 23, and 11 each for Malayalam, Telugu, Kannada and Hindi. Separate regression cases exercise bill correction, explicit confirmation and cancellation, stock addition through the assistant, and transactional failures. |

The 250 unique automated tests are the 243 backend cases plus 7 Streamlit cases. The backend suite emitted the existing Starlette/AnyIO deprecation warning. The assistant's suite supplies text transcripts to the existing intent engine. Device microphone recognition is a separate test.

## Public Streamlit demo

A signed-out Chrome browser loaded the [live demo](https://kadaios.streamlit.app/) over HTTPS. The shop picker runs inside Streamlit Community Cloud's public app iframe. After selecting Murugan Stores, the browser rendered the dashboard and microphone control. A typed bill for two milk packets reached explicit Cash confirmation and saved a ₹56 receipt. The dashboard changed after confirmation. My Stock, Stock Warnings, Save Products and Smart Tips rendered their data views. A second independent browser context opened the same shop with its original sales total, verifying visitor isolation.

The public flow required no API key or sign-in. The Docker and Streamlit data stores are independent. Hosted visitor data is temporary and can reset with a new session or a host restart. Microphone transcription depends on browser permissions and provider availability. Typed commands and the Docker app remain available as independent evaluation paths.

A separate hosted test used Chrome's native Web Speech APIs and a generated audio fixture. The recognizer returned “no speech,” so no successful audio transcription was verified. Native English speech synthesis emitted its playback start and end events. Physical microphone recognition and audible playback quality remain pending.

## Submission blockers and pending manual checks

1. Publish the staged repository cleanup after approval, then verify the public tree. The current GitHub judge checkout still includes the Windows virtual environment.
2. Manually insert the actual public or unlisted YouTube demo URL. Verify signed-out playback and the duration against the submission requirement. The README placeholder was preserved for this step.
3. Physical Android microphone capture, TalkBack, system font scaling, hardware Back and real-world regional speech coverage need device testing. The software checks and text-based assistant flows passed.

Prototype limits include optional network-dependent speech, temporary Streamlit storage, and manually recorded UPI and credit. Production payments and credit collection, additional shop categories and recipe inventory, cooperative purchasing and neighbourhood stock rescue, offline synchronization, and calls/SMS remain outside the current scope. Phase 5 and finale features were not implemented during this audit. No commits, pushes, Docker cleanup, volume deletion or Git-history changes were performed.
