import streamlit as st

from core import ai, ui
from core.report import ReportItem

ui.setup("AI research assistant")
st.title("💬 AI research assistant")
ui.label("ai")
st.caption("Ask about molecular biology, biotechnology methods and bioinformatics. Answers are AI-generated: "
           "use them to learn and plan, then verify with primary literature. For calculations, use the analysis tools.")

if not ai.available():
    st.warning("The assistant needs GEMINI_API_KEY in the app's secrets.")
    st.stop()

st.session_state.setdefault("chat", [])
c1, c2 = st.columns([1, 5])
if c1.button("New chat"):
    st.session_state.chat = []

for turn in st.session_state.chat:
    with st.chat_message(turn["role"]):
        st.markdown(turn["content"])
        if turn.get("model"):
            st.caption(f"AI · {turn['model']}")

examples = ["Explain how CRISPR-Cas9 creates a knockout, step by step",
            "When should I use DESeq2 vs limma for RNA-seq?",
            "What does an E-value mean in BLAST results?"]
if not st.session_state.chat:
    cols = st.columns(3)
    for i, ex in enumerate(examples):
        if cols[i].button(ex, width="stretch"):
            st.session_state.pending = ex
            st.rerun()

prompt = st.chat_input("Ask a biotechnology or bioinformatics question…") or st.session_state.pop("pending", None)
if prompt:
    st.session_state.chat.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            try:
                history = [{"role": t["role"], "content": t["content"]} for t in st.session_state.chat[:-1]][-10:]
                resp = ai.ask(prompt, history=history)
                st.markdown(resp.text)
                st.caption(f"AI · {resp.provider} {resp.model}")
                st.session_state.chat.append({"role": "assistant", "content": resp.text,
                                              "model": f"{resp.provider} {resp.model}"})
            except ai.AIUnavailable as e:
                ui.show_ai_error(e)

if st.session_state.chat and st.session_state.chat[-1]["role"] == "assistant":
    if st.button("➕ Add last answer to my report"):
        q = next((t["content"] for t in reversed(st.session_state.chat) if t["role"] == "user"), "Question")
        a = st.session_state.chat[-1]
        ui.add_to_report(ReportItem(title=q[:90], kind="AI research assistant", computed="",
                                    ai_text=a["content"], ai_model=a.get("model", "")))
