"""Phase 5 UI (presentation only): Streamlit, clean dark theme.

Chat surface: centered content, narrow dark sidebar, Groww branding,
popular question cards, labeled chat messages, and an aligned wide input.
"""

from pathlib import Path
from base64 import b64encode

import streamlit as st

from src.loading.corpus import ALLOWLIST
from src.retrieval.service import answer_question

_UI_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _UI_DIR.parent.parent
GROWW_LOGO_PATH = str(PROJECT_ROOT / "groww logo.png")
GROWW_LOGO_DATA_URI = (
    "data:image/png;base64,"
    + b64encode(Path(GROWW_LOGO_PATH).read_bytes()).decode("ascii")
)
GROWWBOT_IMG_PATH = str(PROJECT_ROOT / "growwBot.png")
GROWWBOT_IMG_DATA_URI = (
    "data:image/png;base64,"
    + b64encode(Path(GROWWBOT_IMG_PATH).read_bytes()).decode("ascii")
)

APP_TITLE = "Mutual Fund FAQ"
APP_SUBTITLE = (
    "Get concise, fact-based answers about HDFC Mutual Fund schemes "
    "using official public sources."
)
FACTS_ONLY_NOTE = "Facts only · No investment advice"

ANSWER_TOPICS = (
    "Expense Ratio",
    "Exit Load",
    "Minimum SIP",
    "Lock-in",
    "Riskometer",
    "Benchmark",
    "Statements",
)

EXAMPLE_QUESTIONS = [
    "What is the expense ratio of HDFC Large Cap Fund?",
    "What is the lock-in period for HDFC ELSS?",
    "What is the minimum SIP for HDFC Small Cap Fund?",
]

DEFAULT_SCHEME_LABEL = "HDFC Mutual Fund schemes"

TOPIC_QUESTION_TEMPLATES = {
    "Expense Ratio": "What is the expense ratio of {scheme}?",
    "Exit Load": "What is the exit load of {scheme}?",
    "Minimum SIP": "What is the minimum SIP for {scheme}?",
    "Lock-in": "What is the lock-in period for {scheme}?",
    "Riskometer": "What is the riskometer level of {scheme}?",
    "Benchmark": "What is the benchmark for {scheme}?",
    "Statements": "How can I download the statement for {scheme}?",
}

SIDEBAR_SOURCES = {
    "HDFC Mutual Fund": "https://www.hdfcfund.com",
    "SEBI": "https://www.sebi.gov.in",
    "AMFI": "https://www.amfiindia.com",
}

SCHEME_OVERVIEW_TEMPLATE = (
    "Give a concise factual overview of {scheme}, "
    "including only facts available in the retrieved official sources."
)

# Map citation URL -> display source name from corpus metadata (dynamic).
_SOURCE_NAME_BY_URL = {page.source_url.rstrip("/"): page.fund_name for page in ALLOWLIST}


def source_name(citation_url: str) -> str:
    return _SOURCE_NAME_BY_URL.get(citation_url.rstrip("/"), citation_url)


USER_ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="22" height="22">'
    "<defs><linearGradient id=\"user-grad\" x1=\"0%\" y1=\"0%\" x2=\"100%\" y2=\"100%\">"
    '<stop offset="0%" stop-color="#A855F7"/>'
    '<stop offset="100%" stop-color="#EC4899"/>'
    "</linearGradient></defs>"
    '<circle cx="12" cy="12" r="12" fill="url(#user-grad)"/>'
    '<path fill="#FFFFFF" d="M12 11.5c1.62 0 2.93-1.31 2.93-2.93S13.62 5.64 12 5.64'
    "s-2.93 1.31-2.93 2.93S10.38 11.5 12 11.5zm0 1.47c-2.1 0-6.3 1.05-6.3 3.15V18"
    "h12.6v-1.88c0-2.1-4.2-3.15-6.3-3.15z\"/>"
    "</svg>"
)

