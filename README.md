# Mythos & Canon Engine — Neuro-Symbolic AI Worldbuilding Studio

[![Open in Streamlit](https://streamlit.io)](https://mythos-canon-engine.streamlit.app)
![Python](https://shields.io)
![Streamlit](https://shields.io)
![Architecture](https://shields.io)
![License](https://shields.io)

**Mythos & Canon Engine** is an interactive narrative design and worldbuilding studio that solves the core problem of Large Language Models in games and interactive fiction: **narrative hallucinations and state inconsistency**.

Instead of relying purely on LLM context windows, the system pairs a structured mythological/historical pattern ontology with **Canon Guard** — a deterministic, transactional state-machine validator with an automated self-correction loop.

---

## Core Architecture

### 1. Structured Narrative Ontology (`knowledge_base.json`)
* **Bilingual Knowledge Base (EN/RU):** Maps user concepts to classical dramatic mechanics, historical prototypes, and pop-culture archetypes across characters, factions, politics, economy, magic/tech systems, and geography.
* **Graph Visualization:** Interactive dependency graph powered by **PyVis**.

### 2. Canon Guard — Deterministic State Engine (`world_state.py`)
* **Transactional Scene Execution:** Every generated scene is parsed into discrete world events (`move`, `pick_up_item`, `transfer_item`, `share_fact`, `kill`) and applied atomically. If any event violates world logic, the entire scene rolls back (`CanonError`).
* **Location Graph Topology:** Enforces spatial connectivity (`connected_to`), preventing characters from teleporting across disconnected regions.
* **Epistemic Logic (Fog of Knowledge):** Tracks `known_facts` per character to prevent LLM metagaming — characters cannot reveal or act upon secrets they haven't personally learned.

### 3. LLM Self-Correction Loop (`app.py` & `eval.py`)
* When an LLM generates an event that breaks world rules (e.g., transferring an item across different locations or leaking an unknown secret), `CanonError` intercepts the output, feeds the exact logical violation back to the model, and forces a canon-compliant rewrite.
---

## Quick Start

### 1. Clone & Install
```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
pip install -r requirements.txt
```

### 2. Configure Environment
Copy the example environment file and add your API key (supports OpenAI, OpenRouter, or any OpenAI-compatible endpoint):
```bash
cp .env.example .env
```

### 3. Run the Studio
```bash
streamlit run app.py
```

---


### 4. Run the Rest API Server
curl -X POST "http://127.0.0" \
  -H "Content-Type: application/json" \
  -d '{
    "state": {
      "locations": { "aldric": "throne_room" },
      "inventory": {}
    },
    "events": [
      {
        "type": "pick_up_item",
        "actor": "aldric",
        "item": "royal_seal"
      }
    ]
  }'


## Testing & Evaluation Benchmark
Run the deterministic unit test suite:
```bash
python -m unittest test_world_state.py -v
```

Run the LLM hallucination & self-correction benchmark (`eval.py`):
```bash
python eval.py
```

| Metric | Description | Result (`gpt-4o-mini`) |
| :--- | :--- | :---: |
| **Total Scenes** | Adversarial narrative prompts testing spatial & causal traps | **8** |
| **First Pass** | Valid scenes generated without canon violations (`62.5%`) | **5** |
| **Fixed on Retry** | Hallucinations caught by Canon Guard and auto-corrected (`37.5%`) | **3** |
| **Failed** | Unrecoverable logic violations safely blocked (`0%`) | **0** |
| **Final Canon Consistency** | Overall narrative consistency achieved with Canon Guard | **100% (8/8)** |
---

## Roadmap

- [ ] Vector-based semantic search (RAG) over `knowledge_base.json`
- [x] REST API wrapper ('FastAPI') for Unity / Unreal Engine integration('api.py')
- [ ] Dynamic faction reputation & world-rule modifiers
