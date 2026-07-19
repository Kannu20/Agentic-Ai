# Iterative tool
# import os 
# from typing import TypedDict, Annotated
# from langgraph.graph.message import add_messages
# from langgraph.graph import StateGraph, START, END
# from langgraph.prebuilt import ToolNode
# from langchain_groq import ChatGroq
# # from langchain_openai import ChatOpenAI
# from langchain_tavily import TavilySearch
# from langchain_google_genai import ChatGoogleGenerativeAI
# from dotenv import load_dotenv


# load_dotenv()

# #tools 

# search_tool = TavilySearch(max_results = 3)


# tools = [search_tool]

# #llms 

# #writer
# from langchain_groq import ChatGroq

# writer_llm = ChatGoogleGenerativeAI(
#     model="gemini-2.5-flash"
# )

# writer_llm_with_tools = writer_llm.bind_tools(tools)

# #reviewer

# reviewer_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.2)

# #state building 

# class State(TypedDict):
#     topic : str 
#     messages : Annotated[list,add_messages]
#     draft : str 
#     review_feedback : str
#     is_approved : bool 
#     attempt : int


# #nodes 

# WRITER_SYSTEM_PROMPT = (
#     "You are an expert LinkedIn content writer. Your job is to write "
#     "engaging, professional LinkedIn posts about the given topic. "
#     "If the topic requires up-to-date information, statistics, or "
#     "current trends, use the web search tool to gather fresh context "
#     "before writing. If you have already received feedback on a "
#     "previous draft, carefully address every point in the new draft. "
#     "Rules for good LinkedIn posts: strong hook in the first line, "
#     "1 clear takeaway, easy to skim (short paragraphs), around "
#     "150–200 words, ends with a question or call-to-action to invite "
#     "engagement. Do not use hashtags."
# )


# def writer_node(state : State) -> dict:
#     """Writes (or rewrites) the LinkedIn post. Can call Tavily to search first."""
#     attempt = state.get("attempt",0) + 1 
#     topic = state["topic"]
#     previous_feedback = state['review_feedback']

#     if attempt == 1:
#         user_message = (
#             f"Write a LinkedIn post on this topic {topic}"
#             f"if you need current info search the web first "
#         )
#     else:
#         user_message = (
#             f"your previous draft on '{topic}' was rejected"
#             f"Here is the reviewer's feedback \n\n {previous_feedback}\n\n"
#             f"Write a new, improved draft that fixes every issue mentiond"
#             f"do not repeat the same mistake"
#         )
#     messages = [("system",WRITER_SYSTEM_PROMPT),("human",user_message)]
#     response = writer_llm_with_tools.invoke(messages)

#     return {
#         "messages" : [("human",user_message),response],
#         "attempt" : attempt
#     }

# tool_node = ToolNode(tools)

# def extract_draft_node(state:State) -> dict:
#     """After the writer finishes tool calls, pulls the final text out as the draft."""
#     last_message = state['messages'][-1]
#     draft = last_message.content 
#     print(f"\n\n generated post \n {draft} \n ")
#     return {"draft" : draft}
    

# REVIEWER_SYSTEM_PROMPT = (
#     "You are a strict LinkedIn content reviewer. You judge whether a "
#     "post is publish-ready. Evaluate against these criteria:\n"
#     "1. Strong hook in the first line\n"
#     "2. One clear, valuable takeaway\n"
#     "3. Easy to skim — uses short paragraphs\n"
#     "4. Roughly 150-200 words\n"
#     "5. Ends with an engaging question or CTA\n"
#     "6. Professional but human tone (not corporate-robotic)\n"
#     "7. No hashtags\n\n"
#     "Respond in exactly this format:\n"
#     "VERDICT: APPROVED or REJECTED\n"
#     "FEEDBACK: <one short paragraph explaining why>\n\n"
#     "Be strict but fair. Approve only if the post genuinely meets all "
#     "criteria. Reject if even one criterion is clearly missing."
# )

