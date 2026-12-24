# InsightGen 📊

InsightGen is a GenAI-powered business analytics web app built with **Streamlit**, **Pandas**, **Plotly**, and **Google Gemini** (with optional **Anthropic Claude** support).

Upload any CSV or Excel dataset (or load the built-in Superstore sample) to instantly get:
1. **Automated Data Profiling**: Row/column counts, data types, missing values, numeric stats, and category breakdowns.
2. **Interactive Visualizations**: 4 auto-generated Plotly charts (numeric distribution, top categories, correlation heatmap, and time-series trend).
3. **5 Structured AI Insights**: Headline, data-backed explanation, and concrete recommended action rendered as cards, plus an optional executive summary.
4. **Multi-Turn Q&A Chat**: Ask follow-up business questions grounded in the computed summary statistics (raw rows are never sent to the LLM).

---

## 🛠️ Tech Stack

- **Python** 3.10+
- **Streamlit** (dashboard UI & session state)
- **Pandas & OpenPyXL** (CSV/Excel ingestion & profiling)
- **Plotly** (interactive visualizations)
- **Google Gemini API** (`google-genai`, `gemini-2.5-flash` with `gemini-2.0-flash` fallback)
- **Anthropic Claude API** (optional, `claude-sonnet-4-6`)
- **python-dotenv** (local `.env` management)

---

## 📁 Project Structure

```text
InsightGen/
├── app.py                  # Main Streamlit dashboard
├── requirements.txt        # Python dependencies
├── .gitignore              # Excludes venv/ and .env secrets
├── .env.example            # Template for API keys
├── test_api.py             # API connectivity diagnostic script
├── utils/
│   ├── __init__.py
│   ├── data_processor.py   # Summary statistics engine
│   ├── ai_engine.py        # Gemini & Claude API wrappers
│   ├── chart_builder.py    # Plotly chart generators
│   └── sample_generator.py # Offline Superstore CSV generator
└── sample_data/
    └── superstore.csv      # Generated automatically on demand
```

---

## 🚀 Run Locally (Windows PowerShell)

```powershell
# 1. Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure your API key
copy .env.example .env
# Edit .env and set GEMINI_API_KEY (free key from https://aistudio.google.com/)

# 4. (Optional) Generate sample data and test API connectivity
python utils/sample_generator.py
python test_api.py

# 5. Launch the app
streamlit run app.py
```

---

## ☁️ Deploy on Streamlit Cloud

1. Push this repo to **GitHub** (verify `.env` is **not** committed).
2. Open [share.streamlit.io](https://share.streamlit.io), connect your GitHub repo, and select `app.py`.
3. Under **Advanced settings → Secrets**, add:
   ```toml
   GEMINI_API_KEY = "your_gemini_api_key_here"
   ```
4. Click **Deploy**.
