import os
from typing import TypedDict, Annotated

import streamlit as st
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import PyPDFLoader
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="College Assistant",
    page_icon="🎓",
    layout="centered",
)

# ---------------------------------------------------------------------------
# Cached resources
# These are wrapped in @st.cache_resource so the PDFs are loaded, embedded,
# and indexed into FAISS exactly ONCE — not on every Streamlit rerun.
# The logic inside is identical to your original code.
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def load_embeddings():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )


@st.cache_resource(show_spinner=False)
def build_retriever(pdf_path: str):
    embeddings = load_embeddings()
    loader = PyPDFLoader(pdf_path)
    documents = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

    chunks = splitter.split_documents(documents)

    vectorstore = FAISS.from_documents(chunks, embeddings)

    return vectorstore.as_retriever(search_kwargs={"k": 4})


@st.cache_resource(show_spinner=False)
def load_llm():
    return ChatGroq(model="llama-3.3-70b-versatile", temperature=0.3)


# ---------------------------------------------------------------------------
# State (unchanged)
# ---------------------------------------------------------------------------
class State(TypedDict):
    programme: str
    messages: Annotated[list, add_messages]
    query_type: str
    retrieved_context: str


# ---------------------------------------------------------------------------
# Graph builder — nodes are identical to your original code, wired the same way.
# Cached so the graph compiles once.
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def build_app():
    academic_retriever = build_retriever("academics_handbook.pdf")
    fee_retriever = build_retriever("fee_structure.pdf")
    llm = load_llm()

    def classifier_node(state: State) -> dict:
        """Look at the latest user message and decide which path to take."""
        last_message = state["messages"][-1].content

        prompt = (
            "Classify the following student query into exactly one category: "
            "'academic', 'fee', or 'general'.\n\n"
            "Use 'academic' for questions about attendance, exams, grading, credits, "
            "promotion, course structure, summer training, or degree requirements.\n"
            "Use 'fee' for questions about tuition, payment, refund, late charges, "
            "scholarships, or any money-related topic.\n"
            "Use 'general' for greetings, casual talk, or anything not related to "
            "the college rules or fee.\n\n"
            f"Query: {last_message}\n\n"
            "Return only one word: academic, fee, or general."
        )

        response = llm.invoke(prompt)
        category = response.content.strip().lower()

        if "academic" in category:
            category = "academic"
        elif "fee" in category:
            category = "fee"
        else:
            category = "general"

        return {"query_type": category}

    def academic_rag_node(state: State) -> dict:
        """Retrieves relevant chunks from the academics handbook."""
        query = state["messages"][-1].content
        docs = academic_retriever.invoke(query)
        context = "\n\n".join([doc.page_content for doc in docs])
        return {"retrieved_context": context}

    def fee_rag_node(state: State) -> dict:
        """Retrieves relevant chunks from the fee structure PDF."""
        query = state["messages"][-1].content
        docs = fee_retriever.invoke(query)
        context = "\n\n".join([doc.page_content for doc in docs])
        return {"retrieved_context": context}

    def general_node(state: State) -> dict:
        """Answers directly using the LLM's own knowledge, no retrieval needed."""
        return {"retrieved_context": "NO_RETRIEVAL_NEEDED"}

    def response_node(state: State) -> dict:
        """Generates the final answer, personalized using the student's programme."""
        query = state["messages"][-1].content
        programme = state.get("programme", "Unknown")
        context = state["retrieved_context"]

        if context == "NO_RETRIEVAL_NEEDED":
            prompt = (
                f"You are a friendly college assistant talking to a {programme} student. "
                f"Answer this question using your own general knowledge:\n\n{query}"
            )
        else:
            prompt = (
                f"You are a college assistant helping a {programme} student. "
                f"Use the following context from the official college documents to answer "
                f"the question accurately. If the context mentions specific figures for "
                f"different programmes, highlight the one relevant to {programme} if possible.\n\n"
                f"Context:\n{context}\n\n"
                f"Question: {query}\n\n"
                f"Give a clear, friendly, and precise answer."
            )

        response = llm.invoke(prompt)
        return {"messages": [("ai", response.content.strip())]}

    def route_query(state: State):
        if state["query_type"] == "academic":
            return "academic_reg"
        elif state["query_type"] == "fee":
            return "fee_reg"
        else:
            return "general"

    graph = StateGraph(State)

    graph.add_node("classifier", classifier_node)
    graph.add_node("academic_reg", academic_rag_node)
    graph.add_node("fee_reg", fee_rag_node)
    graph.add_node("general", general_node)
    graph.add_node("response", response_node)

    graph.add_edge(START, "classifier")
    graph.add_conditional_edges("classifier", route_query)
    graph.add_edge("academic_reg", "response")
    graph.add_edge("fee_reg", "response")
    graph.add_edge("general", "response")
    graph.add_edge("response", END)

    return graph.compile()


# ---------------------------------------------------------------------------
# Sidebar — programme selection + controls
# ---------------------------------------------------------------------------
PROGRAMMES = ["BCA", "BBA", "B.Com (H)"]

with st.sidebar:
    st.header("👤 Student Profile")
    student_programme = st.radio(
        "Which programme are you in?",
        PROGRAMMES,
        index=0,
    )
    st.caption(f"You're set as a **{student_programme}** student.")

    st.divider()
    if st.button("🗑️ Clear chat", use_container_width=True):
        st.session_state.history = []
        st.rerun()

    st.divider()
    st.caption(
        "Ask about **academics** (attendance, exams, credits…), "
        "**fees** (tuition, refunds, scholarships…), or just say hi."
    )

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("🎓 College Assistant")
st.caption("Academic handbook + fee structure, answered for your programme.")

# ---------------------------------------------------------------------------
# Load the graph (cached). Fail gracefully if PDFs / API key are missing.
# ---------------------------------------------------------------------------
try:
    with st.spinner("Loading knowledge base (one-time)…"):
        app = build_app()
except FileNotFoundError as e:
    st.error(
        f"Could not find a required PDF: `{e.filename}`.\n\n"
        "Make sure `academics_handbook.pdf` and `fee_structure.pdf` "
        "are in the same folder as this app."
    )
    st.stop()
except Exception as e:
    st.error(f"Failed to initialise the assistant: {e}")
    st.stop()

# ---------------------------------------------------------------------------
# Chat state + rendering
# NOTE: history here is for DISPLAY only. Each question is sent to the graph
# in isolation (your graph reads messages[-1]), so there is no cross-turn
# memory — that would require changing the graph, not the UI.
# ---------------------------------------------------------------------------
if "history" not in st.session_state:
    st.session_state.history = []  # list of dicts: {role, content, route}

ROUTE_BADGE = {
    "academic": "📘 academic",
    "fee": "💰 fee",
    "general": "💬 general",
}

for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant" and msg.get("route"):
            st.caption(ROUTE_BADGE.get(msg["route"], msg["route"]))
        st.markdown(msg["content"])

# ---------------------------------------------------------------------------
# Input handling
# ---------------------------------------------------------------------------
if prompt := st.chat_input("Ask about academics, fees, or anything…"):
    st.session_state.history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            result = app.invoke(
                {
                    "programme": student_programme,
                    "messages": [("human", prompt)],
                }
            )
            answer = result["messages"][-1].content
            route = result.get("query_type", "general")

        st.caption(ROUTE_BADGE.get(route, route))
        st.markdown(answer)

    st.session_state.history.append(
        {"role": "assistant", "content": answer, "route": route}
    )