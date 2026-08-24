"""
YOUR CODE BUDDY — a baseline integrity test for source code.
Paste code -> the machine reads it, flags anomalies, and issues a verdict.
"""

import os
import re
import json
import time
import random
from datetime import datetime

import streamlit as st
import plotly.graph_objects as go
from groq import Groq
from dotenv import load_dotenv

load_dotenv(override=True)  # force .env values to win over stale Windows system env vars

# ----------------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Your Code Buddy",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

MODEL = "openai/gpt-oss-120b"  # llama-3.3-70b-versatile was deprecated by Groq (June 2026)

LANGUAGES = [
    "Auto-detect", "Python", "JavaScript", "TypeScript", "Java", "C++", "C",
    "C#", "Go", "Rust", "SQL", "HTML/CSS", "PHP", "Kotlin", "Swift", "Other",
]

# Anomaly classes — amber machine / cyan signage / blood-red alarm
SEVERITY_META = {
    "critical": {"color": "#ff2b4e", "glow": "rgba(255,43,78,0.55)",  "label": "REPLICANT FLAG",   "icon": "◈"},
    "warning":  {"color": "#ffb000", "glow": "rgba(255,176,0,0.5)",   "label": "BASELINE DEVIATION","icon": "◆"},
    "info":     {"color": "#21e6c1", "glow": "rgba(33,230,193,0.45)", "label": "MINOR REFLEX",      "icon": "◇"},
}

VK_SCAN_LINES = [
    "Calibrating baseline questionnaire...",
    "Cross-referencing capillary dilation...",
    "Measuring involuntary syntax response...",
    "Probing for empathic error handling...",
    "Reticulating control-flow splines...",
    "Awaiting reflex arc... recorded.",
]

# ----------------------------------------------------------------------------
# STYLE — Cybernetic Blade Runner / Voight-Kampff terminal aesthetic
# Rewritten to be GPU-light: no backdrop-filter, no mix-blend-mode, no
# layout-triggering animations (everything animates via transform/opacity only).
# ----------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Share+Tech+Mono&family=JetBrains+Mono:wght@400;500;600&display=swap');

html, body, [class*="css"]  { font-family: 'Share Tech Mono', monospace; }

.stApp {
    background:
        radial-gradient(circle at 15% 8%, rgba(255,176,0,0.09), transparent 40%),
        radial-gradient(circle at 88% 18%, rgba(33,230,193,0.07), transparent 38%),
        repeating-linear-gradient(
            0deg,
            rgba(255,255,255,0.012) 0px,
            rgba(255,255,255,0.012) 1px,
            transparent 1px,
            transparent 3px
        ),
        #07080c;
}

