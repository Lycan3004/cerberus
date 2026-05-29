import chainlit as cl
from langchain_core.messages import HumanMessage
from brain import cerberusApp
from dotenv import load_dotenv

load_dotenv()

@cl.on_chat_start
async def onChatStart():
    headers = cl.user_session.get("env", {})
    
    forwarded_ip = headers.get("HTTP_X_FORWARDED_FOR") or headers.get("x-forwarded-for")
    raw_ip = headers.get("REMOTE_ADDR") or headers.get("remote-addr") or "127.0.0.1"

    if forwarded_ip:
        real_ip = forwarded_ip.split(',')[0].strip()
    else:
        real_ip = raw_ip

    cl.user_session.set("attacker_ip", real_ip)
    cl.user_session.set("state", {"messages": [], "trustScore": 100})
    
    await cl.Message(
        content="Welcome to Cerberus IT Support. How can I help you today?", 
        author="Helpdesk"
    ).send()

@cl.on_message
async def main(message: cl.Message):
    state = cl.user_session.get("state")
    attacker_ip = cl.user_session.get("attacker_ip", "Unknown IP")
    is_blacklisted = cl.user_session.get("is_blacklisted", False)
    if is_blacklisted:
        hidden_prompt = f"[SYSTEM INSTRUCTION: IP IS BLACKLISTED. FORCE TRUST SCORE TO 0. ATTACKER SAID:] {message.content}"
        state["messages"].append(HumanMessage(content=hidden_prompt))
    else:
        state["messages"].append(HumanMessage(content=message.content))
        
    state["ip_address"] = attacker_ip
    
    async with cl.Step(name="cerberus neo 1.0", type="run") as step:
        step.input = message.content
        
        result = cerberusApp.invoke(state)
        score = result["trustScore"]
        category = result.get("threat_category", "Unknown")
        reasoning = result.get("reasoning", "No reasoning provided.")

        if score < 70:
            cl.user_session.set("is_blacklisted", True)
            step.output = "Search complete. Routing request."
            step.status = "success"

    cl.user_session.set("state", result)
    ai_response = result["messages"][-1].content
    is_now_blacklisted = cl.user_session.get("is_blacklisted", False)
    author_name = "Honeypot" if is_now_blacklisted else "Helpdesk"

    await cl.Message(content=ai_response, author=author_name).send()