st.set_page_config(page_title="Mutual Fund FAQ", layout="wide")

st.markdown(
    """
    <style>
      :root {
        --bg: #1B1C20;
        --bg-sidebar: #141518;
        --bg-card: #232429;
        --bg-input: #202124;
        --text-primary: #F7F7F8;
        --text-secondary: #BBBDC4;
        --text-muted: #8B8D96;
        --border: #34353C;
        --accent-a: #EC4899;
        --accent-b: #A855F7;
      }

      .stApp { background-color: var(--bg); color: var(--text-primary); font-size: 1rem; }
      [data-testid="stHeader"] { background: transparent; }
      html, body, .stApp {
        font-family: "Segoe UI", -apple-system, BlinkMacSystemFont,
                     "Helvetica Neue", Arial, sans-serif;
        -webkit-font-smoothing: antialiased;
      }
      h1, h2, h3 { color: var(--text-primary); letter-spacing: -0.01em; }
      p, li { color: var(--text-secondary); }
      a { color: var(--accent-b); }
      hr { border-color: var(--border); }
      footer { background: transparent !important; color: var(--text-muted); }
      footer p { color: var(--text-muted) !important; }
      [data-testid="stWidgetLabel"] p { color: var(--text-secondary); }

      /* ---- Layout: balanced centered column ---- */
      main .block-container {
        max-width: 860px !important;
        margin: 0 auto !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
        padding-top: 0.6rem !important;
        padding-bottom: 2rem !important;
      }
      [data-testid="stBottomBlockContainer"] {
        max-width: 860px !important;
        margin: 0 auto !important;
        padding-left: 1.5rem !important;
        padding-right: 1.5rem !important;
        padding-top: 0.55rem !important;
        padding-bottom: 0.8rem !important;
      }
      [data-testid="stBottomBlockContainer"]::before { display: none !important; }

      /* ---- Sidebar: dark, slightly darker than main ---- */
      [data-testid="stSidebar"] {
        flex-basis: 232px !important;
        width: 232px !important;
        min-width: 232px !important;
        max-width: 232px !important;
        background-color: var(--bg-sidebar);
        border-right: 1px solid var(--border);
        padding-top: 1.4rem;
      }
      [data-testid="stSidebar"] [data-testid="stImage"],
      [data-testid="stSidebar"] [data-testid="stImageContainer"] {
        display: flex !important;
        justify-content: flex-start !important;
        margin-bottom: 1rem !important;
      }
      [data-testid="stSidebar"] [data-testid="stImage"] img,
      [data-testid="stSidebar"] [data-testid="stImageContainer"] img {
        display: block !important;
      }
      [data-testid="stSidebar"] h2 {
        font-size: 0.95rem;
        font-weight: 700;
        color: var(--text-primary);
        margin: 1.2rem 0 0.4rem;
        letter-spacing: 0.02em;
      }
      [data-testid="stSidebar"] ul { margin-top: 0.1rem; }
      [data-testid="stSidebar"] li, [data-testid="stSidebar"] p {
        font-size: 0.92rem;
        color: var(--text-secondary);
        line-height: 1.55;
      }
      [data-testid="stSidebar"] strong { color: var(--text-primary); font-weight: 600; }
      [data-testid="stSidebar"] caption,
      [data-testid="stSidebar"] .stCaption,
      [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: var(--text-muted);
        font-size: 0.85rem;
      }
      [data-testid="stSidebar"] hr { border-color: var(--border); margin: 1rem 0; }

      /* ---- Sidebar: scheme menu buttons ---- */
      [data-testid="stSidebar"] [data-testid="stButton"] button {
        background: var(--bg-card);
        color: var(--text-primary);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 0.45rem 0.7rem;
        font-size: 0.9rem;
        font-weight: 500;
        min-height: 0 !important;
        height: auto !important;
        width: 100% !important;
        box-shadow: none;
        justify-content: flex-start;
        text-align: left;
        white-space: normal;
        line-height: 1.45;
        transition: border-color 0.15s, color 0.15s, background 0.15s;
      }
      [data-testid="stSidebar"] [data-testid="stButton"] button:hover,
      [data-testid="stSidebar"] [data-testid="stButton"] button:focus {
        border-color: var(--accent-b);
        color: var(--text-primary);
        background: var(--bg-input);
        box-shadow: none;
      }
      [data-testid="stSidebar"] [data-testid="stButton"] button p,
      [data-testid="stSidebar"] [data-testid="stButton"] button span,
      [data-testid="stSidebar"] [data-testid="stButton"] button div {
        font-size: 0.9rem;
        margin: 0;
        color: inherit;
      }

      /* ---- Sidebar: source links ---- */
      [data-testid="stSidebar"] .source-link {
        display: block;
        color: var(--text-secondary);
        font-size: 0.92rem;
        text-decoration: none;
        margin: 0.3rem 0 0.3rem 0.15rem;
        line-height: 1.5;
      }
      [data-testid="stSidebar"] .source-link:hover {
        color: var(--accent-b);
        text-decoration: underline;
      }

      /* ---- Landing hero: compact, centered ---- */
      .landing-hero {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: flex-start;
        padding: 0.1rem 1rem 0;
        text-align: center;
      }
      .hero-logo {
        display: block;
        width: 220px;
        height: auto;
        max-width: 100%;
        margin: 0 auto 0.45rem;
      }
      .landing-hero h1 {
        font-size: 2.75rem;
        font-weight: 800;
        margin: 0 0 0.4rem;
        letter-spacing: -0.025em;
        line-height: 1.12;
        color: var(--text-primary);
      }
      .landing-hero .subtitle {
        color: var(--text-secondary);
        font-size: 1.125rem;
        font-weight: 400;
        margin: 0 0 0.3rem;
        max-width: 620px;
        line-height: 1.5;
      }
      .landing-hero .facts-note {
        color: var(--text-secondary);
        font-weight: 500;
        font-size: 0.95rem;
        margin: 0 0 0.55rem;
        opacity: 0.9;
      }

      /* ---- Landing composition: input pinned under hero, clean spacer ---- */
      .landing-spacer { height: 0; }
      .landing-marker { display: none; }
      [data-testid="main"]:has(.landing-marker) .landing-spacer,
      [data-testid="stMain"]:has(.landing-marker) .landing-spacer,
      section.main:has(.landing-marker) .landing-spacer {
        height: 108px !important;
      }
      [data-testid="main"]:has(.landing-marker) ~ [data-testid="stBottomBlockContainer"],
      [data-testid="stMain"]:has(.landing-marker) ~ [data-testid="stBottomBlockContainer"],
      section.main:has(.landing-marker) ~ [data-testid="stBottomBlockContainer"] {
        position: fixed !important;
        top: 258px !important;
        bottom: auto !important;
        padding-top: 0.25rem !important;
        padding-bottom: 0.25rem !important;
      }
      [data-testid="main"]:has(.landing-marker) ~ [data-testid="stBottomBlockContainer"] .block-container,
      [data-testid="stMain"]:has(.landing-marker) ~ [data-testid="stBottomBlockContainer"] .block-container,
      section.main:has(.landing-marker) ~ [data-testid="stBottomBlockContainer"] .block-container {
        max-width: 720px !important;
        margin: 0 auto !important;
        padding: 0 1rem !important;
      }

      /* ---- Topic pills: label + pills in one clean flex row ---- */
      [data-testid="stVerticalBlock"].st-key-topic_pills {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: wrap !important;
        align-content: center !important;
        align-items: center !important;
        justify-content: center !important;
        column-gap: 0.5rem !important;
        row-gap: 0.5rem !important;
        max-width: 100% !important;
        width: 100% !important;
        margin: 0 auto !important;
        padding: 0 !important;
      }
      [data-testid="stVerticalBlock"].st-key-topic_pills > [data-testid="stElementContainer"] {
        flex: 0 0 auto !important;
        width: auto !important;
        min-width: 0 !important;
        max-width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
      }
      [data-testid="stVerticalBlock"].st-key-topic_pills [data-testid="stMarkdownContainer"] {
        width: auto !important;
        min-width: 0 !important;
      }
      [data-testid="stVerticalBlock"].st-key-topic_pills .topic-label {
        display: inline-block;
        color: var(--text-secondary);
        font-size: 1rem;
        font-weight: 500;
        margin: 0;
        white-space: nowrap;
        line-height: 1.4;
      }
      [data-testid="stVerticalBlock"].st-key-topic_pills [data-testid="stButton"] {
        flex: 0 0 auto !important;
        width: auto !important;
      }
      [data-testid="stVerticalBlock"].st-key-topic_pills [data-testid="stButton"] button {
        background: var(--bg-card);
        color: var(--text-primary);
        border: 1px solid var(--border);
        border-radius: 999px;
        padding: 0.4rem 0.75rem;
        font-size: 0.9rem;
        font-weight: 500;
        min-height: 0 !important;
        height: auto !important;
        width: auto !important;
        box-shadow: none;
        display: inline-flex !important;
        align-items: center !important;
        white-space: nowrap;
        line-height: 1.4;
        transition: border-color 0.15s, color 0.15s, background 0.15s;
      }
      [data-testid="stVerticalBlock"].st-key-topic_pills [data-testid="stButton"] button:hover,
      [data-testid="stVerticalBlock"].st-key-topic_pills [data-testid="stButton"] button:focus {
        border-color: var(--accent-b);
        color: var(--text-primary);
        background: var(--bg-input);
        box-shadow: none;
      }
      [data-testid="stVerticalBlock"].st-key-topic_pills [data-testid="stButton"] button p,
      [data-testid="stVerticalBlock"].st-key-topic_pills [data-testid="stButton"] button span,
      [data-testid="stVerticalBlock"].st-key-topic_pills [data-testid="stButton"] button div {
        white-space: nowrap;
        overflow: visible;
        word-break: normal;
        font-size: 0.9rem;
        margin: 0;
      }

      /* ---- Example question cards: three equal dark cards ---- */
      .example-label {
        text-align: center;
        font-size: 0.95rem;
        font-weight: 500;
        color: var(--text-muted);
        margin: 1.3rem auto 0.65rem;
      }
      [data-testid="stVerticalBlock"].st-key-example_cards { width: 100%; }
      [data-testid="stVerticalBlock"].st-key-example_cards [data-testid="stColumns"] {
        max-width: 840px !important;
        margin: 0 auto !important;
        gap: 0.9rem !important;
      }
      [data-testid="stVerticalBlock"].st-key-example_cards [data-testid="stColumn"] {
        display: flex !important;
        align-items: stretch !important;
        flex: 1;
      }
      [data-testid="stVerticalBlock"].st-key-example_cards [data-testid="stColumn"] > div {
        display: flex !important;
        width: 100% !important;
      }
      [data-testid="stVerticalBlock"].st-key-example_cards [data-testid="stButton"] button {
        width: 100% !important;
        height: 100% !important;
        min-height: 88px;
        background: var(--bg-card);
        color: var(--text-primary);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 1rem 1.1rem;
        text-align: center;
        align-items: center;
        justify-content: center;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.28);
        transition: border-color 0.15s, box-shadow 0.15s, background 0.15s;
        line-height: 1.5;
        display: flex !important;
        white-space: normal;
        font-size: 1rem;
      }
      [data-testid="stVerticalBlock"].st-key-example_cards [data-testid="stButton"] button:hover,
      [data-testid="stVerticalBlock"].st-key-example_cards [data-testid="stButton"] button:focus {
        background: var(--bg-input);
        border-color: var(--accent-b);
        box-shadow: 0 0 0 3px rgba(168, 85, 247, 0.18), 0 2px 8px rgba(0, 0, 0, 0.28);
      }
      [data-testid="stVerticalBlock"].st-key-example_cards [data-testid="stButton"] button p,
      [data-testid="stVerticalBlock"].st-key-example_cards [data-testid="stButton"] button span,
      [data-testid="stVerticalBlock"].st-key-example_cards [data-testid="stButton"] button div {
        white-space: normal;
        overflow-wrap: anywhere;
        word-break: break-word;
        font-size: 1rem;
        margin: 0;
      }

      /* ---- Chat messages: clearly labeled rows ---- */
      .context-chip {
        display: flex;
        align-items: center;
        justify-content: center;
        flex-wrap: wrap;
        gap: 0.35rem;
        margin: 0.9rem auto 0.2rem;
        width: fit-content;
        max-width: 94%;
        background: var(--bg-card);
        border: 1px solid rgba(168, 85, 247, 0.55);
        border-radius: 999px;
        padding: 0.5rem 1.15rem;
        color: var(--text-primary);
        font-size: 0.95rem;
        box-shadow: 0 2px 8px rgba(168, 85, 247, 0.18);
        white-space: normal;
        overflow-wrap: anywhere;
        text-align: center;
      }
      .context-chip .context-prefix {
        color: var(--text-muted);
        font-weight: 500;
      }
      .context-chip b {
        color: var(--text-primary);
        font-weight: 600;
      }
      .chat-row {
        display: flex;
        align-items: flex-start;
        gap: 0.75rem;
        margin: 1.05rem 0;
        width: 100%;
      }
      .chat-avatar {
        width: 38px; height: 38px; flex-shrink: 0;
        border-radius: 50%;
        display: flex; align-items: center; justify-content: center;
        overflow: hidden;
      }
      .user-avatar {
        background: #34363E;
        border: 1px solid var(--border);
      }
      .user-avatar svg { width: 38px; height: 38px; display: block; }
      .groww-avatar { background: transparent; }
      .groww-avatar img {
        width: 44px;
        height: 44px;
        object-fit: cover;
        border-radius: 50%;
        display: block;
        border: 1px solid var(--border);
      }
      .chat-main { flex: 1; min-width: 0; }
      .chat-name {
        font-size: 0.9rem;
        font-weight: 600;
        color: var(--text-secondary);
        margin-bottom: 0.3rem;
        letter-spacing: 0.01em;
      }
      .user-row { flex-direction: row-reverse; }
      .user-row .chat-main { text-align: right; }
      .user-bubble {
        display: inline-block;
        max-width: min(560px, 88%);
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 16px 16px 4px 16px;
        padding: 0.7rem 1rem;
        color: var(--text-primary);
        font-size: 1.05rem;
        line-height: 1.55;
        text-align: left;
        white-space: normal;
        overflow-wrap: anywhere;
        word-break: break-word;
      }

      /* ---- Answer card (assistant) with purple accent ---- */
      .answer-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-left: 4px solid var(--accent-b);
        border-radius: 14px;
        padding: 1rem 1.15rem;
        margin: 0;
        color: var(--text-primary);
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.28);
        white-space: normal; overflow-wrap: anywhere;
        word-break: break-word;
      }
      .answer-text { line-height: 1.65; font-size: 1.05rem; color: var(--text-primary); }
      .answer-text .answer-label { font-weight: 700; color: var(--accent-b); }
      .answer-text .stream-cursor {
        display: inline-block; width: 0.5em; height: 1em; margin-left: 2px;
        vertical-align: -0.15em; background: var(--accent-b);
        animation: stream-blink 0.9s steps(2, start) infinite;
      }
      @keyframes stream-blink { to { visibility: hidden; } }
      .answer-text.status { color: var(--text-secondary); font-style: italic; }
      .answer-meta { border-top: 1px solid var(--border); margin-top: 0.75rem; padding-top: 0.6rem; }
      .source-line { color: var(--text-secondary); font-size: 0.875rem; margin-top: 0.3rem; line-height: 1.5; }
      .source-line .label { color: var(--accent-b); font-weight: 600; }
      .updated { color: var(--text-muted); font-size: 0.85rem; margin-top: 0.45rem; }
      .citation { color: #E879F9; font-weight: 600; display: inline-block;
                  max-width: 100%; text-decoration: none; }
      .citation:hover { color: #F5A6FB; text-decoration: underline; }

      /* ---- Refusal / clarification ---- */
      .refusal {
        background: rgba(236, 72, 153, 0.09);
        border: 1px solid rgba(236, 72, 153, 0.32);
        border-left: 4px solid var(--accent-a);
        border-radius: 14px;
        padding: 1rem 1.15rem;
        color: #FBB4D4;
        white-space: normal; overflow-wrap: anywhere;
        word-break: break-word; line-height: 1.65;
      }
      .refusal + .citation { margin-top: 0.6rem; display: inline-block; }
      .clarify {
        background: rgba(246, 190, 90, 0.08);
        border: 1px solid rgba(246, 190, 90, 0.30);
        border-left: 4px solid #F6BE5A;
        border-radius: 14px;
        padding: 1rem 1.15rem;
        color: #FFD98E;
        white-space: normal; overflow-wrap: anywhere;
        word-break: break-word; line-height: 1.65;
      }

      /* ---- Chat input: large dark pill + circular send button ---- */
      [data-testid="stChatInput"] {
        background: transparent;
        border: none;
        box-shadow: none;
        max-width: 760px;
        margin: 0 auto;
      }
      [data-testid="stChatInput"] > div {
        background-color: var(--bg-input);
        border: 1px solid var(--border);
        border-radius: 999px;
        box-shadow: 0 2px 14px rgba(0, 0, 0, 0.38);
        min-height: 66px;
      }
      [data-testid="stChatInput"] > div::before,
      [data-testid="stChatInput"] > div::after {
        display: none;
      }
      [data-testid="stChatInput"] > div:focus-within {
        border-color: var(--accent-b);
        box-shadow: 0 0 0 3px rgba(168, 85, 247, 0.25), 0 2px 14px rgba(0, 0, 0, 0.38);
      }
      [data-testid="stChatInput"] textarea,
      [data-testid="stChatInput"] [contenteditable="true"] {
        background-color: transparent;
        color: var(--text-primary) !important;
        font-size: 1.05rem;
      }
      [data-testid="stChatInput"] textarea::placeholder {
        color: var(--text-muted) !important;
        opacity: 1;
      }
      [data-testid="stChatInputSubmitButton"] {
        background: linear-gradient(135deg, var(--accent-b), var(--accent-a)) !important;
        border: none !important;
        border-radius: 50% !important;
        width: 44px !important;
        height: 44px !important;
        margin-right: 8px !important;
        color: #FFFFFF !important;
        box-shadow: 0 2px 10px rgba(236, 72, 153, 0.4) !important;
      }
      [data-testid="stChatInputSubmitButton"] svg {
        fill: #FFFFFF !important;
        color: #FFFFFF !important;
      }
      [data-testid="stChatInputSubmitButton"]::before,
      [data-testid="stChatInputSubmitButton"]::after {
        display: none;
      }
      [data-testid="stChatInputSubmitButton"]:hover {
        box-shadow: 0 0 0 3px rgba(236, 72, 153, 0.3), 0 2px 10px rgba(236, 72, 153, 0.45) !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.image(GROWW_LOGO_PATH, width=100)
    st.markdown("## HDFC Schemes")
    for idx, page in enumerate(ALLOWLIST):
        is_selected = page.fund_name == st.session_state.get("selected_scheme")
        label = ("✓ " if is_selected else "") + page.fund_name
        if st.button(label, key=f"scheme_btn_{idx}", use_container_width=True):
            st.session_state.selected_scheme = page.fund_name
            st.session_state.pending_overview = page.fund_name
    selected_scheme = st.session_state.get("selected_scheme")
    if selected_scheme:
        sel_idx = next(
            (i for i, p in enumerate(ALLOWLIST) if p.fund_name == selected_scheme),
            None,
        )
        if sel_idx is not None:
            st.markdown(
                f'<style>'
                f'[data-testid="stSidebar"] [data-testid="stElementContainer"]'
                f'.st-key-scheme_btn_{sel_idx} [data-testid="stButton"] button, '
                f'[data-testid="stSidebar"] [data-testid="stElementContainer"]'
                f'.st-key-scheme_btn_{sel_idx} [data-testid="stButton"] button:hover, '
                f'[data-testid="stSidebar"] [data-testid="stElementContainer"]'
                f'.st-key-scheme_btn_{sel_idx} [data-testid="stButton"] button:focus {{ '
                f"background: #17185C !important; border-color: #3B82F6 !important; "
                f"color: #FFFFFF !important; }}"
                f"</style>",
                unsafe_allow_html=True,
            )
    if selected_scheme:
        st.caption(f"Selected: {selected_scheme}")
    else:
        st.caption("No scheme selected — answering generally.")
    st.markdown("## Sources")
    for label, url in SIDEBAR_SOURCES.items():
        st.markdown(
            f'<a class="source-link" href="{url}" target="_blank">{label} ↗</a>',
            unsafe_allow_html=True,
        )
    st.divider()
    st.markdown(f"**{FACTS_ONLY_NOTE}**")
    st.caption("Answers cite exactly one official source and are limited to 3 sentences.")
    st.caption("No return math, no advice, no stored chat history.")

st.markdown(
    f'<div class="landing-hero">'
    f'<img class="hero-logo" src="{GROWW_LOGO_DATA_URI}" alt="Groww" />'
    f"<h1>{APP_TITLE}</h1>"
    f'<p class="subtitle">{APP_SUBTITLE}</p>'
    f'<p class="facts-note">{FACTS_ONLY_NOTE}</p></div>',
    unsafe_allow_html=True,
)

st.markdown('<div class="landing-spacer"></div>', unsafe_allow_html=True)


def _answer_content(result: dict) -> str:
    if result.get("gate"):
        html = f'<div class="refusal">{result["message"]}</div>'
        edu = result.get("educational_url")
        if edu:
            html += (
                f'<a class="citation" href="{edu}" target="_blank">'
                f"Read the facts-only page</a>"
            )
        return html

    if result.get("clarification"):
        return f'<div class="clarify">{result["message"]}</div>'

    answer = result.get("answer")
    if answer is None:
        return f'<div class="clarify">{result["message"]}</div>'

    citation = answer["citation"]
    name = source_name(citation)
    return (
        f'<div class="answer-card">'
        f'<div class="answer-text"><span class="answer-label">Answer: </span>'
        f'{answer["text"]}</div>'
        f'<div class="answer-meta">'
        f'<div class="source-line"><span class="label">Source: </span>{name}</div>'
        f'<div class="source-line">'
        f'<a class="citation" href="{citation}" target="_blank">'
        f"View official source ↗</a></div>"
        f'<div class="updated">Last updated from sources: '
        f'{answer["last_updated"]}</div>'
        f"</div></div>"
    )


def _user_message_html(text: str) -> str:
    return (
        '<div class="chat-row user-row">'
        f'<div class="chat-avatar user-avatar">{USER_ICON}</div>'
        '<div class="chat-main">'
        '<div class="chat-name">You</div>'
        f'<div class="user-bubble">{text}</div>'
        "</div></div>"
    )


def _assistant_row_html(content_html: str) -> str:
    return (
        '<div class="chat-row assistant-row">'
        f'<div class="chat-avatar groww-avatar">'
        f'<img src="{GROWWBOT_IMG_DATA_URI}" alt="Growwbot" /></div>'
        '<div class="chat-main">'
        '<div class="chat-name">Growwbot</div>'
        f"{content_html}"
        "</div></div>"
    )


def _assistant_message_html(result: dict, uid: str) -> str:
    return _assistant_row_html(_answer_content(result))


def _assistant_status_html(text: str) -> str:
    return _assistant_row_html(
        f'<div class="answer-card"><div class="answer-text status">{text}'
        '<span class="stream-cursor"></span></div></div>'
    )


def _assistant_streaming_html(partial_text: str) -> str:
    return _assistant_row_html(
        '<div class="answer-card">'
        f'<div class="answer-text"><span class="answer-label">Answer: </span>'
        f'{partial_text}<span class="stream-cursor"></span></div></div>'
    )


def submit(question: str) -> None:
    """Record the question and rerun; the answer streams in below the history."""
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.pending_question = question
    st.rerun()


def stream_answer(question: str) -> None:
    """Retrieve, then stream Mistral's answer token by token into one placeholder."""
    slot = st.empty()
    slot.markdown(_assistant_status_html("Searching official sources"), unsafe_allow_html=True)
    pieces: list[str] = []

    def on_token(piece: str) -> None:
        pieces.append(piece)
        slot.markdown(_assistant_streaming_html("".join(pieces)), unsafe_allow_html=True)

    result = answer_question(question, on_token=on_token)
    st.session_state.messages.append({"role": "assistant", "content": result})
    uid = str(len(st.session_state.messages) - 1)
    slot.markdown(_assistant_message_html(result, uid), unsafe_allow_html=True)


def _topic_question(topic: str) -> str:
    scheme = st.session_state.get("selected_scheme") or DEFAULT_SCHEME_LABEL
    return TOPIC_QUESTION_TEMPLATES[topic].format(scheme=scheme)


def _context_chip_html(scheme: str) -> str:
    return (
        '<div class="context-chip">'
        '<span class="context-prefix">Selected scheme:</span>'
        f"<b>{scheme}</b></div>"
    )


if "messages" not in st.session_state:
    st.session_state.messages = []

pending = st.session_state.pop("pending_overview", None)
if pending:
    submit(SCHEME_OVERVIEW_TEMPLATE.format(scheme=pending))

with st.container(key="topic_pills"):
    st.markdown(
        '<div class="topic-label">I can answer about:</div>',
        unsafe_allow_html=True,
    )
    for topic in ANSWER_TOPICS:
        if st.button(
            topic,
            key="topic_pill_" + topic.replace(" ", "_"),
            use_container_width=False,
        ):
            submit(_topic_question(topic))

if st.session_state.get("selected_scheme"):
    st.markdown(
        _context_chip_html(st.session_state.selected_scheme),
        unsafe_allow_html=True,
    )

if not st.session_state.messages:
    st.markdown(
        '<div class="example-label">Try one of these</div>',
        unsafe_allow_html=True,
    )
    with st.container(key="example_cards"):
        cols = st.columns(3)
        for col, question in zip(cols, EXAMPLE_QUESTIONS):
            if col.button(question, use_container_width=True):
                submit(question)
    st.markdown('<div class="landing-marker"></div>', unsafe_allow_html=True)

prompt = st.chat_input("Ask a factual question about an HDFC scheme...")
if prompt:
    submit(prompt)

for idx, message in enumerate(st.session_state.messages):
    if message["role"] == "user":
        st.markdown(_user_message_html(message["content"]), unsafe_allow_html=True)
    else:
        st.markdown(_assistant_message_html(message["content"], str(idx)), unsafe_allow_html=True)

pending_question = st.session_state.pop("pending_question", None)
if pending_question:
    stream_answer(pending_question)
