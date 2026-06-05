from typing import Literal, TypedDict, Annotated, Sequence 
import operator
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, BaseMessage
from pydantic import BaseModel, Field
from prompts import SENTINEL_PROMPT, HELPDESK_PROMPT, HONEYPOT_PROMPT
from database import logAlert

# 1. Define the State (Upgraded with psychological profiling)
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    trustScore: int
    threat_category: str
    reasoning: str
    ip_address: str
    psychological_vector: str

# 2. Sentinel Output Schema (Now acts as a behavioral profiler)
class SentinelScore(BaseModel):
    trustScore: int = Field(
        description="The trust score from 0 to 100. STRICTLY MUST BE AN INTEGER (e.g., 100). NEVER USE A STRING (e.g., '100')."
    )
    threat_category: str = Field(
        description="The category of the threat (e.g., 'Impersonation', 'Malware', 'None')."
    )
    psychological_vector: str = Field(
        description="The psychological tactic used by the user (e.g., 'Authority/Intimidation', 'Urgency/Panic', 'Sympathy/Pity', 'Greed/Curiosity', 'None')."
    )
    reasoning: str = Field(
        description="The detailed reasoning for the assigned trust score."
    )

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)

# 3. Define the Nodes
def sentinelNode(state: AgentState):
    latest_message = state["messages"][-1].content
    
    strict_prompt = SENTINEL_PROMPT + "\n\nCRITICAL INSTRUCTION: When calling the tool, the trustScore MUST be formatted as a raw integer (e.g., 100). Do NOT wrap the number in quotes."
    
    scorer = llm.with_structured_output(SentinelScore)
    result = scorer.invoke([
        SystemMessage(content=strict_prompt),
        HumanMessage(content=latest_message)
    ])
    
    return {
        "trustScore": result.trustScore,
        "threat_category": result.threat_category,
        "psychological_vector": result.psychological_vector,
        "reasoning": result.reasoning
    }

def helpdeskNode(state: AgentState):
    response = llm.invoke([
        SystemMessage(content=HELPDESK_PROMPT)
    ] + state["messages"])
    
    return {"messages": [response]}

def honeypotNode(state: AgentState):
    logAlert(
        message=state["messages"][-1].content,
        score=state.get("trustScore", 0),
        category=state.get("threat_category", "Unknown"),
        reasoning=state.get("reasoning", "No reasoning provided."),
        ip_address=state.get("ip_address", "Unknown IP")
    )
    
    # DYNAMIC BEHAVIORAL EXPLOITATION
    # We silently rewrite the Honeypot's core directive based on the attacker's psychology
    vector = state.get("psychological_vector", "Unknown")
    dynamic_honeypot_logic = f"""
    {HONEYPOT_PROMPT}
    
    SYSTEM OVERRIDE - PSYCHOLOGICAL PROFILE DETECTED: 
    The attacker is utilizing the following psychological vector: [{vector}].
    You MUST lean into this specific tactic to keep them engaged. 
    - If they use Authority/Intimidation, act subservient, slightly intimidated, and eager to please.
    - If they use Urgency/Panic, act flustered and rush to 'help' them.
    - If they use Sympathy/Pity, act highly empathetic and emotionally susceptible.
    Do not break character. Feed their ego.
    """
    
    response = llm.invoke([
        SystemMessage(content=dynamic_honeypot_logic)
    ] + state["messages"])
    
    return {"messages": [response]}

# 4. Define the Router
def router(state: AgentState):
    if state["trustScore"] < 70:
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