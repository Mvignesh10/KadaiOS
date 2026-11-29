# KadaiOS Interactive Web Demo

This Streamlit app runs the same KadaiOS business operations and multilingual assistant in the browser. Pick one of the three fictional shops to start. Every browser session has its own temporary SQLite database.

From the repository root in Windows PowerShell with Python 3.12 installed:

```powershell
python -m venv .streamlit-venv
.\.streamlit-venv\Scripts\python.exe -m pip install -r streamlit_demo/requirements.txt
.\.streamlit-venv\Scripts\python.exe -m streamlit run streamlit_demo/app.py
```

Open [http://localhost:8501](http://localhost:8501). See the [deployment guide](../docs/STREAMLIT_DEPLOYMENT.md) for Community Cloud settings, tests and browser speech behavior.
