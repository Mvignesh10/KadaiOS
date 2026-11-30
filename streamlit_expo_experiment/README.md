# KadaiOS Expo Web on Streamlit

This experiment uses the original KadaiOS Expo Web export as a full-viewport Streamlit v1 component. Expo Router and the existing React Native Web screens control the interface. The Python entrypoint hosts the compiled assets and forwards approved JSON API calls to the existing FastAPI application through HTTPX ASGI transport.

## Build and run locally

Use Node 22 or the version supported by the existing Expo lockfile, and Python 3.12. From the experimental worktree root in PowerShell:

```powershell
npm.cmd --prefix mobile ci
node streamlit_expo_experiment/build-frontend.cjs
python -m venv .venv-streamlit-expo
.\.venv-streamlit-expo\Scripts\python.exe -m pip install -r streamlit_expo_experiment/requirements.txt
.\.venv-streamlit-expo\Scripts\python.exe -m streamlit run streamlit_expo_experiment/app.py --server.address 127.0.0.1
```

Open `http://127.0.0.1:8501`. The checked-out `frontend/` directory is the deployment bundle. Rebuild it whenever the mobile source or component code changes. The build restores the mobile configuration on exit and includes the generated vendor fonts and icons. The component bootstrap derives the asset and Expo Router base from its own script URL, so the same bundle can load at Streamlit’s local root or under Community Cloud’s `/~/+/` prefix.

## Community Cloud settings after approval

| Setting | Value |
| --- | --- |
| Git branch | `main` during the temporary Community Cloud experiment |
| Main file path | `streamlit_expo_experiment/app.py` |
| Python | `3.12` |
| Dependencies | `streamlit_expo_experiment/requirements.txt` |
| Streamlit settings | Repository-root `.streamlit/config.toml` |
| Secrets | None required |

Community Cloud needs the selected branch and built assets in GitHub. The deployment uses Streamlit’s standard same-origin component route and WebSocket support. It sends requests through Streamlit’s component channel and uses FastAPI in-process. [Streamlit components](https://docs.streamlit.io/develop/concepts/custom-components/components-v1/intro) · [Community Cloud deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Dependency file placement](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)

## Data and browser behaviour

Each Streamlit session seeds a fresh temporary SQLite database. Demo tokens and the server-side FastAPI account cookie are scoped to that session. Use fictional credentials and shop data. A new Streamlit session, host restart, or full page refresh can reset records. Ordinary Streamlit reruns retain the visitor database and the component’s React state.

The bridge accepts an explicit list of methods and application routes. It uses per-request identifiers and a bounded replay cache. The original sale and expense operation IDs also protect retries. Requests and responses use the original JSON contracts. Streamlit transports each batch through a rerun, so network and rerun latency can affect response times. Large responses and unusually long individual sessions are bounded by the bridge.

The component’s scoped service worker reloads the Expo entry from nested application routes. Browsers that block this worker can still use in-app navigation. Direct nested-route refresh and iframe storage depend on the browser’s policies. The genuine microphone UI uses Web Speech and falls back to typed commands. Hosted permissions depend on the HTTPS origin, browser and all ancestor iframe policies. [Streamlit iframe limitations](https://docs.streamlit.io/develop/concepts/custom-components/components-v1/limitations)

## Local verification

The hosted component loaded its HTML at `/~/+/component/kadaios_expo_component.kadaios/index.html`. The old export requested the bridge, Metro runtime, entry and common bundles from the unprefixed `/component/` route. All four requests returned HTTP 200 with `text/html` and the same bytes as the Community Cloud page at the site root. Chrome rejected the scripts, so Streamlit never received the ready handshake. The separate `/api/v2/user/details` 404 was initiated by Community Cloud's own `/-/build/assets/` scripts. To reproduce the hosted mount locally, add `--server.baseUrlPath=~/+` to the Streamlit command and open `http://127.0.0.1:8501/~/+/`.

- The Expo 58.1.0 production export rendered in Streamlit 1.66.0. All six welcome, dashboard and Speak screenshot pairs matched pixel for pixel at 1280 × 850 and 390 × 844. The reference was the original Expo export served at `localhost:3000` by a temporary host proxy. Screenshots show settled states.
- Chrome loaded the JavaScript, fonts, SVG branding and PNG images. All six language selections rendered localized welcome screens. Browser Back returned from language selection. Reloading the component on Speak kept the route and the visitor database. A full Streamlit page refresh opened a fresh visitor database and restored the browser’s demo-shop selection.
- Dashboard shortcuts opened Billing, Inventory, My Money, Stock Warnings, Save Products and Smart Tips. The browser bridge recorded a ₹28 cash sale and a ₹125 expense, deducted inventory once after a replay, and returned stockout, expiry and Smart Tips data. The original Speak controls cancelled and confirmed typed Tamil/Tanglish commands. Fictional registration, authenticated reads and logout worked through the browser bridge. A second browser context kept its original inventory and remained signed out.
- The backend and bridge suite passed 247 tests, including 243 backend cases and four bridge cases. TypeScript, Expo ESLint and the six-locale check passed. The suite emitted one Starlette/HTTPX test-client deprecation warning.
- The local Chrome iframe allowed a simulated microphone stream. Simulated recognition permission denial left the original typed input available. Native English speech synthesis emitted start and completion events. Native recognition ended without a transcript or timed out. Audible playback, physical microphone recognition and the hosted permission path need a device and Community Cloud check.
- Community Cloud deployment is pending approval. Local verification establishes that Streamlit can run the real Expo UI and FastAPI bridge. The published HTTPS origin, its outer iframe policies and cold-start or rerun latency still need verification.

## Regression tests

With pytest installed in the same Python environment, run this from the worktree root:

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD\streamlit_expo_experiment"
.\.venv-streamlit-expo\Scripts\python.exe -m pytest backend/tests streamlit_expo_experiment/tests -q
```
