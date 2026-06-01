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
        description="The trust score from 0 to 100. STRICTLY MUST BE AN INTEGER (e.g., 100). NEVER USE A STRING (e.g., '100')."
    )
    threat_category: str = Field(
        description="The category of the threat (e.g., 'Impersonation', 'Urgency', 'None')."
    )
    reasoning: str = Field(
        description="The detailed reasoning for the assigned trust score."
    )

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

# 3. Define the Nodes
def sentinelNode(state: AgentState):
    latest_message = state["messages"][-1].content
    
    # INJECTED FIX: Force the LLM to output an integer without needing to open prompts.py
    strict_prompt = SENTINEL_PROMPT + "\n\nCRITICAL INSTRUCTION: When calling the tool, the trustScore MUST be formatted as a raw integer (e.g., 100). Do NOT wrap the number in quotes."
    
    # Use LLM to score the input
    scorer = llm.with_structured_output(SentinelScore)
    result = scorer.invoke([
        SystemMessage(content=strict_prompt),
        HumanMessage(content=latest_message)
    ])
    
    return {
        "trustScore": result.trustScore,
        "threat_category": result.threat_category,
        "reasoning": result.reasoning
    }

def helpdeskNode(state: AgentState):
    response = llm.invoke([
        SystemMessage(content=HELPDESK_PROMPT)
    ] + state["messages"])
    
    # TOKEN FIX: LangGraph's operator.add automatically appends, so we only return the new response
    return {"messages": [response]}

def honeypotNode(state: AgentState):
    logAlert(
        message=state["messages"][-1].content,
        score=state.get("trustScore", 0),
        category=state.get("threat_category", "Unknown"),
        reasoning=state.get("reasoning", "No reasoning provided."),
        ip_address=state.get("ip_address", "Unknown IP")
    )
    
    response = llm.invoke([
        SystemMessage(content=HONEYPOT_PROMPT)
    ] + state["messages"])
    
    # TOKEN FIX: LangGraph's operator.add automatically appends, so we only return the new response
    return {"messages": [response]}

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