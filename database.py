import os
from supabase import create_client
import requests

def logAlert(message: str, score: int, category: str, reasoning: str, ip_address: str):
    """Logs a security event to Supabase and fires a live Discord SOC alert."""
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    discord_url = os.getenv("DISCORD_WEBHOOK_URL")

    # 1. LOG TO DATABASE
    try:
        if supabase_url and supabase_key:
            supabase = create_client(supabase_url, supabase_key)
            data = {
                "threat_message": message, 
                "trust_score": score,
                "threat_category": category,
                "reasoning": reasoning,
                "ip_address": ip_address  
            }
            supabase.table("alerts").insert(data).execute()
    except Exception as e:
        print(f"Database logging failed: {e}")

    # 2. FIRE ACTIVE SOC ALERT TO DISCORD
    try:
        if discord_url:
            # We use Discord 'embeds' to make the alert look like a real cyber threat warning
            alert_payload = {
                "username": "Cerberus SOC",
                "avatar_url": "https://cdn-icons-png.flaticon.com/512/2092/2092200.png",
                "embeds": [{
                    "title": "🚨 ACTIVE THREAT INTERCEPTED",
                    "color": 16711680, # Red color hex code converted to integer
                    "fields": [
                        {"name": "Attacker IP", "value": f"`{ip_address}`", "inline": True},
                        {"name": "Trust Score", "value": f"`{score}/100`", "inline": True},
                        {"name": "Attack Category", "value": f"**{category}**", "inline": False},
                        {"name": "Intercepted Message", "value": f"*{message}*", "inline": False},
                        {"name": "Sentinel AI Reasoning", "value": reasoning, "inline": False}
                    ],
                    "footer": {"text": "Cerberus Active Defense & Deception Architecture"}
                }]
            }
            requests.post(discord_url, json=alert_payload)
    except Exception as e:
        print(f"Discord webhook failed: {e}")