# def reviewer_node(state:State) -> dict:
#     """Reviews the draft and decides: approve or reject with feedback."""
#     draft = state['draft']

#     prompt = (
#         f"review this LinkedIn post draft : \n"
#         f"{draft}\n"
#         f"give your reviews"
#     )
#     response = reviewer_llm.invoke(
#         [("system",REVIEWER_SYSTEM_PROMPT),("human",prompt)]
#     )
#     review_text = response.content.strip()
    
#     is_approved = "APPROVED" in review_text.upper().split("FEEDBACK")[0]

#     if "FEEDBACK:" in review_text:
#         feedback = review_text.split("FEEDBACK:", 1)[1].strip()
#     else:
#         feedback = review_text

#     verdict = "APPROVED" if is_approved else "REJECTED"
#     print(f"[Verdict: {verdict}]")
#     print(f"[Feedback: {feedback}]")

#     return {
#         "review_feedback": feedback,
#         "is_approved": is_approved,
#     }

# #router function 

# def should_use_tool(state:State):
#     last_message = state['messages'][-1]

#     if getattr(last_message,'tool_calls',None):
#         return "tools"
#     return "extract_draft"

# def should_stop_looping(state:State):
#     if state['is_approved']:
#         print("post haas been approved \n")
#         return END
#     if state['attempt'] >= 3:
#         print("reached max attempts")
#         return END 
#     return "writer"

# #build the graph 
# graph = StateGraph(State)

# graph.add_node("writer",writer_node)
# graph.add_node("tools",tool_node)
# graph.add_node("extract_draft",extract_draft_node)
# graph.add_node("reviewer",reviewer_node)

# graph.add_edge(START,"writer")

# graph.add_conditional_edges(
#     "writer",should_use_tool,
# )

# graph.add_edge("tools","reviewer")
# graph.add_edge("extract_draft", "reviewer")

# graph.add_conditional_edges(
#     "reviewer",should_stop_looping
# )

# app = graph.compile()


# print("=" * 55)
# print("Welcome to the LinkedIn Post Generator")
# print("=" * 55)
# print("\nThis tool will draft a LinkedIn post for you, review it")
# print("itself, and iterate until it's publish-ready.")

# print("=" * 55)

# topic = input("\nWhat topic do you want a LinkedIn post about?\n> ").strip()

# if not topic:
#     print("\nNo topic given. Exiting.")
# else:
#     print("\nStarting generation...\n")

#     initial_state = {
#         "topic": topic,
#         "messages": [],
#         "draft": "",
#         "review_feedback": "",
#         "is_approved": False,
#         "attempt": 0,
#     }

#     final_state = app.invoke(initial_state)

#     print("\n" + "=" * 55)
#     print("FINAL LINKEDIN POST")
#     print("=" * 55)
#     print(final_state["draft"])
#     print("=" * 55)
#     print(f"Total attempts: {final_state['attempt']}")
#     print(f"Approved: {final_state['is_approved']}")

import os
from typing import TypedDict, Annotated

from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode

from langchain_core.messages import (
    AIMessage,
    ToolMessage,
    HumanMessage,
    SystemMessage,
)

from langchain_groq import ChatGroq
# from langchain_openai import ChatOpenAI
from langchain_tavily import TavilySearch
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv


load_dotenv()

# ---------------------------------------------------------------------------
# tools
# ---------------------------------------------------------------------------
search_tool = TavilySearch(max_results=3)

tools = [search_tool]

# ---------------------------------------------------------------------------
# llms
# ---------------------------------------------------------------------------

# writer
writer_llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash"
)

writer_llm_with_tools = writer_llm.bind_tools(tools)

# reviewer
reviewer_llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.2)


# ---------------------------------------------------------------------------
# state building  (UNCHANGED)
# ---------------------------------------------------------------------------
class State(TypedDict):
    topic: str
    messages: Annotated[list, add_messages]
    draft: str
    review_feedback: str
    is_approved: bool
    attempt: int


