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

One model lookup and three generation requests are made on a normal run. No customer data is used. This command is separate from Pytest to keep free-tier usage intentional. Check [Groq limits](https://console.groq.com/docs/rate-limits) for your quota. If the command fails, it exits with code 1. Check the first missing PASS line to identify the failing step.

## Walkthrough and interview notes

1. **Configuration.** app/config.py reads the root .env and validates the model name, secret, positive timeout and retry limit (0–2). The key is masked in the settings representation. Database settings are reserved for later phases.
2. **Model access.** app/check_groq.py uses the Groq SDK for model metadata. A model listed publicly may still be unavailable to a specific account.
3. **Generation.** app/agent/llm.py builds ChatGroq once per run. Temperature zero reduces variation. The first prompt requests READY and checks for nonempty text.
4. **Structured output.** Given “ORD001 has shipped”, the model must extract order_id ORD001 and status shipped. LangChain sends a strict JSON schema. Pydantic checks the types and permitted statuses. Comparing the values to the known example catches a response that fits the schema but contains the wrong facts.
5. **Tool calling.** The next request advertises a small Python function using bind_tools. The model returns a function name and arguments. Python checks that exactly one call requests sample_order_status for ORD001 and only then runs the function locally. No database or transaction is involved.

**Why separate requests?** [Groq structured outputs](https://console.groq.com/docs/structured-outputs) and native tool calls require separate requests. Structured output gives the application validated data. A tool call asks the application to perform a specific operation. The application controls whether it runs.

**What happens on failure?** The SDK handles transient retries within LLM_MAX_RETRIES. For rate limits, wait for quota recovery. For a timeout, check connectivity or adjust LLM_TIMEOUT_SECONDS. For authentication or model errors, verify the local key and account access. No paid fallback is configured.

**Phase gate.** Confirm all four live checks and review the results before approving Phase 2.
