import os
import streamlit as st
import pandas as pd
import plotly.express as px
from supabase import create_client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Cerberus SOC Dashboard",
    page_icon="🛡️",
    layout="wide"
)

# --- ADVANCED CSS INJECTION (DARK COMMAND CENTER) ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;600&family=Playfair+Display:wght@700&display=swap');

    /* Global Typography */
    html, body, [class*="css"] { font-family: 'Montserrat', sans-serif; }
    h1, h2, h3 { font-family: 'Playfair Display', serif !important; color: #FDFBF7 !important; }
    
    /* Brand Header with subtle Gold Glow */
    .brand-title {
        color: #D4AF37 !important;
        font-family: 'Playfair Display', serif !important;
        font-size: 38px;
        font-weight: 700;
        text-shadow: 0px 0px 15px rgba(212, 175, 55, 0.2);
        margin-top: 15px;
    }

    /* Premium Metric Cards */
    .metric-card {
        background: linear-gradient(145deg, #004A33, #002B1E);
        padding: 25px;
        border-radius: 12px;
        border: 1px solid rgba(212, 175, 55, 0.3); /* Gold border */
        box-shadow: 0 8px 32px 0 rgba(0, 86, 59, 0.4); /* Castleton Green glow */
        text-align: center;
        margin-bottom: 20px;
        transition: transform 0.2s ease-in-out;
    }
    .metric-card:hover {
        transform: translateY(-5px);
        border: 1px solid rgba(212, 175, 55, 0.6);
    }
    
    /* Card Typography */
    .metric-value {
        font-size: 48px;
        font-family: 'Playfair Display', serif;
        color: #D4AF37; /* Gold */
        margin: 10px 0;
        line-height: 1;
        text-shadow: 0px 2px 4px rgba(0,0,0,0.5);
    }
    .metric-label {
        color: #A7F3D0; /* Light Mint Green */
        font-size: 13px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 2px;
    }
    .metric-delta {
        color: #FDFBF7;
        font-size: 12px;
        margin-top: 8px;
        opacity: 0.8;
    }
    
    /* Elegant Dividers */
    hr { border-color: #D4AF37; opacity: 0.15; margin: 30px 0; }
    </style>
""", unsafe_allow_html=True)

# --- BRANDING & HEADER ---
header_col1, header_col2 = st.columns([1, 15])
with header_col1:
    st.image("cerberus.png", width=80) 
with header_col2:
    st.markdown('<div class="brand-title">CERBERUS ACTIVE DEFENSE</div>', unsafe_allow_html=True)
    st.markdown("<p style='color: #94A3B8; font-size: 16px; margin-top: -10px;'>LIVE THREAT TELEMETRY & DECEPTION LOGS</p>", unsafe_allow_html=True)

st.write("---")

# --- SUPABASE CONNECTION ---
@st.cache_resource
def init_supabase():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        st.error("Missing Supabase Variables.")
        st.stop()
    return create_client(url, key)

supabase = init_supabase()

def fetch_security_logs():
    try:
        response = supabase.table("alerts").select("*").order("created_at", desc=True).limit(100).execute()
        return pd.DataFrame(response.data)
    except Exception as e:
        st.error(f"Database error: {e}")
        return pd.DataFrame()

# --- LOAD LIVE DATA ---
df = fetch_security_logs()

if df.empty:
    st.info("No security anomalies detected yet. Monitoring network traffic...")
else:
    # --- SECTION 1: TOP LEVEL METRICS ---
    total_attacks = len(df)
    unique_attackers = df['ip_address'].nunique() if 'ip_address' in df.columns else "N/A"
    avg_trust_score = int(df['trust_score'].mean())
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Total Thwarted Attacks</div>
                <div class="metric-value">{total_attacks}</div>
                <div class="metric-delta">✦ {total_attacks} Incidents Mitigated</div>
            </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Unique Rogue IPs</div>
                <div class="metric-value">{unique_attackers}</div>
                <div class="metric-delta">✦ Network Isolation Active</div>
            </div>
        """, unsafe_allow_html=True)
        
    with col3:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Average Trust Score</div>
                <div class="metric-value">{avg_trust_score}<span style="font-size: 24px; color: #94A3B8;">/100</span></div>
                <div class="metric-delta" style="color: #F87171;">⚠️ Threat Baseline Exceeded</div>
            </div>
        """, unsafe_allow_html=True)

    st.write("---")

    # --- SECTION 2: GRAPHICAL ANALYTICS ---
    chart_col1, chart_col2 = st.columns(2)
    
    # Updated color palette for dark mode visibility
    chart_colors = ['#D4AF37', '#00A86B', '#14B8A6', '#FBBF24', '#F87171']

    with chart_col1:
        st.markdown("### Attack Vectors by Category")
        category_counts = df['threat_category'].value_counts().reset_index()
        category_counts.columns = ['Category', 'Count']
        
        fig_pie = px.pie(category_counts, values='Count', names='Category', hole=0.6, color_discrete_sequence=chart_colors)
        fig_pie.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Montserrat", color="#E2E8F0"),
            showlegend=True,
            margin=dict(t=20, b=20, l=20, r=20)
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with chart_col2:
        st.markdown("### Attacker Risk Profiles")
        # Using Gold for the histogram bars to pop against the dark background
        fig_hist = px.histogram(df, x="trust_score", nbins=10, color_discrete_sequence=['#D4AF37'])
        fig_hist.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Montserrat", color="#E2E8F0"),
            xaxis_title="Assigned Trust Score",
            yaxis_title="Frequency",
            xaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.05)'),
            yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.05)'),
            margin=dict(t=20, b=20, l=20, r=20)
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    st.write("---")

    # --- SECTION 3: RAW INCIDENT LOGS ---
    st.markdown("### Live Threat Intelligence Feed")
    
    cols_to_display = ['created_at']
    if 'ip_address' in df.columns: cols_to_display.append('ip_address')
    cols_to_display.extend(['threat_category', 'trust_score', 'threat_message', 'reasoning'])
    
    display_df = df[cols_to_display].copy()
    display_df.columns = ['Timestamp', 'Attacker IP', 'Attack Type', 'Trust Score', 'Intercepted Message', 'Sentinel Reasoning'] if 'ip_address' in df.columns else ['Timestamp', 'Attack Type', 'Trust Score', 'Intercepted Message', 'Sentinel Reasoning']
    
    st.dataframe(
        display_df,
        column_config={
            "Timestamp": st.column_config.DatetimeColumn("Timestamp", format="D MMM YYYY, HH:mm:ss"),
            "Trust Score": st.column_config.NumberColumn("Score", format="%d/100")
        },
        use_container_width=True,
        hide_index=True
    )

# --- REFRESH BUTTON ---
st.markdown("<br>", unsafe_allow_html=True)
if st.button("🔄 Refresh"):
    st.rerun()