# PRAHARI AI

**Intelligence Verified. Decisions Secured.**

A local research prototype for checking administrative instructions against their sources. Built for educational exploration of document verification in an Indian defence context. Independent of DRDO, the Indian Armed Forces and the Government of India. No endorsement, operational suitability, security certification or novelty claim is implied.

**Use only synthetic, fictional or publicly available unclassified material. Never upload sensitive or classified documents.**

![Command Centre with actual workflow history](assets/dashboard.png)

## The question behind the project

A signed manual calls for inspection every 30 days. A later circular says 15. The approval register still lists the circular as pending. A search engine can return all three. Which instruction has support, and what evidence would have to change to justify a different answer?

PRAHARI retrieves passages, checks authority and runs a second evaluation on a copy of the evidence. The lab shows which dependencies changed. A reviewer can supply evidence and resume the same case. The result is an extractive report with page and passage references. Model outputs are constrained to row selections. The model cannot invent free-form citations or call tools.

## Windows 11 setup

Install [Ollama for Windows](https://ollama.com/download/windows) and open it. Keep Python 3.14 installed. The project uses its own 64-bit Python 3.11 environment. If [Python Install Manager](https://docs.python.org/3/using/windows.html) is available as `pymanager.exe`, setup can install the missing 3.11 runtime alongside your default Python. With the legacy launcher, install [Python 3.11 x64](https://www.python.org/downloads/release/python-3119/) first. Use a PowerShell terminal in the project directory. The initial installation downloads packages and two model weights. Normal operation uses local files and localhost. No API key is needed.

For a Git checkout, start here. For an extracted archive, open its project folder directly.

```powershell
git clone https://github.com/Akshaya2720/PRAHARI-AI.git
cd PRAHARI-AI
ollama --version
.\scripts\setup.ps1
```

For an existing checkout that stopped with “No runtime installed that matches 3.11”, run the following from the project directory.

```powershell
git pull --ff-only
.\scripts\setup.ps1
```

If the manager is unavailable by name but your launcher supports `py install`, run `py install 3.11` and retry. Setup preserves an incompatible or incomplete .venv. Use a fresh checkout or rename that folder before retrying.

| PowerShell command | Purpose |
|---|---|
| `.\scripts\setup.ps1 -CheckOnly` | Check Python 3.11 x64 and the Ollama service before dependency installation |
| `.\scripts\setup.ps1 -NoLaunch` | Finish installation and indexing without starting Streamlit |
| `.\scripts\setup.ps1 -Offline` | Reuse the installed environment, local Qwen and MiniLM without downloading packages or reseeding the vault |

Open [127.0.0.1:8501](http://127.0.0.1:8501). The setup script creates a virtual environment, checks dependencies, downloads Qwen and MiniLM, generates the demo, and starts Streamlit. If local policy blocks scripts, use the commands below with the virtual environment's Python directly. Keep Windows security controls enabled.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pip check
ollama pull qwen2.5:3b
python scripts/prepare.py
python scripts/generate_demo_data.py
streamlit run app.py
```

Activation is optional. Without activation replace each Python call with `& .\.venv\Scripts\python.exe`, use `-m pip` for packages and launch with the following command. This is also the daily startup command after installation.

```powershell
& .\.venv\Scripts\python.exe -m streamlit run app.py
```

The [Qwen2.5 3B tag](https://ollama.com/library/qwen2.5:3b) is the default. Ollama selects available GPU layers. MiniLM uses the device detected by PyTorch. A CPU build of PyTorch runs embeddings on CPU. Check placement during a query with `ollama ps` and `nvidia-smi`. To force CPU, copy `.env.example` to `.env`, set `PRAHARI_CPU=1` and restart. A 4096-token context and small embedding batches limit memory demand. RTX 3050 performance remains unmeasured.

## Reproduce the evidence change

1. Open **Document Vault**. The generator writes 14 fictional Banyan Paper Academy documents under `data/synthetic_documents` and indexes them. Re-running it skips existing IDs.
2. In **Intelligence Query**, ask “How often is equipment inspection required?” Inspect M24, C26 and REG. The approved manual provides provisional support for 30 days. The pending circular proposes 15 days. The conflict interrupts the case.
3. In **Counterfactual Lab**, select C26 and Approved. Leave the register checkbox clear. Run the comparison. The register still contradicts approval, so review remains necessary.
4. Repeat with the register replacement checkbox enabled. This assumes the old register entry has been withdrawn and approval supplied. C26 explicitly supersedes M24. The revised rule-based conclusion is 15 days. The original vault stays unchanged.
5. In **Evidence Graph**, select that case and click a node to see the underlying passage and dependencies. Red edges disappear under the scenario, green edges appear, and dashed conflict links represent model inference.
6. In **Human Review**, choose the original case. Supply a relevant new document or correct the evidence in the vault. Record a decision and justification, then resume. A decision closes the review cycle. If the evidence still conflicts, the report retains its warning. The scenario cannot approve an actual document.
7. **Agent Monitor** shows the compiled graph, timings, row selections and events. **Audit Logs** exports sanitized workflow events as CSV. Notes stay in case history.

![Local counterfactual comparison](assets/lab.png)
![Interactive evidence graph](assets/graph.png)

### Using your own public examples

Upload a text PDF, UTF-8 TXT or Markdown file. Use a unique identifier per revision, for example MAN1 and MAN2. Record the issuer, issue date, approval and explicit predecessor ID. Leave unknown approval as Unknown. A newer revision alone cannot replace an older one. Match the issuing authority and specify the predecessor. Approval records use a separate line in the form `Approval for MAN2: Pending.` with Approved, Pending or Rejected. Use short English sentences and ISO dates. To model a contradictory revision, index both versions and simulate removing or reactivating one. Challenge marks one selected passage unverifiable. The lab replays the retrieved set, so unrelated targets may have no effect.

## Architecture

```mermaid
flowchart TD
    UI["Streamlit workspace"] --> V["Validation and PyMuPDF"]
    V --> SQL["SQLite metadata and passages"]
    V --> E["Sentence Transformers MiniLM"]
    E --> C["Persistent Chroma vectors"]
    UI --> G["LangGraph StateGraph"]
    G --> C
    G --> SQL
    G --> L["LangChain ChatOllama and Qwen"]
    G --> S["SQLite checkpoints and audit"]
    G --> P["NetworkX and PyVis"]
```

### Conditional workflow

```mermaid
flowchart LR
q["Supervisor"] --> r["Retrieval"] --> a["Authority"] --> c["Contradictions"] --> x["Counterfactual"] --> v{"Evidence verification"}
v -->|"Missing · retry once"| r
v -->|"Unresolved"| h["Human review"]
h -->|"Resume by thread"| v
v -->|"Verified or closed"| f["Report"]
style v fill:#dce8d1
style h fill:#f8e4b9
```

[Editable FigJam workflow](https://www.figma.com/board/Ddo2DaD9xExqAxxz3Uk5xy) · [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) · [ChatOllama](https://docs.langchain.com/oss/python/integrations/chat/ollama)

![Actual agent monitor](assets/monitor.png)

## Implementation guide by phase

Run the commands in order after installing dependencies. Each phase works on the same project. The first model download requires internet access.

| Phase | Code and responsibility | PowerShell verification |
|---|---|---|
| 1. Local inference | `config.py` reads environment settings. In `services/llm_service.py`, `select` chains a LangChain prompt to ChatOllama with a Pydantic list of permitted row indices. | `python -m services.llm_service` |
| 2. Ingestion | `tools/pdf_parser.py` extracts page text and assigns SHA-256 passage keys. `services/document_service.py` stores revisions. `tools/vector_store.py` encodes text and searches Chroma by cosine distance. | `python scripts/prepare.py` then `python -m pytest tests/test_retrieval.py -q` |
| 3. Supervisor and retrieval | `state.py` describes shared data. `agents/supervisor.py` selects a plan and routes verification. `agents/retrieval.py` finds relevant passages and attaches linked register records. Each node returns changes to shared state. | `python scripts/generate_demo_data.py` |
| 4. Authority and disagreement | `agents/authority.py` checks dates, issuer, approval and explicit replacement. `agents/contradiction.py` compares numbers, ISO dates, negation and register entries. `models.py` validates findings. | `python -m pytest tests/test_contradiction.py -q` |
| 5. Replay | `agents/counterfactual.py` copies the evidence, applies one change, reruns authority, comparison and citation checks, then compares edges. `tools/dependency_graph.py` builds the interactive graph. | `python -m pytest tests/test_counterfactual.py -q` |
| 6. Verification and review | `agents/verifier.py` checks exact text, page and source against SQLite. `graph.py` uses SqliteSaver, interrupt and Command to persist and resume a thread. The verifier permits one wider search and a fresh pass after review. The graph has a 28-step recursion limit. | `python -m pytest tests/test_workflow.py -q` |
| 7. UI | `app.py` connects ten sections. `views/dashboard.py`, `views/vault.py` and `views/results.py` render case data and evidence. | `python -m streamlit run app.py` |
| 8. Evaluation | `tests/` covers failure modes and review persistence. `scripts/evaluate.py` generates an isolated vault and writes measured results to `assets/results.json`. | `python scripts/evaluate.py` |

## Measured evaluation

Tested on Linux, Python 3.11.18, CPU, Ollama 0.17.4 and local Qwen2.5 3B. A clean run passed **14 tests** with live inference enabled. Chromium opened all ten sections and rendered the PyVis canvas. Windows installation and GPU operation have not been run here.

```powershell
$env:PRAHARI_LIVE = "1"
python -m pytest -q
python scripts/evaluate.py
```

Without the environment flag, pytest skips the live model test. [Per-case benchmark output](assets/results.json) covers 21 labelled synthetic queries over the 14 documents. It uses MiniLM, Chroma and deterministic verification with the LLM disabled. The examples were used during development and threshold tuning. These are in-sample checks, unsuitable for estimating accuracy on other documents.

| Measure | Recorded value | Definition |
|---|---:|---|
| Retrieval precision | 1.0000 | Relevant document IDs divided by returned IDs |
| Conflict precision | 1.0000 | Correct open-conflict flags divided by all positive flags |
| Conflict recall | 1.0000 | Correct open-conflict flags divided by labelled positives |
| Citation validity | 1.0000 | Cited keys matching source, page and text |
| Unsupported claim rate | 0.0000 | Invalid, irrelevant or inactive cited passages divided by cited passages |
| Authority accuracy | 1.0000 | Target status matches the labelled status |
| Counterfactual consistency | 1.0000 | Exact match of revised supporting document sets |
| Mean workflow time | 0.0964 s | Warm run through completion or interruption, excluding reviewer time and initial indexing |

The unsupported rate measures cited extracts only. It does not measure semantic entailment. Real Ollama smoke runs returned a provisional 30-day inspection interval, a verified 14-day library loan and no single training deadline. Model selection can be inaccurate even with valid JSON. Cosine similarity is relevance, never confidence.

## Safety, recovery and limitations

- Keep the service on loopback. No authentication, encryption at rest, digital signature validation or tamper-proof logging is provided. Approval depends on supplied metadata. The prototype is for a single trusted local user.
- File names are validated, uploads stay in memory during parsing, and no uploaded code is executed. The app rejects oversized, encrypted and unreadable files. Limits are 8 MiB, 100 PDF pages, 200,000 characters and 1,500 chunks. Scans need separate OCR. PDF parsing runs in process and is not sandboxed.
- Documents are untrusted prompt data. The LLM has no tools or filesystem access through the chain. Only constrained indices are accepted. Adversarial text can still bias relevance. Inspect the original passage. The lab compares deterministic checks, while a live verifier can additionally withhold an answer for relevance.
- Streamlit statistics, Chroma anonymized telemetry and LangSmith tracing are disabled by default. Use a local Ollama model and turn off Ollama cloud features in its settings. Model preparation is an explicit online step. The runtime does not upload documents.
- Local SQLite, Chroma, case history and checkpoints live under ignored `storage/`. Deletion removes active passages and vectors. Historical checkpoints and cases retain prior excerpts. Do not publish this directory. Audit events hold IDs, event summaries and error types. The audit trail is workflow-level.
- Start Ollama or run `ollama serve` if offline. Check `ollama list`. Re-pull the model if absent. Increase `PRAHARI_TIMEOUT` for slow CPU inference. On an inference error, retry or deliberately switch off **Use local LLM** to run rules and embeddings. No fake response is substituted.
- If MiniLM is absent, run `python scripts/prepare.py`. For stale vectors, select **System Settings → Rebuild local vector index**. Close other writers before retrying a locked database. A failed run can be started again from Intelligence Query.
- Retrieval and lexical matching may miss paraphrases, multi-page context, or an instruction in a large file. The detector can conflate unrelated numbers. Model analysis is bounded to the first 12 candidate rows per call. Only a narrow register syntax and explicit predecessor links are supported. The graph records rule matches and model suggestions, not proof of truth.
- Future work includes independent evaluation on unseen public policies, stronger register parsing, cryptographic provenance, isolated PDF processing, authenticated review and Windows GPU profiling.

See [LICENSE](LICENSE) for source rights. Third-party model terms apply separately.
