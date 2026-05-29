import os
from supabase import create_client

def logAlert(message: str, score: int, category: str, reasoning: str, ip_address: str):
    """Silently logs a security event and attacker IP to Supabase."""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    
    if not url or not key or url == "your_supabase_url_here":
        print(f"🚨 [SILENT ALERT] IP: {ip_address} | Type: {category} | Msg: {message}")
        return

    try:
        supabase = create_client(url, key)
        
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