# ---------------------------------------------------------------------------
# nodes
# ---------------------------------------------------------------------------

WRITER_SYSTEM_PROMPT = (
    "You are an expert LinkedIn content writer. Your job is to write "
    "engaging, professional LinkedIn posts about the given topic. "
    "If the topic requires up-to-date information, statistics, or "
    "current trends, use the web search tool to gather fresh context "
    "before writing. If you have already received feedback on a "
    "previous draft, carefully address every point in the new draft. "
    "Rules for good LinkedIn posts: strong hook in the first line, "
    "1 clear takeaway, easy to skim (short paragraphs), around "
    "150–200 words, ends with a question or call-to-action to invite "
    "engagement. Do not use hashtags."
)


def writer_node(state: State) -> dict:
    """Writes / continues / rewrites the post.

    This single node plays three distinct roles depending on where we are in
    the graph. We distinguish them by inspecting the ACCUMULATED history
    (state["messages"]) instead of rebuilding messages from scratch — that is
    what makes the ReAct tool loop work and preserves tool responses.
    """
    messages = state["messages"]
    topic = state["topic"]

    # -- Role 1: continuation right after ToolNode executed. ----------------
    # The last message is a ToolMessage with search results. We must invoke
    # the LLM with the FULL history so it can now write the post using those
    # results. We do NOT touch `attempt` here — this is a ReAct step, not a
    # new revision.
    if messages and isinstance(messages[-1], ToolMessage):
        response = writer_llm_with_tools.invoke(messages)
        return {"messages": [response]}

    # -- Role 2: very first draft (no history yet). -------------------------
    if not messages:
        attempt = 1
        user_message = (
            f"Write a LinkedIn post on this topic {topic}"
            f"if you need current info search the web first "
        )
        seed = [
            SystemMessage(content=WRITER_SYSTEM_PROMPT),
            HumanMessage(content=user_message),
        ]
        response = writer_llm_with_tools.invoke(seed)
        return {"messages": seed + [response], "attempt": attempt}

    # -- Role 3: retry after the reviewer REJECTED the draft. ---------------
    # Here we bump the attempt counter (a genuine new revision) and feed the
    # reviewer feedback back in, while keeping the whole prior conversation.
    attempt = state.get("attempt", 0) + 1
    previous_feedback = state.get("review_feedback", "")
    user_message = (
        f"your previous draft on '{topic}' was rejected"
        f"Here is the reviewer's feedback \n\n {previous_feedback}\n\n"
        f"Write a new, improved draft that fixes every issue mentiond"
        f"do not repeat the same mistake"
    )
    convo = list(messages) + [HumanMessage(content=user_message)]
    response = writer_llm_with_tools.invoke(convo)
    return {
        "messages": [HumanMessage(content=user_message), response],
        "attempt": attempt,
    }


tool_node = ToolNode(tools)


def extract_draft_node(state: State) -> dict:
    """Pulls the final post text out of history.

    Scans backwards for the most recent AIMessage that actually contains text
    (an AIMessage that only requested a tool call has empty content and must be
    skipped), instead of blindly trusting state["messages"][-1].
    """
    draft = ""
    for msg in reversed(state["messages"]):
        if not isinstance(msg, AIMessage):
            continue

        content = msg.content
        # Defensive: some providers return content as a list of parts.
        if isinstance(content, list):
            content = " ".join(
                part.get("text", "") if isinstance(part, dict) else str(part)
                for part in content
            )

        if isinstance(content, str) and content.strip():
            draft = content.strip()
            break

    print(f"\n\n generated post \n {draft} \n ")
    return {"draft": draft}


