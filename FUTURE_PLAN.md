# ALOS — Future Roadmap & Custom Model Plan

> **Vision:** ALOS grows from a local AI assistant into a complete AI platform powered by its own purpose-built language model — fully offline, fully open-source, and deeply integrated with hardware, skills, and real-world tools.

---

## Phase 2 — Platform Expansion (Near Term)

Building on the current v2.0 foundation.

### 2.1 Connectors (Skills for External Services)

| Connector | Tools | Status |
|---|---|---|
| Gmail | Read, draft, send, search emails | Planned |
| Google Calendar | Create, view, update events, find free time | Planned |
| Notion | Read/write pages, databases | Planned |
| Slack | Send messages, read channels | Planned |
| GitHub | Create issues, view PRs, search repos | Planned |
| WhatsApp | Send messages via Web API | Planned |
| Spotify | Play/pause, control, queue songs | Planned |

### 2.2 Advanced GUI Features

- [ ] Dark/light theme toggle
- [ ] Chat history browser (searchable message log)
- [ ] Plugin marketplace browser (install skills from GitHub)
- [ ] Multi-window support (detachable panels)
- [ ] Mobile companion app (Flutter — Android/iOS)

### 2.3 Multi-modal Input

- [ ] Image input — drag-and-drop image into chat for analysis
- [ ] PDF reading — summarize documents
- [ ] Clipboard watcher — auto-summarize copied text
- [ ] Screenshot analysis — ask ALOS about anything on screen

### 2.4 ESP32 Hardware Expansion

- [ ] DHT22 temperature/humidity sensor integration
- [ ] IR blaster — control AC, TV, appliances
- [ ] BLE proximity detection (know when Sandy is near)
- [ ] Multiple ESP32 nodes — room-by-room control
- [ ] Battery status monitoring

---

## Phase 3 — ALOS Custom Language Model

> **The big goal:** Replace Ollama with a custom language model built and trained specifically for ALOS use cases. Smaller, faster, smarter for personal assistant tasks — and 100% ours.

### Why Build a Custom Model?

| Reason | Details |
|---|---|
| **Task-specific** | General LLMs waste capacity on irrelevant knowledge. An ALOS model optimizes for scheduling, health, code, smart home, and conversation |
| **Smaller footprint** | A 1–3B parameter model fine-tuned on ALOS tasks outperforms a 7B general model on those tasks |
| **No dependency** | No Ollama, no external runtime — ALOS runs standalone |
| **Privacy** | The model is trained on your own data, for your own use |
| **Customizable** | Sandy's voice, preferences, and patterns baked in |
| **Open source** | Full weights and training code published |

---

### Model Architecture Plan

#### Model Name: **ALOS-LM**

| Property | Specification |
|---|---|
| Architecture | Transformer decoder (GPT-style) |
| Parameter count | 1B → 3B → 7B (staged releases) |
| Context window | 8,192 tokens (Phase 1), 32K (Phase 2) |
| Precision | float16 / int8 quantized for CPU inference |
| Tokenizer | Custom BPE tokenizer trained on ALOS domain data |
| Languages | English (primary), multilingual expansion later |
| License | Apache 2.0 (open weights) |

#### Architecture specifics

```
ALOS-LM v1 (1B params)
├── Embedding layer         — 2048 dim
├── 24 Transformer blocks
│   ├── Multi-head attention (16 heads, GQA)
│   ├── RoPE positional encoding
│   ├── SwiGLU FFN (5504 intermediate dim)
│   └── RMSNorm (pre-norm)
├── Output projection       — vocab_size (32K tokens)
└── Tool-call head          — structured JSON output for skills/MCP
```

---

### Training Plan

#### Stage 1 — Pre-training (Foundation)

**Goal:** Teach the model general language understanding.

**Dataset:**
| Source | Size | Purpose |
|---|---|---|
| OpenWebText | 40B tokens | General language |
| Wikipedia (EN) | 4B tokens | Factual knowledge |
| GitHub Code | 10B tokens | Code generation |
| ArXiv (CS/AI papers) | 2B tokens | Technical reasoning |
| Common Crawl (filtered) | 20B tokens | Diverse language |
| **Total** | **~76B tokens** | |

**Training config:**
```yaml
model:    alos-lm-1b
batch_size: 2048 sequences
seq_len:  2048 tokens
optimizer: AdamW (lr=3e-4, cosine decay)
hardware:  4x RTX 4090 (or cloud A100s)
duration:  ~2 weeks
```

#### Stage 2 — Supervised Fine-Tuning (SFT)

**Goal:** Teach ALOS-LM to respond in the ALOS style — concise, personal, structured.

**Dataset (custom, domain-specific):**
| Category | Examples | Format |
|---|---|---|
| Scheduling | "Schedule dentist Friday 3pm" → structured response | Instruction → Response |
| Health logging | "I drank 2 glasses of water" → log + tip | Instruction → Response |
| Task management | "Add high priority task: finish report" → confirmation | Instruction → Response |
| Smart home | "Turn on the lights" → relay command JSON | Instruction → Tool call |
| Code generation | "Write a FastAPI endpoint" → working code | Instruction → Code |
| Conversation | Natural back-and-forth ALOS chat style | Multi-turn dialog |
| Tool use | Skill/MCP tool call and result injection | Instruction → Tool → Result |
| **Total** | **~500K examples** | |

#### Stage 3 — RLHF / DPO Alignment

**Goal:** Align the model with Sandy's preferences — tone, brevity, accuracy.

- Collect preference pairs: (good response, bad response) for ALOS tasks
- Apply DPO (Direct Preference Optimization) — simpler than full RLHF, no reward model needed
- Fine-tune for: no hallucination of events/tasks, concise answers, warm tone

