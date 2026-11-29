# Deploy the KadaiOS Interactive Web Demo

The demo runs Streamlit and calls the existing FastAPI routes in-process over HTTPX's ASGI transport. Every session creates a temporary SQLite file from the same schema, migrations and fictional seed as KadaiOS. The demo serves through Streamlit alone and needs no separately hosted backend, Docker, database credentials, secrets or paid AI APIs.

## Run locally with Windows PowerShell

Have Python 3.12 available as `python` and run these commands from the repository root. Calling the virtual environment's interpreter directly works without changing PowerShell's execution policy.

```powershell
python --version
python -m venv .streamlit-venv
.\.streamlit-venv\Scripts\python.exe -m pip install -r streamlit_demo/requirements.txt
.\.streamlit-venv\Scripts\python.exe -m streamlit run streamlit_demo/app.py
```

Open [http://localhost:8501](http://localhost:8501). If the port is occupied, append `--server.port 8502` to the last command and open [http://localhost:8502](http://localhost:8502). Use `localhost` when trying browser microphone access on this computer.

## Deploy on Streamlit Community Cloud

Once these files are on GitHub's `main` branch, sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub. Select **Create app**, then select the option for an existing GitHub app. [Streamlit deployment instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

| Field | Value |
| --- | --- |
| Repository | `Mvignesh10/KadaiOS` |
| Branch | `main` |
| Main file path | `streamlit_demo/app.py` |
| Python version in Advanced settings | `3.12` |
| Secrets | Leave empty |
| App URL | Choose an available subdomain, such as `kadaios-demo` |

Choose **Deploy**. If access is restricted, use the app's sharing settings to enable viewing by the public. Open the resulting HTTPS URL in a signed-out or private browser window, choose Murugan Stores, and confirm a sample bill. Verify that the receipt opens and that another private session still shows the original stock. [Streamlit sharing settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app)

Community Cloud installs the Python dependencies from `streamlit_demo/requirements.txt` and reads the theme from the repository's `.streamlit/config.toml`. The direct dependencies are Streamlit, FastAPI, Pydantic, HTTPX and Argon2-CFFI, plus the `pysqlite3-binary` fallback on x86-64 Linux. KadaiOS uses the fallback only when Python's built-in SQLite is older than 3.37. The demo pins a newer FastAPI release to satisfy Streamlit's Starlette requirement. The Docker backend retains its own requirements. [App dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)

## Public demo behavior

- Choose Murugan Stores, Raja Stores or Lakshmi Mart without creating an account. Use sample product names, stock and payment labels only. Cash, UPI and Credit are bookkeeping labels. The demo accepts no payment credentials and has no customer details field.
- Each browser session starts with a separate fictional database. Switching shops keeps that session's data and conversation for each shop. Reloading, disconnecting or a host restart can start a new session. Settings provides a confirmed reset for all three shops in the current session.
- The assistant uses the existing command engine for Tamil, English, Malayalam, Telugu, Kannada, Hindi and existing Tanglish expressions. The page controls, warnings and recommendations reuse the Expo translations. Shop names, user-entered product names, receipt snapshots and existing fictional transaction descriptions retain their original text. The product name shown elsewhere can use a seeded translation.
- On **Speak**, use **Start microphone** on a browser that supports Web Speech on HTTPS or localhost. The browser may ask for permission, and its speech provider may process audio. The transcript fills an editable command field. Review it and select **Send command**. Typed input and keyboard dictation work independently of the browser recognition feature. Browser recognition and reply playback depend on the device, browser and available language voices.
- The separate Expo and Docker workflows still use the original project entrypoints. For the hackathon Docker evaluation, run `docker compose up` from the project root and open [http://localhost:3000](http://localhost:3000).

## Test and troubleshoot

From the repository root:

```powershell
.\.streamlit-venv\Scripts\python.exe -m pip install pytest==8.3.4
.\.streamlit-venv\Scripts\python.exe -m pytest streamlit_demo/tests -q
```

Local verification covered all ten pages in each of the six languages, manual and Tamil assistant billing, stock and cash updates, product aliases, visitor isolation, and demo reset. In the Tamil correction flow, the seeded cart changed from ₹94 to ₹56, one cash sale was saved, two milk packets were deducted, and bread was unchanged. The local Chrome check used simulated browser speech events to verify permission denial, an editable transcript and reply playback wiring. Live microphone accuracy and device audio quality require a real-device test.

- **Dependency install error**. Check that Python is 3.12 and the deploy entrypoint is `streamlit_demo/app.py`. Use the demo requirements for the demo and the backend requirements in a separate environment when testing the original backend.
- **SQLite initialization error**. From the repository root, check the active driver with `python -c "from backend.app.sqlite_driver import sqlite3; print(sqlite3.sqlite_version)"`. KadaiOS uses `STRICT` tables, which require SQLite 3.37 or newer. Check the app logs for missing dependencies or temporary-directory permission errors.
- **Microphone unavailable**. Open the app directly over HTTPS or localhost. Check browser microphone permissions and select the matching language. If the browser or speech service is unavailable, type the command or use your keyboard's dictation feature.
- **No spoken reply**. Select **Play reply** after the assistant responds and check that your browser has a voice for that reply's language.
