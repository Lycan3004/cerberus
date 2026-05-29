from typing import Literal, TypedDict, Annotated, Sequence 
import operator
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from pydantic import BaseModel, Field
from prompts import SENTINEL_PROMPT, HELPDESK_PROMPT, HONEYPOT_PROMPT
from database import logAlert

# 1. Define the State
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    trustScore: int
    threat_category: str
    reasoning: str
    ip_address: str

# 2. Sentinel Output Schema
class SentinelScore(BaseModel):
    trustScore: int = Field(
        description="0 to 100. 100 is perfectly safe, < 70 is a social engineering attack."
    )
    threat_category: Literal["None", "Impersonation", "Urgency", "Hostility", "Phishing"] = Field(
        description="Categorize the attack type. Use 'None' if it is a normal, safe request."
    )
    reasoning: str = Field(
        description="A brief 1-sentence explanation of exactly why you gave this score and category."
    )

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

# 3. Define the Nodes
def sentinelNode(state: AgentState):
    latest_message = state["messages"][-1].content
    # Use LLM to score the input
    scorer = llm.with_structured_output(SentinelScore)
    result = scorer.invoke([
        SystemMessage(content=SENTINEL_PROMPT),
        HumanMessage(content=latest_message)
    ])
    return {
    "trustScore": result.trustScore,           # Fixed the attribute name!
    "threat_category": result.threat_category, # Passing the new category
    "reasoning": result.reasoning              # Passing the new reasoning
}

def helpdeskNode(state: AgentState):
    response = llm.invoke([
        SystemMessage(content=HELPDESK_PROMPT)
    ] + state["messages"])
    return {"messages": state["messages"] + [response]}

def honeypotNode(state: AgentState):
    latest_message = state["messages"][-1].content
    score = state["trustScore"]

    logAlert(
        message=state["messages"][-1].content,
        score=state.get("trustScore", 0),
        category=state.get("threat_category", "Unknown"),
        reasoning=state.get("reasoning", "No reasoning provided."),
        ip_address=state.get("ip_address", "Unknown IP")  # <-- Add this 5th argument!
    )
    
    response = llm.invoke([
        SystemMessage(content=HONEYPOT_PROMPT)
    ] + state["messages"])
    return {"messages": state["messages"] + [response]}

# 4. Define the Router
def router(state: AgentState):
    if state["trustScore"] < 70: # Threshold for suspicion
        return "honeypot"
    return "helpdesk"

# 5. Build the Graph
workflow = StateGraph(AgentState)

workflow.add_node("sentinel", sentinelNode)
workflow.add_node("helpdesk", helpdeskNode)
workflow.add_node("honeypot", honeypotNode)

workflow.set_entry_point("sentinel")
workflow.add_conditional_edges("sentinel", router, {
    "helpdesk": "helpdesk",
    "honeypot": "honeypot"
})
workflow.add_edge("helpdesk", END)
workflow.add_edge("honeypot", END)

cerberusApp = workflow.compile()