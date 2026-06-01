import chainlit as cl
import time
from langchain_core.messages import HumanMessage
from brain import cerberusApp
from dotenv import load_dotenv

# --- GLOBAL CONFIGURATION & RATE LIMIT TRACKER ---
RATE_LIMIT_TRACKER = {}
MAX_MESSAGES_PER_MINUTE = 10

load_dotenv()

@cl.on_chat_start
async def onChatStart():
    # 1. Extract HTTP headers injected by Chainlit's ASGI server
    headers = cl.user_session.get("env", {})
    
    # 2. Hunt for the real IP. 
    forwarded_ip = headers.get("HTTP_X_FORWARDED_FOR") or headers.get("x-forwarded-for")
    raw_ip = headers.get("REMOTE_ADDR") or headers.get("remote-addr") or "127.0.0.1"
    
    # 3. If routed through multiple proxies, the attacker's real IP is the first one
    if forwarded_ip:
        real_ip = forwarded_ip.split(',')[0].strip()
    else:
        real_ip = raw_ip

    # 4. Save the attacker's IP to the session
    cl.user_session.set("attacker_ip", real_ip)
    
    # Initialize the LangGraph state
    cl.user_session.set("state", {"messages": [], "trustScore": 100})
    
    await cl.Message(
        content="Welcome to Cerberus IT Support. How can I help you today?", 
        author="Helpdesk"
    ).send()

@cl.on_message
async def main(message: cl.Message):
    attacker_ip = cl.user_session.get("attacker_ip", "Unknown IP")
    current_time = time.time()
    
    # ==========================================
    # 🛡️ PHASE 4: RATE LIMITING GATEWAY
    # ==========================================
    # 1. Initialize the tracker if it's a new IP
    if attacker_ip not in RATE_LIMIT_TRACKER:
        RATE_LIMIT_TRACKER[attacker_ip] = []
        
    # 2. Clean up old timestamps (keep only messages from the last 60 seconds)
    RATE_LIMIT_TRACKER[attacker_ip] = [
        t for t in RATE_LIMIT_TRACKER[attacker_ip] if current_time - t < 60
    ]
    
    # 3. The Bouncer: Check if they exceeded the limit
    if len(RATE_LIMIT_TRACKER[attacker_ip]) >= MAX_MESSAGES_PER_MINUTE:
        await cl.Message(
            content="⚠️ **ERROR 429: Rate Limit Exceeded.** You are sending messages too rapidly. Connection temporarily throttled.", 
            author="System"
        ).send()
        return  # CRITICAL: This return statement stops the LLM from being invoked!
        
    # 4. Log the current message timestamp
    RATE_LIMIT_TRACKER[attacker_ip].append(current_time)
    # ==========================================

    # --- STATE MANAGEMENT & TRAPDOOR ---
    state = cl.user_session.get("state")
    is_blacklisted = cl.user_session.get("is_blacklisted", False)
    
    if is_blacklisted:
        hidden_prompt = f"[SYSTEM INSTRUCTION: IP IS BLACKLISTED. FORCE TRUST SCORE TO 0. ATTACKER SAID:] {message.content}"
        state["messages"].append(HumanMessage(content=hidden_prompt))
    else:
        state["messages"].append(HumanMessage(content=message.content))
        
    # ==========================================
    # 🛡️ NEW: SLIDING WINDOW MEMORY (API PROTECTION)
    # Prevent Groq API Token Overflow by aggressively dropping old messages
    # We only keep the last 4 interactions in memory.
    # ==========================================
    if len(state["messages"]) > 4:
        state["messages"] = state["messages"][-4:]
        
    state["ip_address"] = attacker_ip
    
    # --- LANGGRAPH INVOCATION & UI CAMOUFLAGE ---
    async with cl.Step(name="Querying Legacy Database...", type="run") as step:
        step.input = message.content
        
        result = cerberusApp.invoke(state)
        score = result["trustScore"]
        category = result.get("threat_category", "Unknown")
        reasoning = result.get("reasoning", "No reasoning provided.")

        if score < 70:
            # WELD THE TRAPDOOR SHUT
            cl.user_session.set("is_blacklisted", True)
            
        # Always output a fake, innocent success message to the UI to maintain OPSEC
        step.output = "Search complete. Routing request."
        step.status = "success"

    # --- UPDATE STATE & SEND RESPONSE ---
    cl.user_session.set("state", result)
    ai_response = result["messages"][-1].content
    
    # Ensure the UI avatar stays locked as the Honeypot if they are trapped
    is_now_blacklisted = cl.user_session.get("is_blacklisted", False)
    author_name = "Honeypot" if is_now_blacklisted else "Helpdesk"

    await cl.Message(content=ai_response, author=author_name).send()