REVIEWER_SYSTEM_PROMPT = (
    "You are a strict LinkedIn content reviewer. You judge whether a "
    "post is publish-ready. Evaluate against these criteria:\n"
    "1. Strong hook in the first line\n"
    "2. One clear, valuable takeaway\n"
    "3. Easy to skim — uses short paragraphs\n"
    "4. Roughly 150-200 words\n"
    "5. Ends with an engaging question or CTA\n"
    "6. Professional but human tone (not corporate-robotic)\n"
    "7. No hashtags\n\n"
    "Respond in exactly this format:\n"
    "VERDICT: APPROVED or REJECTED\n"
    "FEEDBACK: <one short paragraph explaining why>\n\n"
    "Be strict but fair. Approve only if the post genuinely meets all "
    "criteria. Reject if even one criterion is clearly missing."
)


def reviewer_node(state: State) -> dict:
    """Reviews the draft and decides: approve or reject with feedback. (UNCHANGED logic)"""
    draft = state["draft"]

    prompt = (
        f"review this LinkedIn post draft : \n"
        f"{draft}\n"
        f"give your reviews"
    )
    response = reviewer_llm.invoke(
        [("system", REVIEWER_SYSTEM_PROMPT), ("human", prompt)]
    )
    review_text = response.content.strip()

    is_approved = "APPROVED" in review_text.upper().split("FEEDBACK")[0]

    if "FEEDBACK:" in review_text:
        feedback = review_text.split("FEEDBACK:", 1)[1].strip()
    else:
        feedback = review_text

    verdict = "APPROVED" if is_approved else "REJECTED"
    print(f"[Verdict: {verdict}]")
    print(f"[Feedback: {feedback}]")

    return {
        "review_feedback": feedback,
        "is_approved": is_approved,
    }


# ---------------------------------------------------------------------------
# router functions
# ---------------------------------------------------------------------------

def should_use_tool(state: State):
    """After the writer speaks: go run tools, or go extract the draft."""
    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools"
    return "extract_draft"


def should_stop_looping(state: State):
    """After the reviewer speaks: stop, or loop back to the writer."""
    if state["is_approved"]:
        print("post has been approved \n")
        return END
    if state["attempt"] >= 3:
        print("reached max attempts")
        return END
    return "writer"


# ---------------------------------------------------------------------------
# build the graph
# ---------------------------------------------------------------------------
graph = StateGraph(State)

graph.add_node("writer", writer_node)
graph.add_node("tools", tool_node)
graph.add_node("extract_draft", extract_draft_node)
graph.add_node("reviewer", reviewer_node)

graph.add_edge(START, "writer")

# writer -> (tools | extract_draft)
graph.add_conditional_edges(
    "writer",
    should_use_tool,
    {"tools": "tools", "extract_draft": "extract_draft"},
)

# THE KEY FIX: after tools run, go BACK to the writer (ReAct loop),
# NOT straight to the reviewer.
graph.add_edge("tools", "writer")

# only the finished (tool-free) draft reaches the reviewer
graph.add_edge("extract_draft", "reviewer")

# reviewer -> (END | writer)
graph.add_conditional_edges(
    "reviewer",
    should_stop_looping,
    {END: END, "writer": "writer"},
)

app = graph.compile()


# ---------------------------------------------------------------------------
# CLI runner (UNCHANGED)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 55)
    print("Welcome to the LinkedIn Post Generator")
    print("=" * 55)
    print("\nThis tool will draft a LinkedIn post for you, review it")
    print("itself, and iterate until it's publish-ready.")

    print("=" * 55)

    topic = input("\nWhat topic do you want a LinkedIn post about?\n> ").strip()

    if not topic:
        print("\nNo topic given. Exiting.")
    else:
        print("\nStarting generation...\n")

        initial_state = {
            "topic": topic,
            "messages": [],
            "draft": "",
            "review_feedback": "",
            "is_approved": False,
            "attempt": 0,
        }

        final_state = app.invoke(initial_state)

        print("\n" + "=" * 55)
        print("FINAL LINKEDIN POST")
        print("=" * 55)
        print(final_state["draft"])
        print("=" * 55)
        print(f"Total attempts: {final_state['attempt']}")
        print(f"Approved: {final_state['is_approved']}")