/* ---------- Hero ---------- */
.hero {
    text-align: center;
    padding: 1.8rem 1rem 1.1rem 1rem;
    border-bottom: 1px solid rgba(255,176,0,0.22);
    margin-bottom: 1.2rem;
    position: relative;
    overflow: hidden;
}
.hero::after {
    content: "";
    position: absolute;
    left: -30%; right: -30%; bottom: -1px;
    height: 2px;
    background: linear-gradient(90deg, transparent, #ffb000, #21e6c1, transparent);
    animation: sweep 3.2s ease-in-out infinite;
    will-change: transform;
}
@keyframes sweep {
    0%   { transform: translateX(-40%); opacity: 0.4; }
    50%  { transform: translateX(40%);  opacity: 1;   }
    100% { transform: translateX(-40%); opacity: 0.4; }
}
.hero h1 {
    font-family: 'Bebas Neue', sans-serif;
    font-weight: 400;
    font-size: 3.4rem;
    letter-spacing: 10px;
    color: #ffb000;
    text-shadow: 0 0 18px rgba(255,176,0,0.5);
    margin-bottom: 0.1rem;
}
.hero .eye { font-size: 1.1rem; letter-spacing: 2px; }
.hero p {
    color: #21e6c1;
    font-size: 0.82rem;
    letter-spacing: 4px;
    text-transform: uppercase;
    opacity: 0.85;
}

/* ---------- Panel ---------- */
.glass {
    background: linear-gradient(165deg, rgba(19,20,26,0.95), rgba(9,10,14,0.97));
    border: 1px solid rgba(255,176,0,0.22);
    border-radius: 8px;
    padding: 1.3rem 1.4rem;
    box-shadow: 0 4px 18px rgba(0,0,0,0.45);
    margin-bottom: 1rem;
    transition: border-color 0.2s ease;
}
.glass:hover { border-color: rgba(255,176,0,0.4); }

.section-label {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 1.08rem;
    letter-spacing: 4px;
    color: #ffb000;
    text-transform: uppercase;
    margin-bottom: 0.7rem;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid rgba(255,176,0,0.15);
    display: flex;
    align-items: center;
    gap: 8px;
}
.section-label::before {
    content: "◉";
    color: #ff2b4e;
    font-size: 0.68rem;
    animation: blink 1.6s ease-in-out infinite;
    will-change: opacity;
}
@keyframes blink { 0%,100% { opacity: 1; } 50% { opacity: 0.2; } }

/* ---------- Iris scan (signature element) ---------- */
.iris-wrap {
    position: relative;
    border-radius: 8px;
    border: 1px solid rgba(255,176,0,0.3);
    padding: 1.6rem;
    text-align: center;
    background: radial-gradient(circle at 50% 40%, rgba(255,176,0,0.06), transparent 60%);
}
.iris {
    width: 90px; height: 90px;
    margin: 0 auto 0.9rem auto;
    border-radius: 50%;
    position: relative;
    background: radial-gradient(circle, #ffb000 0%, #7a4b00 45%, #1a1200 70%, transparent 72%);
    box-shadow: 0 0 22px rgba(255,176,0,0.55);
    animation: pulse 1.4s ease-in-out infinite;
    will-change: transform;
}
.iris::before {
    content: "";
    position: absolute;
    top: 50%; left: 50%;
    width: 26px; height: 26px;
    background: #07080c;
    border-radius: 50%;
    transform: translate(-50%, -50%) scale(1);
    animation: dilate 1.4s ease-in-out infinite;
    will-change: transform;
}
.iris::after {
    content: "";
    position: absolute;
    inset: -14px;
    border-radius: 50%;
    border: 1px solid rgba(33,230,193,0.5);
    animation: ring 1.8s linear infinite;
    will-change: transform, opacity;
}
@keyframes pulse  { 0%,100% { transform: scale(1); } 50% { transform: scale(1.06); } }
@keyframes dilate { 0%,100% { transform: translate(-50%,-50%) scale(1); } 50% { transform: translate(-50%,-50%) scale(0.55); } }
@keyframes ring   { 0% { transform: scale(0.9); opacity: 0.9; } 100% { transform: scale(1.5); opacity: 0; } }

.vk-line {
    font-family: 'Share Tech Mono', monospace;
    color: #21e6c1;
    font-size: 0.85rem;
    letter-spacing: 1px;
}

/* ---------- Verdict badge ---------- */
.verdict {
    text-align: center;
    padding: 0.75rem;
    border-radius: 6px;
    font-family: 'Bebas Neue', sans-serif;
    font-size: 1.35rem;
    letter-spacing: 4px;
    margin-bottom: 1rem;
    border: 1px solid currentColor;
    background: linear-gradient(90deg, transparent, currentColor 8%, currentColor 92%, transparent);
    background-size: 100% 1px;
    background-repeat: no-repeat;
    background-position: bottom;
}

/* ---------- Bug / anomaly cards ---------- */
.bug-card {
    border-radius: 6px;
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.7rem;
    background: rgba(18,16,12,0.75);
    border-left: 4px solid var(--sev-color, #ffb000);
    border-top: 1px solid rgba(255,255,255,0.04);
    box-shadow: 0 0 14px var(--sev-glow, transparent);
    transition: transform 0.15s ease;
}
.bug-card:hover { transform: translateX(3px); }
.bug-title {
    font-weight: 700;
    font-size: 0.95rem;
    color: #f3e9d2;
    font-family: 'Share Tech Mono', monospace;
}
.bug-meta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    color: #b8ad91;
    letter-spacing: 1px;
    margin-bottom: 0.3rem;
}

/* ---------- Diff blocks ---------- */
.diff-before, .diff-after {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    padding: 0.6rem 0.8rem;
    border-radius: 6px;
    white-space: pre-wrap;
    margin-top: 0.4rem;
}
.diff-before { background: rgba(255,43,78,0.08); border: 1px solid rgba(255,43,78,0.3); color: #ffb3c1; }
.diff-after  { background: rgba(33,230,193,0.07); border: 1px solid rgba(33,230,193,0.3); color: #b6ffe8; }

/* ---------- Buttons ---------- */
.stButton>button {
    font-family: 'Bebas Neue', sans-serif;
    letter-spacing: 3px;
    font-size: 1rem;
    background: linear-gradient(90deg, #ffb000, #ff7a00);
    color: #14100a;
    border: none;
    border-radius: 4px;
    font-weight: 700;
    padding: 0.6rem 1.4rem;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.stButton>button:hover {
    box-shadow: 0 0 18px rgba(255,176,0,0.55);
    transform: translateY(-1px);
}
.stButton>button:active { transform: translateY(0); }

.badge {
    display:inline-block; padding: 2px 10px; border-radius: 3px;
    font-size: 0.7rem; font-weight: 700; letter-spacing: 1px;
    font-family: 'JetBrains Mono', monospace;
}

/* ---------- Inputs ---------- */
.stTextArea textarea, .stTextInput input {
    background: rgba(12,13,18,0.9) !important;
    border: 1px solid rgba(255,176,0,0.25) !important;
    color: #f3e9d2 !important;
    font-family: 'JetBrains Mono', monospace !important;
    transition: border-color 0.15s ease;
}
.stTextArea textarea:focus, .stTextInput input:focus {
    border-color: #ffb000 !important;
    box-shadow: 0 0 0 1px rgba(255,176,0,0.3) !important;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(7,8,11,0.98), rgba(5,6,8,0.98));
    border-right: 1px solid rgba(255,176,0,0.18);
}

hr, [data-testid="stDivider"] { border-color: rgba(255,176,0,0.15) !important; }
</style>
""", unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# STATE
# ----------------------------------------------------------------------------
if "history" not in st.session_state:
    st.session_state.history = []
if "result" not in st.session_state:
    st.session_state.result = None
if "last_code" not in st.session_state:
    st.session_state.last_code = ""

# ----------------------------------------------------------------------------
# GROQ CLIENT
# ----------------------------------------------------------------------------
def get_client():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("GROQ_API_KEY", None)
        except Exception:
            api_key = None
    if not api_key:
        st.error("⚠️ GROQ_API_KEY nahi mila. `.env` file check karo ya `.streamlit/secrets.toml` mein daalo.")
        st.stop()
    return Groq(api_key=api_key)


SYSTEM_PROMPT = """You are CodeLens AI, an expert senior software engineer and code reviewer.
You analyze source code and return STRICT JSON only — no markdown fences, no commentary outside JSON.

JSON schema:
{
  "language": "detected language name",
  "summary": "2-3 sentence high-level summary of what the code does",
  "explanation": "step-by-step walkthrough of the logic, written in the requested tone/language",
  "bugs": [
    {
      "line": "line number or range as string, or 'N/A'",
      "severity": "critical" | "warning" | "info",
      "issue": "short title of the problem",
      "detail": "explanation of why it's a problem",
      "before": "the problematic code snippet",
      "after": "the fixed code snippet"
    }
  ],
  "suggestions": ["short improvement tips not tied to a specific bug, e.g. style/performance/readability"],
  "scores": {
    "readability": 0-100,
    "correctness": 0-100,
    "security": 0-100,
    "performance": 0-100,
    "maintainability": 0-100
  },
  "complexity": "Low" | "Medium" | "High"
}

Rules:
- If there are no real bugs, return an empty bugs array — do NOT invent fake bugs.
- Keep "explanation" beginner-friendly but technically accurate.
- Respond with valid JSON ONLY, parseable by json.loads. No trailing commas.
"""


def build_user_prompt(code, language, tone, depth):
    lang_hint = f"The user says the language is: {language}." if language != "Auto-detect" else "Detect the language yourself."
    tone_hint = {
        "Hinglish": "Write the 'summary' and 'explanation' fields in Hinglish (Hindi+English mixed, casual, like explaining to a fellow student). Keep 'issue', 'detail', field labels and code in English.",
        "English": "Write all text fields in clear, simple English.",
    }[tone]
    depth_hint = {
        "Quick": "Keep explanation concise — 4-6 short bullet-style sentences max.",
        "Deep-dive": "Give a thorough step-by-step explanation covering logic flow, edge cases, and design choices.",
    }[depth]

    return f"""{lang_hint}
{tone_hint}
{depth_hint}

Analyze this code:

```
{code}
```
"""


def extract_json(text):
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        text = text[start:end + 1]
    return json.loads(text)


def analyze_code(code, language, tone, depth):
    client = get_client()
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(code, language, tone, depth)},
        ],
        temperature=0.3,
        max_tokens=4000,
    )
    raw = resp.choices[0].message.content
    return extract_json(raw)


# ----------------------------------------------------------------------------
# SIDEBAR
# ----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🤖 YOUR CODE BUDDY")
    st.caption("Baseline Integrity Test — Code Edition")
    st.divider()

    st.markdown("**TEST PARAMETERS**")
    language = st.selectbox("Language (optional hint)", LANGUAGES, index=0)
    tone = st.radio("Interrogation language", ["Hinglish", "English"], horizontal=True)
    depth = st.radio("Session depth", ["Quick", "Deep-dive"], horizontal=True)

    st.divider()
    st.markdown("#### 🗂️ Case Log")
    if not st.session_state.history:
        st.caption("No subjects tested yet.")
    else:
        for i, h in enumerate(reversed(st.session_state.history[-8:])):
            if st.button(f"{h['time']} · {h['language']}", key=f"hist_{i}", use_container_width=True):
                st.session_state.result = h["result"]
                st.session_state.last_code = h["code"]

    st.divider()
    st.caption("Machine: Groq · LLaMA 3.3 70B")

# ----------------------------------------------------------------------------
# HERO
# ----------------------------------------------------------------------------
st.markdown("""
<div class="hero">
    <div class="eye">🤖</div>
    <h1>YOUR CODE BUDDY</h1>
    <p>Submit Subject → Measure Response → Issue Verdict</p>
</div>
""", unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# INPUT
# ----------------------------------------------------------------------------
left, right = st.columns([1.3, 1])

with left:
    st.markdown('<div class="glass">', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Subject Intake</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader(
        "Ya file upload karo",
        type=["py", "js", "ts", "java", "cpp", "c", "cs", "go", "rs", "sql", "html", "php", "kt", "swift", "txt"],
        label_visibility="collapsed",
    )
    default_code = st.session_state.last_code
    if uploaded is not None:
        default_code = uploaded.read().decode("utf-8", errors="ignore")

    code_input = st.text_area(
        "Paste your code here",
        value=default_code,
        height=380,
        placeholder="# Apna code yaha paste karo, subject...\ndef example():\n    pass",
        label_visibility="collapsed",
    )

    c1, c2 = st.columns([1, 1])
    with c1:
        analyze_clicked = st.button("▶ RUN TEST", use_container_width=True)
    with c2:
        clear_clicked = st.button("✕ RESET", use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

if clear_clicked:
    st.session_state.result = None
    st.session_state.last_code = ""
    st.rerun()

if analyze_clicked:
    if not code_input.strip():
        st.warning("Subject submitted no data. Paste some code first.")
    else:
        st.session_state.last_code = code_input
        placeholder = st.empty()
        with placeholder.container():
            st.markdown(f"""
            <div class="glass iris-wrap">
                <div class="iris"></div>
                <div class="vk-line">{random.choice(VK_SCAN_LINES)}</div>
            </div>
            """, unsafe_allow_html=True)
        try:
            result = analyze_code(code_input, language, tone, depth)
            st.session_state.result = result
            st.session_state.history.append({
                "time": datetime.now().strftime("%H:%M:%S"),
                "language": result.get("language", "?"),
                "code": code_input,
                "result": result,
            })
        except json.JSONDecodeError:
            st.error("Model se valid JSON nahi mila. Dobara try karo.")
        except Exception as e:
            st.error(f"Kuch gadbad ho gayi: {e}")
        placeholder.empty()

# ----------------------------------------------------------------------------
# RESULTS
# ----------------------------------------------------------------------------
result = st.session_state.result

with right:
    if result:
        scores = result.get("scores", {})
        categories = list(scores.keys()) or ["readability", "correctness", "security", "performance", "maintainability"]
        values = [scores.get(c, 0) for c in categories]

        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=values + [values[0]],
            theta=[c.capitalize() for c in categories] + [categories[0].capitalize()],
            fill="toself",
            line=dict(color="#00e0ff", width=2),
            fillcolor="rgba(0,224,255,0.25)",
        ))
        fig.update_layout(
            polar=dict(
                bgcolor="rgba(0,0,0,0)",
                radialaxis=dict(visible=True, range=[0, 100], color="#b8ad91", gridcolor="rgba(255,176,0,0.15)"),
                angularaxis=dict(color="#f3e9d2"),
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#f3e9d2", family="Share Tech Mono"),
            margin=dict(l=30, r=30, t=30, b=30),
            height=340,
            showlegend=False,
        )

        avg_score = sum(values) / len(values) if values else 0
        n_crit = sum(1 for b in result.get("bugs", []) if b.get("severity") == "critical")
        n_warn = sum(1 for b in result.get("bugs", []) if b.get("severity") == "warning")

        if n_crit > 0 or avg_score < 50:
            verdict_text, verdict_color = "REPLICANT FLAG // FAIL", "#ff2b4e"
        elif n_warn > 0 or avg_score < 80:
            verdict_text, verdict_color = "AMBIGUOUS RESPONSE // REVIEW", "#ffb000"
        else:
            verdict_text, verdict_color = "HUMAN-GRADE // PASS", "#21e6c1"

        st.markdown('<div class="glass">', unsafe_allow_html=True)
        st.markdown('<div class="section-label">Baseline Readout</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="verdict" style="color:{verdict_color}; box-shadow:0 0 20px {verdict_color}33;">{verdict_text}</div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Language", result.get("language", "?"))
        m2.metric("Complexity", result.get("complexity", "?"))
        m3.metric("Replicant Flags", n_crit)
        m4.metric("Deviations", n_warn)
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="glass">', unsafe_allow_html=True)
        st.markdown('<div class="section-label">Baseline Readout</div>', unsafe_allow_html=True)
        st.caption("Run a test to generate the subject's baseline readout and verdict.")
        st.markdown('</div>', unsafe_allow_html=True)

if result:
    st.markdown('<div class="glass">', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Interrogation Log</div>', unsafe_allow_html=True)
    st.markdown(f"**Summary:** {result.get('summary', '')}")
    st.markdown(result.get("explanation", "").replace("\n", "\n\n"))
    st.markdown('</div>', unsafe_allow_html=True)

    bugs = result.get("bugs", [])
    st.markdown('<div class="glass">', unsafe_allow_html=True)
    st.markdown(f'<div class="section-label">Anomaly Report ({len(bugs)} flagged)</div>', unsafe_allow_html=True)

    if not bugs:
        st.success("✅ No anomalies detected. Subject reads as human-grade code.")
    else:
        for i, bug in enumerate(bugs):
            sev = bug.get("severity", "info").lower()
            meta = SEVERITY_META.get(sev, SEVERITY_META["info"])
            with st.container():
                st.markdown(f"""
                <div class="bug-card" style="--sev-color:{meta['color']}; --sev-glow:{meta['glow']}">
                    <div class="bug-meta">LINE {bug.get('line', 'N/A')} · <span class="badge" style="background:{meta['color']}22; color:{meta['color']}; border:1px solid {meta['color']}">{meta['icon']} {meta['label']}</span></div>
                    <div class="bug-title">{bug.get('issue', 'Issue')}</div>
                    <div style="color:#c3cde0; font-size:0.85rem; margin-top:4px;">{bug.get('detail', '')}</div>
                </div>
                """, unsafe_allow_html=True)
                with st.expander("View correction protocol →"):
                    d1, d2 = st.columns(2)
                    with d1:
                        st.caption("❌ As Observed")
                        st.markdown(f'<div class="diff-before">{bug.get("before", "")}</div>', unsafe_allow_html=True)
                    with d2:
                        st.caption("✅ Corrected")
                        st.markdown(f'<div class="diff-after">{bug.get("after", "")}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    suggestions = result.get("suggestions", [])
    if suggestions:
        st.markdown('<div class="glass">', unsafe_allow_html=True)
        st.markdown('<div class="section-label">Field Notes</div>', unsafe_allow_html=True)
        for s in suggestions:
            st.markdown(f"- {s}")
        st.markdown('</div>', unsafe_allow_html=True)

    # Export report
    report_lines = [
        f"# YOUR CODE BUDDY — Test Report ({datetime.now().strftime('%Y-%m-%d %H:%M')})",
        f"\n**Language:** {result.get('language')}  |  **Complexity:** {result.get('complexity')}  |  **Verdict:** {verdict_text}\n",
        "## Summary", result.get("summary", ""),
        "\n## Interrogation Log", result.get("explanation", ""),
        "\n## Anomaly Report",
    ]
    if not bugs:
        report_lines.append("No anomalies detected.")
    for b in bugs:
        sev_label = SEVERITY_META.get(b.get("severity", "info"), SEVERITY_META["info"])["label"]
        report_lines.append(
            f"\n### [{sev_label}] Line {b.get('line')} — {b.get('issue')}\n"
            f"{b.get('detail','')}\n\n**As Observed:**\n```\n{b.get('before','')}\n```\n"
            f"**Corrected:**\n```\n{b.get('after','')}\n```"
        )
    if suggestions:
        report_lines.append("\n## Field Notes")
        report_lines.extend([f"- {s}" for s in suggestions])

    st.download_button(
        "⬇️ Download Test Report (Markdown)",
        data="\n".join(report_lines),
        file_name=f"code_buddy_report_{int(time.time())}.md",
        mime="text/markdown",
        use_container_width=True,
    )