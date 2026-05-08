# 🚀 Marketing Crew AI

A multi-agent AI marketing crew built with **CrewAI** and **Ollama (Mistral)** that autonomously researches, plans, and creates a full week of marketing content for any product — including strategy docs, social media posts, reel scripts, and SEO-optimised blogs.

Comes with a **Streamlit UI** (`app.py`) for a visual, real-time view of the crew running.

---

## 🏗️ Architecture

![Architecture](architecture.svg)

---

## 🤖 Agents

| Agent | Role |
|---|---|
| 🎯 Head of Marketing | Market research + strategy |
| 📱 Social Media Creator | Posts, email campaigns, reel scripts |
| ✍️ Content Writer | Blog research + drafting |
| 🔍 SEO Specialist | Keyword optimisation + meta tags |

---

## 📋 Tasks (Sequential)

| # | Task | Output file |
|---|---|---|
| 1 | `market_research` | `resources/drafts/market_research.md` |
| 2 | `prepare_marketing_strategy` | `resources/drafts/marketing_strategy.md` |
| 3 | `create_content_calendar` | `resources/drafts/content_calendar.md` |
| 4 | `prepare_post_drafts` | `resources/drafts/posts/social_media_posts.md` |
| 5 | `prepare_scripts_for_reels` | `resources/drafts/reels/reel_scripts.md` |
| 6 | `content_research_for_blogs` | `resources/drafts/blogs/blog_research.md` |
| 7 | `draft_blogs` | `resources/drafts/blogs/blog_drafts.md` |
| 8 | `seo_optimization` | `resources/drafts/blogs/seo_optimized_blogs.md` |

---

## 🛠️ Setup

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) installed and running
- A free [Serper API key](https://serper.dev) for web search

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/marketing-crew-ai.git
cd marketing-crew-ai
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Pull the model

```bash
ollama pull mistral:latest
```

### 4. Configure environment

```bash
cp .env.example .env
# Edit .env and add your SERPER_API_KEY
```

### 5. Keep model loaded between tasks (recommended)

Prevents timeout errors when Ollama unloads the model between tasks:

```bash
curl -X POST http://localhost:11434/api/generate \
  -d '{"model":"mistral:latest","keep_alive":-1}'
```

---

## ▶️ Running

### Streamlit UI

```bash
streamlit run app.py
```

Fill in your product details and click **Launch Marketing Crew**. Live output streams in the console panel; output files appear in the sidebar file browser when done.

### CLI (direct)

```bash
python -m crew
```

---

## 📁 Project Structure

```
market_resercher/
├── app.py                  # Streamlit UI
├── crew.py                 # CrewAI crew definition
├── main.py                 # Alternative entry point
├── architecture.svg        # System architecture diagram
├── .env.example            # Environment variable template
├── requirements.txt        # Python dependencies
├── config/
│   ├── agents.yaml         # Agent role, goal, backstory definitions
│   └── tasks.yaml          # Task descriptions and expected outputs
└── resources/
    └── drafts/             # All generated output files (git-ignored)
        ├── market_research.md
        ├── marketing_strategy.md
        ├── content_calendar.md
        ├── posts/
        │   └── social_media_posts.md
        ├── reels/
        │   └── reel_scripts.md
        └── blogs/
            ├── blog_research.md
            ├── blog_drafts.md
            └── seo_optimized_blogs.md
```

---

## ⚙️ Configuration

All inputs are passed at runtime — nothing is hardcoded:

| Input | Description | Example |
|---|---|---|
| `product_name` | Name of your product | `AI Excel Automation Tool` |
| `product_description` | What it does | `Automates repetitive Excel tasks using AI` |
| `target_audience` | Who it's for | `Small and Medium Enterprises (SMEs)` |
| `budget` | Marketing budget | `Rs. 50,000` |

Edit the `__main__` block in `crew.py` for CLI runs, or enter them directly in the Streamlit UI.

---

## 🔧 Troubleshooting

### `Request timed out` errors

Ollama unloads Mistral from RAM after ~5 minutes of inactivity. The retry logic handles it automatically (up to 5 retries), but you can prevent it entirely by pinning the model in RAM:

```bash
curl -X POST http://localhost:11434/api/generate \
  -d '{"model":"mistral:latest","keep_alive":-1}'
```

Or add this to your `.env`:

```
OLLAMA_KEEP_ALIVE=-1
```

### `charmap codec` errors on Windows

Already handled automatically in `app.py`. If running `crew.py` directly from the terminal on Windows:

```bash
set PYTHONUTF8=1
python -m crew
```

### CrewAI telemetry / network errors

These are harmless warnings. To silence them, add to `.env`:

```
CREWAI_TELEMETRY_OPT_OUT=true
OTEL_SDK_DISABLED=true
LITELLM_LOCAL_MODEL_COST_MAP=true
```

### Output files not being saved

The `output_file` parameter on each task guarantees files are written directly by CrewAI, bypassing the agent's decision to call `FileWriterTool`. If files are still missing, check that the `resources/drafts/` directory exists — it is created automatically on startup.

---

## 🧰 Tech Stack

| Tool | Purpose |
|---|---|
| [CrewAI](https://github.com/crewAIInc/crewAI) | Multi-agent orchestration |
| [Ollama](https://ollama.com) + Mistral 7B | Local LLM — zero API cost |
| [LiteLLM](https://github.com/BerriAI/litellm) | LLM provider abstraction layer |
| [Serper](https://serper.dev) | Google Search API for agents |
| [Streamlit](https://streamlit.io) | Web UI with live log streaming |
| [Pydantic](https://docs.pydantic.dev) | Structured output validation |

---

## 📄 License

MIT — free to use, modify, and distribute for personal or commercial projects. Just keep the copyright notice. See [LICENSE](LICENSE) for the full text.