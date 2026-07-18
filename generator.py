# Linkdein Post Generator

import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="LinkedIn Post Generator",
    page_icon="📝",
    layout="centered",
)

# ---------------------------------------------------------------------------
# Import your compiled graph WITHOUT changing your code.
# Your file is guarded by `if __name__ == "__main__":`, so importing it just
# builds the graph once per process and never runs the CLI.
# NOTE: save your file as `linkedin_post_generator.py` next to this one,
# or edit the import below to match your filename.
# ---------------------------------------------------------------------------
IMPORT_ERROR = None
try:
    from iterative_tools import app
except Exception as e:  # noqa: BLE001 - surface any import/config error in the UI
    IMPORT_ERROR = e


# ---------------------------------------------------------------------------
# Sidebar — setup / env checks / info
# ---------------------------------------------------------------------------
REQUIRED_KEYS = ["GOOGLE_API_KEY", "GROQ_API_KEY", "TAVILY_API_KEY"]

with st.sidebar:
    st.header("⚙️ Setup")
    st.caption("These are read from your `.env`.")
    for key in REQUIRED_KEYS:
        present = bool(os.getenv(key))
        st.write(("✅ " if present else "⚠️ ") + f"`{key}`")

    st.divider()
    st.caption(
        "Writer: **Gemini 2.5 Flash** (+ Tavily search)  \n"
        "Reviewer: **Llama 3.3 70B** on Groq  \n"
        "Loop: up to **3** attempts until the reviewer approves."
    )

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("📝 LinkedIn Post Generator")
st.caption("Drafts a post, reviews itself, and iterates until it's publish-ready.")

if IMPORT_ERROR is not None:
    st.error(
        "Couldn't load your graph from `linkedin_post_generator.py`.\n\n"
        f"**{type(IMPORT_ERROR).__name__}:** {IMPORT_ERROR}\n\n"
        "Check that the file is named correctly, sits in this folder, and that "
        "your API keys are set."
    )
    st.stop()


# ---------------------------------------------------------------------------
# Generation — streams the SAME compiled graph and renders each step live
# ---------------------------------------------------------------------------
def run_generation(topic: str):
    initial_state = {
        "topic": topic,
        "messages": [],
        "draft": "",
        "review_feedback": "",
        "is_approved": False,
        "attempt": 0,
    }

    drafts = []  # [{n, text, verdict, feedback}]
    final = {"draft": "", "is_approved": False, "attempt": 0}
    draft_no = 0

    with st.status("Generating…", expanded=True) as status:
        try:
            for chunk in app.stream(initial_state, stream_mode="updates"):
                for node, update in chunk.items():
                    if update is None:
                        continue

                    if node == "writer":
                        msgs = update.get("messages", []) or []
                        last = msgs[-1] if msgs else None
                        tool_calls = getattr(last, "tool_calls", None) if last else None
                        if tool_calls:
                            for call in tool_calls:
                                query = (call.get("args") or {}).get("query", "")
                                st.write(f"🔍 Searching the web: **{query or '…'}**")
                        if "attempt" in update:
                            final["attempt"] = update["attempt"]

                    elif node == "tools":
                        st.write("📄 Retrieved search results.")

                    elif node == "extract_draft":
                        draft_no += 1
                        text = update.get("draft", "") or ""
                        drafts.append({"n": draft_no, "text": text})
                        final["draft"] = text
                        st.write(f"✍️ Draft #{draft_no} ready — sending to reviewer…")

                    elif node == "reviewer":
                        approved = bool(update.get("is_approved", False))
                        feedback = update.get("review_feedback", "") or ""
                        final["is_approved"] = approved
                        if drafts:
                            drafts[-1]["verdict"] = "APPROVED" if approved else "REJECTED"
                            drafts[-1]["feedback"] = feedback
                        if approved:
                            st.write("🧑‍⚖️ Reviewer: **✅ APPROVED**")
                        else:
                            st.write("🧑‍⚖️ Reviewer: **❌ REJECTED**")
                            if feedback:
                                st.write(f"> {feedback}")

            label = "Approved ✅" if final["is_approved"] else "Stopped (max attempts) ⚠️"
            status.update(label=label, state="complete")

        except Exception as e:  # noqa: BLE001
            status.update(label="Failed", state="error")
            st.error(f"Generation failed: {type(e).__name__}: {e}")
            return None

    return {"final": final, "drafts": drafts}


# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------
topic = st.text_input(
    "What topic do you want a LinkedIn post about?",
    placeholder="e.g. Why RAG beats fine-tuning for most early-stage startups",
)

col_go, col_clear = st.columns([1, 1])
with col_go:
    go = st.button("🚀 Generate post", type="primary", disabled=not topic.strip(), use_container_width=True)
with col_clear:
    if st.button("🗑️ Clear", use_container_width=True):
        st.session_state.pop("result", None)
        st.rerun()

if go:
    st.session_state.result = run_generation(topic.strip())

# ---------------------------------------------------------------------------
# Result
# ---------------------------------------------------------------------------
result = st.session_state.get("result")
if result:
    final = result["final"]

    st.divider()
    st.subheader("Final LinkedIn Post")

    if final["is_approved"]:
        st.success(f"Approved after {final['attempt']} attempt(s).")
    else:
        st.warning(
            f"Not approved — stopped at the {final['attempt']}-attempt limit. "
            "Showing the last draft."
        )

    if final["draft"]:
        st.markdown(final["draft"])

        with st.expander("📋 Copy raw text"):
            st.code(final["draft"], language=None)

        st.download_button(
            "⬇️ Download as .txt",
            data=final["draft"],
            file_name="linkedin_post.txt",
            mime="text/plain",
        )
    else:
        st.info("No draft text was produced.")

    if len(result["drafts"]) > 1:
        with st.expander("🕓 Revision history"):
            for d in result["drafts"]:
                verdict = d.get("verdict", "—")
                st.markdown(f"**Draft #{d['n']} — {verdict}**")
                st.markdown(d.get("text", ""))
                if d.get("feedback") and verdict == "REJECTED":
                    st.caption(f"Reviewer feedback: {d['feedback']}")
                st.divider()