<style>
@keyframes idle-pulse {
    0% { box-shadow: 0 0 15px rgba(0, 86, 59, 0.2); transform: scale(1); }
    50% { box-shadow: 0 0 40px rgba(212, 175, 55, 0.5); transform: scale(1.03); }
    100% { box-shadow: 0 0 15px rgba(0, 86, 59, 0.2); transform: scale(1); }
}
.gemini-title {
    font-family: 'Playfair Display', serif; font-size: 2.8rem; font-weight: 700;
    background: linear-gradient(90deg, #00563B, #D4AF37); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 5px; margin-top: 20px;
}
.gemini-logo-idle {
    border-radius: 50%; animation: idle-pulse 4s ease-in-out infinite; background-color: #080C0A; padding: 10px; object-fit: cover;
}
.gemini-subtitle { color: #64748B; font-family: 'Montserrat', sans-serif; font-size: 1.2rem; font-weight: 300; }
</style>

<div style="text-align: center; margin-top: 15vh; display: flex; flex-direction: column; align-items: center;">
    <img src="/public/cypher.png" width="110" height="110" class="gemini-logo-idle" onerror="this.src='https://cdn-icons-png.flaticon.com/512/2092/2092200.png'">
    <h1 class="gemini-title">Hello, I am Cypher.</h1>
    <p class="gemini-subtitle">Advanced Security Operations & IT Support.</p>
</div>