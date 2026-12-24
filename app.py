import html
import os
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv(override=True)


def _sync_streamlit_secrets() -> None:
    """Copy keys from Streamlit Cloud secrets into env vars if present."""
    try:
        for key in ("GEMINI_API_KEY", "ANTHROPIC_API_KEY"):
            if not os.getenv(key) and key in st.secrets:
                os.environ[key] = str(st.secrets[key])
    except Exception:
        pass


_sync_streamlit_secrets()

from utils.ai_engine import answer_question, generate_insights, generate_summary
from utils.chart_builder import build_charts
from utils.data_processor import analyze_dataframe
from utils.sample_generator import generate_superstore_data

st.set_page_config(
    page_title="InsightGen - AI Business Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    .landing-title {
        background: linear-gradient(135deg, #8B5CF6 0%, #06B6D4 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 3rem;
        margin-bottom: 0.5rem;
    }
    .landing-subtitle {
        color: #94A3B8;
        font-size: 1.15rem;
        margin-bottom: 2rem;
    }
    .insight-card {
        background: rgba(30, 41, 59, 0.45);
        border: 1px solid rgba(139, 92, 246, 0.25);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 4px 20px -2px rgba(0, 0, 0, 0.2);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .insight-card:hover {
        transform: translateY(-2px);
        border-color: rgba(6, 182, 212, 0.5);
    }
    .insight-number {
        display: inline-block;
        background: linear-gradient(135deg, #8B5CF6 0%, #06B6D4 100%);
        color: white;
        font-weight: 700;
        border-radius: 50%;
        width: 28px;
        height: 28px;
        line-height: 28px;
        text-align: center;
        margin-right: 0.75rem;
        font-size: 0.9rem;
        vertical-align: middle;
    }
    .insight-headline {
        color: #F8FAFC;
        font-size: 1.15rem;
        font-weight: 600;
        display: inline-block;
        vertical-align: middle;
        margin: 0;
    }
    .insight-explanation {
        color: #CBD5E1;
        font-size: 0.95rem;
        margin-top: 0.75rem;
        line-height: 1.5;
    }
    .insight-recommendation-box {
        background: rgba(6, 182, 212, 0.08);
        border-left: 4px solid #06B6D4;
        padding: 0.75rem 1rem;
        margin-top: 1rem;
        border-radius: 0 8px 8px 0;
    }
    .recommendation-label {
        color: #06B6D4;
        font-size: 0.8rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.2rem;
    }
    .recommendation-text {
        color: #E2E8F0;
        font-size: 0.95rem;
        margin: 0;
    }
    div[data-testid="stMetric"] {
        background: rgba(30, 41, 59, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.06);
        padding: 1rem;
        border-radius: 10px;
    }
</style>
""",
    unsafe_allow_html=True,
)

# Initialize session state
defaults = {
    "df": None,
    "stats": None,
    "insights": [],
    "exec_summary": "",
    "history": [],
    "provider": "Gemini",
    "domain": "Sales",
    "suggested_question": "",
    "active_file_name": "",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def _load_dataset(df: pd.DataFrame, name: str) -> None:
    if df.empty or len(df.columns) == 0:
        raise ValueError("The uploaded file is empty or contains no tabular columns.")
    st.session_state.df = df
    st.session_state.stats = analyze_dataframe(df)
    st.session_state.active_file_name = name
    st.session_state.insights = []
    st.session_state.exec_summary = ""
    st.session_state.history = []


with st.sidebar:
    st.markdown("<h2 style='text-align: center; color: #8B5CF6;'>📊 InsightGen</h2>", unsafe_allow_html=True)
    st.markdown(
        "<p style='text-align: center; color: #94A3B8; font-size: 0.9rem;'>AI-Powered Business Intelligence</p>",
        unsafe_allow_html=True,
    )
    st.markdown("---")

    gemini_key = os.getenv("GEMINI_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")

    providers = []
    if gemini_key:
        providers.append("Gemini")
    if anthropic_key:
        providers.append("Anthropic")

    if not providers:
        providers = ["Gemini", "Anthropic"]
        st.warning("🔑 No API keys detected. Add `GEMINI_API_KEY` or `ANTHROPIC_API_KEY` in `.env` (or Streamlit Secrets).")

    st.session_state.provider = st.selectbox("AI Engine Provider", providers, index=0)
    st.session_state.domain = st.selectbox(
        "Business Domain Focus",
        ["Sales", "HR & Attrition", "Finance", "Supply Chain", "Other"],
    )

    st.markdown("---")
    uploaded_file = st.file_uploader("Upload CSV or Excel dataset", type=["csv", "xlsx"])

    st.markdown(
        "<p style='color:#94A3B8; font-size:0.85rem; margin-bottom:0.2rem;'>Or try the built-in sample dataset:</p>",
        unsafe_allow_html=True,
    )
    if st.button("Load Superstore Sample", use_container_width=True):
        sample_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_data", "superstore.csv")
        if not os.path.exists(sample_path):
            with st.spinner("Generating sample dataset..."):
                generate_superstore_data(sample_path)
        try:
            _load_dataset(pd.read_csv(sample_path), "superstore.csv (Sample)")
            st.success("Loaded Superstore Sales data!")
        except Exception as e:
            st.error(f"Error loading sample dataset: {e}")

    if uploaded_file is not None and st.session_state.active_file_name != uploaded_file.name:
        try:
            with st.spinner("Processing file..."):
                parsed = (
                    pd.read_csv(uploaded_file)
                    if uploaded_file.name.lower().endswith(".csv")
                    else pd.read_excel(uploaded_file)
                )
                _load_dataset(parsed, uploaded_file.name)
                st.success(f"Loaded {uploaded_file.name}!")
        except Exception as e:
            st.error(f"Failed to parse file: {e}")
            st.session_state.df = None
            st.session_state.stats = None
            st.session_state.active_file_name = ""

    st.markdown("---")
    run_btn = st.button(
        "✨ Generate AI Insights",
        type="primary",
        use_container_width=True,
        disabled=st.session_state.df is None,
    )


def _run_insights_generation() -> None:
    with st.spinner(f"AI ({st.session_state.provider}) is analyzing your dataset..."):
        try:
            st.session_state.insights = generate_insights(
                stats=st.session_state.stats,
                domain=st.session_state.domain,
                provider=st.session_state.provider,
            )
        except Exception as e:
            st.error(f"API Error: {e}")


if st.session_state.df is None:
    st.markdown("<div style='text-align: center; margin-top: 8%;'>", unsafe_allow_html=True)
    st.markdown("<h1 class='landing-title'>Welcome to InsightGen</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p class='landing-subtitle'>Upload any CSV or Excel file to auto-generate visual analytics, "
        "5 structured business insights, and natural language Q&amp;A.</p>",
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.info(
            "💡 **Quick Start**: Upload a CSV/Excel file in the sidebar, or click "
            "**'Load Superstore Sample'** to explore right away."
        )
    st.markdown("</div>", unsafe_allow_html=True)
else:
    df = st.session_state.df
    stats = st.session_state.stats

    safe_name = html.escape(st.session_state.active_file_name)
    st.markdown(
        f"### Currently Analyzing: <code style='color:#06B6D4;'>{safe_name}</code>",
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(["📊 Overview & Charts", "💡 AI Insights", "💬 Ask Anything (Q&A)"])

    # --- TAB 1: OVERVIEW ---
    with tab1:
        total_rows = stats["summary"]["total_rows"]
        total_cols = stats["summary"]["total_columns"]
        null_count = sum(stats["null_counts"].values())

        m1, m2, m3 = st.columns(3)
        m1.metric("Row Count", f"{total_rows:,}")
        m2.metric("Column Count", f"{total_cols}")
        m3.metric("Missing Values", f"{null_count:,}")

        st.markdown("#### Data Preview (First 5 Rows)")
        st.dataframe(df.head(5), use_container_width=True)

        with st.expander("📋 Column Types & Missing Values Summary"):
            schema_df = pd.DataFrame(
                {
                    "Column": stats["summary"]["columns"],
                    "Data Type": [stats["summary"]["dtypes"].get(c, "") for c in stats["summary"]["columns"]],
                    "Null Count": [int(stats["null_counts"].get(c, 0)) for c in stats["summary"]["columns"]],
                    "Unique Values": [int(df[c].nunique()) for c in df.columns],
                }
            )
            st.dataframe(schema_df, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("#### Automated Data Visualizations")
        with st.spinner("Generating visualizations..."):
            charts = build_charts(df)

        c1, c2 = st.columns(2)
        labels = [
            "No numeric column detected for distribution chart.",
            "No categorical column detected for breakdown chart.",
            "At least two numeric columns are required for a correlation matrix.",
            "No date column detected for time-series trends.",
        ]
        for idx, (col_slot, fallback_msg) in enumerate([(c1, labels[0]), (c2, labels[1]), (c1, labels[2]), (c2, labels[3])]):
            if charts[idx] is not None:
                col_slot.plotly_chart(charts[idx], use_container_width=True)
            else:
                col_slot.info(fallback_msg)

    # --- TAB 2: AI INSIGHTS ---
    with tab2:
        if run_btn:
            _run_insights_generation()

        if st.session_state.insights:
            head_col, regen_col, sum_col = st.columns([5, 1.3, 1.6])
            head_col.markdown(
                f"### Insights for **{st.session_state.domain}** · "
                f"<span style='color:#94A3B8; font-size:0.95rem;'>via {st.session_state.provider}</span>",
                unsafe_allow_html=True,
            )
            if regen_col.button("🔄 Regenerate", use_container_width=True):
                _run_insights_generation()
                st.rerun()
            if sum_col.button("📝 Exec Summary", use_container_width=True):
                with st.spinner("Writing executive summary..."):
                    try:
                        st.session_state.exec_summary = generate_summary(
                            stats=stats,
                            domain=st.session_state.domain,
                            provider=st.session_state.provider,
                        )
                    except Exception as e:
                        st.error(f"API Error: {e}")

            if st.session_state.exec_summary:
                st.info(st.session_state.exec_summary)

            clipboard_text = ""
            for idx, item in enumerate(st.session_state.insights):
                headline_raw = str(item.get("headline", "Key Observation"))
                explanation_raw = str(item.get("explanation", "No explanation provided."))
                recommendation_raw = str(item.get("recommendation", "No action suggested."))

                clipboard_text += (
                    f"{idx + 1}. {headline_raw}\n"
                    f"   Explanation: {explanation_raw}\n"
                    f"   Action: {recommendation_raw}\n\n"
                )

                st.markdown(
                    f"""
                <div class="insight-card">
                    <div>
                        <span class="insight-number">{idx + 1}</span>
                        <h4 class="insight-headline">{html.escape(headline_raw)}</h4>
                    </div>
                    <p class="insight-explanation">{html.escape(explanation_raw)}</p>
                    <div class="insight-recommendation-box">
                        <div class="recommendation-label">Recommended Action</div>
                        <p class="recommendation-text">{html.escape(recommendation_raw)}</p>
                    </div>
                </div>
                """,
                    unsafe_allow_html=True,
                )

            with st.expander("📋 Copy All Insights"):
                st.code(clipboard_text.strip(), language="markdown")
        else:
            st.markdown("<div style='text-align: center; padding: 3rem;'>", unsafe_allow_html=True)
            st.markdown("### No insights generated yet")
            st.markdown("Click **Generate AI Insights** in the sidebar or below to analyze this dataset.")
            if st.button("⚡ Generate Insights Now", type="primary"):
                _run_insights_generation()
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

    # --- TAB 3: ASK ANYTHING ---
    with tab3:
        st.markdown("### Chat with Your Data Assistant")
        st.markdown("Ask natural-language business questions grounded in the dataset statistics and insights.")

        is_superstore = "superstore.csv" in st.session_state.active_file_name.lower()
        suggestions = (
            [
                "What are the top sales and profit metrics?",
                "How steep are the discounts applied?",
                "Which category appears most often?",
                "Summarize the dataset time range.",
            ]
            if is_superstore
            else [
                "Summarize the key columns.",
                "What are the averages of numeric metrics?",
                "Which categories dominate the dataset?",
                "Are there any missing values to fix?",
            ]
        )

        chip_cols = st.columns(len(suggestions))
        for idx, sugg in enumerate(suggestions):
            if chip_cols[idx].button(sugg, key=f"sugg_{idx}", use_container_width=True):
                st.session_state.suggested_question = sugg

        for msg in st.session_state.history:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        typed_q = st.chat_input("Ask a business question about your data...")
        pending_q = st.session_state.suggested_question
        st.session_state.suggested_question = ""
        question = pending_q or typed_q

        if question:
            with st.chat_message("user"):
                st.write(question)
            st.session_state.history.append({"role": "user", "content": question})

            with st.spinner("Assistant is analyzing..."):
                try:
                    answer = answer_question(
                        question=question,
                        stats=stats,
                        current_insights=st.session_state.insights,
                        history=st.session_state.history[:-1],
                        provider=st.session_state.provider,
                    )
                    with st.chat_message("assistant"):
                        st.write(answer)
                    st.session_state.history.append({"role": "assistant", "content": answer})
                    st.rerun()
                except Exception as e:
                    st.error(f"Error answering question: {e}")

        if st.session_state.history:
            st.markdown("---")
            if st.button("🧹 Clear Chat History"):
                st.session_state.history = []
                st.rerun()
