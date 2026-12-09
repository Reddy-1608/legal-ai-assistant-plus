# Legal AI Assistant — explainable contract risk review

[![tests](https://github.com/Reddy-1608/legal-ai-assistant-plus/actions/workflows/tests.yml/badge.svg)](https://github.com/Reddy-1608/legal-ai-assistant-plus/actions/workflows/tests.yml) ![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Runs offline](https://img.shields.io/badge/runs-offline%20%7C%20Ollama%20%7C%20OpenAI-8A2BE2) ![LLM](https://img.shields.io/badge/-LLM-informational) ![NLP](https://img.shields.io/badge/-NLP-informational) ![Legal Tech](https://img.shields.io/badge/-Legal%20Tech-informational)

Reviews contracts the way a junior analyst would: splits them into **clauses**, classifies each one, flags **risks with transparent rules**, asks an LLM for a **plain-English explanation and negotiation tip**, detects **conflicts between documents**, and answers questions **with clause citations** — all measured against labelled samples. *Not legal advice.*

## Highlights
- Clause splitting and classification (term, termination, liability, data protection, non-compete, governing law …)
- Rule-based, auditable risk flags: auto-renewal traps, one-sided termination, unlimited liability, low caps, unrestricted international data transfers (UK GDPR), long non-competes, foreign governing law
- LLM layer explains *why* a clause is risky and how to negotiate it — rules decide, the model explains
- Cross-document conflict detection (e.g. order form vs. master agreement)
- Precision / recall evaluation for clause types, risk flags and conflicts

## How it works
```
contract -> split numbered clauses -> classify clause type -> risk rules -> LLM explanation + negotiation tip
several documents -> extract key terms -> conflicts
question -> retrieve clauses -> answer citing "clause n" 
```

**Tech stack:** Python · regex rules engine · NumPy / scikit-learn retrieval · Ollama / OpenAI · pytest

## Quickstart

```bash
git clone https://github.com/Reddy-1608/legal-ai-assistant-plus.git
cd legal-ai-assistant-plus
python -m venv .venv
# Windows (PowerShell): .venv\Scripts\Activate.ps1      macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
```

Pick a backend in `.env` (read automatically by `llm.py`):

| `LLM_BACKEND` | What happens |
|---|---|
| `ollama` (default) | Free local model via [Ollama](https://ollama.com): `ollama pull llama3.2:3b` |
| `openai` | Any OpenAI-compatible API; set `OPENAI_API_KEY` in `.env` (never committed) |
| `mock` | No model: deterministic offline stand-in used by the tests and CI |

## Run
```bash
python legal.py review data/contracts/saas_agreement.txt
python legal.py conflicts data/contracts/saas_agreement.txt data/contracts/order_form.txt
python legal.py ask "Can the supplier end the contract early?"
python legal.py eval
pytest -q
```
Example output (`review`):
```
- RISK unrestricted_data_transfer (clause 6 Data Protection): International data transfers without safeguards (UK GDPR risk).
- RISK long_non_compete (clause 8 Non-Compete): Non-compete longer than 12 months.
- RISK foreign_governing_law (clause 9 Governing Law): Governing law outside the UK.
```

## Results
| Task | Precision | Recall |
|---|---|---|
| Clause types | 1.00 | 1.00 |
| Risk flags | 1.00 | 1.00 |
| Conflicts | 1.00 | 1.00 |

*On the bundled labelled sample contracts (small, fictional). Next: evaluate on 10+ contracts from the public CUAD dataset.*

> CI runs the full test suite in offline mode on every push. Numbers above are pipeline checks on small bundled datasets,
> not claims about model quality on real-world data.

## Project structure
| Path | Purpose |
|---|---|
| `legal.py` | CLI: `review`, `conflicts`, `ask`, `eval`; risk rules and clause classifier |
| `ragcore.py` | Clause retrieval |
| `llm.py` | Backend-agnostic LLM client |
| `data/contracts/` | Fictional SaaS agreement + order form |
| `data/labels.json` | Gold labels for evaluation |
| `tests/` | pytest suite |

## Next steps
- Benchmark on CUAD contracts and report per-risk precision/recall
- Add a redline view that suggests replacement wording
- Compare rule-only vs. LLM-only vs. hybrid risk detection

## Engineering notes
- **Zero-dependency LLM client** (`llm.py`, standard library only): one interface for Ollama / OpenAI / mock, reads `.env`,
  retries with back-off, clear error messages when the model server is down, and per-run stats (calls, words, seconds).
- **Tested and reproducible:** `pytest` suite runs on every push via GitHub Actions (Python 3.10 and 3.12) in offline mode,
  so the pipeline is verified without API keys or a GPU.
- **Secrets stay out of git:** `.env`, virtual environments and generated outputs are ignored.

## Credit
Inspired by the learning path in [techwithprateek/agenticai-projects](https://github.com/techwithprateek/agenticai-projects).
This repository is my own re-implementation, extended with transparent risk rules, cross-document conflict detection, cited Q&A and precision/recall evaluation. Sample data is fictional.

## Author
**Manjunath Reddy Aenugu** · MSc Artificial Intelligence with Industry, University of Leicester
[LinkedIn](https://www.linkedin.com/in/manjunathreddya) · [GitHub](https://github.com/Reddy-1608)

## License
MIT — see [LICENSE](LICENSE).