#### Stage 4 — Tool-Call Fine-Tuning

**Goal:** Teach ALOS-LM to natively output structured JSON tool calls (like Claude's tool use).

**Format:**
```json
{
  "thinking": "User wants to schedule a meeting",
  "tool_call": {
    "skill": "schedule",
    "action": "add_event",
    "args": {
      "title": "Doctor appointment",
      "datetime": "2026-04-20T15:00"
    }
  }
}
```

This replaces the current keyword-based intent detector with native model-driven tool selection.

---

### ALOS-LM Integration Architecture

```
User input
    │
    ▼
ALOS-LM (replaces Ollama + IntentDetector)
    │
    ├── Plain text response → ChatPanel
    │
    └── Tool call JSON detected
            │
            ├── Skill tool  → SkillRegistry.call(skill, tool, args)
            └── MCP tool    → MCPRegistry.call_tool(name, args)
                    │
                    └── Result injected back → ALOS-LM → Final response
```

**Backend change:** `core/engine.py` gets an `ALOSLMEngine` class alongside `ALOSEngine` (Ollama). User can switch in `config.json`:

```json
{
  "ai": {
    "backend": "alos-lm",
    "alos_lm": {
      "model_path": "models/alos-lm-1b-q8.gguf",
      "context_length": 8192,
      "threads": 8
    }
  }
}
```

---

### Infrastructure Requirements

#### Development Machine (minimum)

| Component | Minimum | Recommended |
|---|---|---|
| GPU | RTX 3090 (24 GB VRAM) | 2x RTX 4090 (48 GB VRAM) |
| RAM | 64 GB | 128 GB |
| Storage | 2 TB NVMe | 4 TB NVMe |
| CPU | 16-core | 32-core AMD Threadripper |
| OS | Ubuntu 22.04 | Ubuntu 22.04 |

#### Cloud Training (optional, cost-effective)

| Provider | Instance | Cost/hr | Use |
|---|---|---|---|
| Lambda Labs | 8x A100 80GB | ~$12/hr | Pre-training |
| Vast.ai | 4x RTX 4090 | ~$2/hr | Fine-tuning |
| RunPod | A100 40GB | ~$1.5/hr | Experiments |

#### Software Stack

| Tool | Purpose |
|---|---|
| PyTorch 2.x | Core training framework |
| Hugging Face Transformers | Model architecture base |
| TRL (Transformer RL) | SFT + DPO training |
| DeepSpeed / FSDP | Distributed training |
| Weights & Biases | Training monitoring |
| llama.cpp | CPU inference (GGUF format) |
| GGUF quantization | 4-bit / 8-bit for local PC |
| FastAPI | Model serving API (replaces Ollama API) |

#### Python Dependencies (additions)

```txt
# Model training
torch>=2.2.0
transformers>=4.40.0
datasets>=2.18.0
trl>=0.8.0
peft>=0.10.0        # LoRA fine-tuning
accelerate>=0.29.0
deepspeed>=0.14.0

# Inference
llama-cpp-python>=0.2.50
ctransformers>=0.2.27

# Data processing
sentencepiece>=0.2.0
tokenizers>=0.19.0

# Monitoring
wandb>=0.17.0
```

---

### Milestones & Timeline

| Milestone | Target | Description |
|---|---|---|
| **M1** | Phase 2 start | Connectors (Gmail, Calendar) done as Skills |
| **M2** | Month 3 | Custom tokenizer trained on ALOS domain data |
| **M3** | Month 6 | ALOS-LM 1B pre-training complete |
| **M4** | Month 7 | SFT + DPO on ALOS task dataset |
| **M5** | Month 8 | Tool-call fine-tuning (skills + MCP integration) |
| **M6** | Month 9 | GGUF quantization + CPU inference working |
| **M7** | Month 10 | ALOS-LM replaces Ollama in ALOS v3.0 |
| **M8** | Month 12 | ALOS-LM 3B model + open-weight release |

---

### Open Source Model Release Plan

When ALOS-LM is ready:

1. **Weights published** on Hugging Face: `sandy001-kki/alos-lm-1b`
2. **GGUF versions** for CPU inference: `alos-lm-1b-q4_k_m.gguf`, `alos-lm-1b-q8_0.gguf`
3. **Training code** published in this repo under `model/` directory
4. **Dataset** (non-personal portion) released as `alos-sft-dataset` on HuggingFace
5. **Model card** with full training details, evals, and benchmarks

---

### How You Can Help

- **Data collection** — Contribute high-quality instruction-response pairs for ALOS tasks
- **Compute** — Contribute GPU hours for training runs
- **Evaluation** — Test the model and report issues
- **Fine-tuning** — Help improve specific domains (medical, coding, multilingual)
- **Inference optimization** — Help make it faster on low-end hardware

Open an issue or discussion on GitHub to get involved!

---

## Phase 4 — ALOS as a Platform

Long-term vision once the custom model is proven:

- **ALOS Cloud** — optional hosted version for users without powerful hardware
- **ALOS Hub** — community marketplace for skills, connectors, and model adapters
- **ALOS Mobile** — full Flutter app with on-device inference (quantized 1B model)
- **ALOS API** — expose ALOS capabilities as a REST API for third-party apps
- **Multi-agent** — multiple ALOS instances collaborating on complex tasks
- **Memory graph** — vector DB for long-term semantic memory (replacing SQLite for memory)

---

*Developed by [Sandeep Kumar Bollavaram](https://sandeepkumarbollavaram.in) — B.Tech CSE, SCSVMV University*  
*GitHub: [github.com/sandy001-kki](https://github.com/sandy001-kki) · LinkedIn: [linkedin.com/in/sandeepbollavaram](https://linkedin.com/in/sandeepbollavaram)*
