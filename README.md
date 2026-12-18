# Intelligent Customer Support Triage Agent

A local portfolio project using Groq, LangChain and LangGraph. [PLAN.md](PLAN.md) describes the seven phases. Phase 1 checks the model integration with one fictional order. The ticket database, workflow, API and UI come later.

## Phase 1 on Windows PowerShell

Use Python 3.11 from the project root. For a fresh checkout, run the following once. Skip the environment creation and installation if this workspace is already set up.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set GROQ_API_KEY in the local .env using a [Groq console key](https://console.groq.com/keys) from your free account. Keep GROQ_MODEL=openai/gpt-oss-20b for the initial demonstration. Shell variables override the file. Never paste keys into source files, screenshots or commits. Git ignores .env and tracks only the blank template.

### Offline verification

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
git check-ignore .env
```

The tests supply temporary configuration, mock provider responses and build the actual LangChain model bindings locally. They require no key and consume no requests.

### Live verification

```powershell
.\.venv\Scripts\python.exe -m app.check_groq
```

Expected output on success:

```text
PASS  Model available (openai/gpt-oss-20b)
PASS  Text generation
PASS  Strict structured output
PASS  Model-selected tool call and local execution
```


