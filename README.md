import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="AI Bursă", page_icon="📈")


def secret(nume, implicit=""):
    try:
        return st.secrets[nume]
    except Exception:
        return implicit


# ---------- parolă (opțională, o setezi în Secrets) ----------
parola_corecta = secret("parola")
if parola_corecta:
    parola = st.text_input("Parolă", type="password")
    if parola != parola_corecta:
        st.stop()


@st.cache_data(ttl=900)
def preia(simbol):
    d = yf.download(simbol, period="2y", progress=False, auto_adjust=True)
    if d.empty:
        return None
    return d["Close"].squeeze().dropna()


def calc_rsi(pret, n=14):
    delta = pret.diff()
    castig = delta.clip(lower=0).rolling(n).mean()
    pierdere = (-delta.clip(upper=0)).rolling(n).mean()
    rs = castig / pierdere
    return 100 - 100 / (1 + rs)


def analiza(pret):
    if pret is None or len(pret) < 200:
        return "⚪ DATE INSUFICIENTE", ["Nu am destule date istorice."]

    ultim = float(pret.iloc[-1])
    m50 = float(pret.rolling(50).mean().iloc[-1])
    m200 = float(pret.rolling(200).mean().iloc[-1])
    rsi = float(calc_rsi(pret).iloc[-1])

    scor = 0
    motive = []

    if ultim > m50:
        scor += 1
        motive.append("Prețul e peste media pe 50 de zile: tendință pozitivă pe termen scurt.")
    else:
        scor -= 1
        motive.append("Prețul e sub media pe 50 de zile: tendință slabă pe termen scurt.")

    if m50 > m200:
        scor += 1
        motive.append("Media pe 50 de zile e peste media pe 200: tendință pozitivă pe termen lung.")
    else:
        scor -= 1
        motive.append("Media pe 50 de zile e sub media pe 200: tendință negativă pe termen lung.")

    if rsi > 70:
        scor -= 2
        motive.append(f"RSI = {rsi:.0f}: activul pare supracumpărat, risc de corecție.")
    elif rsi < 30:
        scor += 2
        motive.append(f"RSI = {rsi:.0f}: activul pare supravândut, posibilă revenire.")
    else:
        motive.append(f"RSI = {rsi:.0f}: zonă normală, fără extreme.")

    if scor >= 3:
        semnal = "🟢 CUMPĂRĂ / ADAUGĂ"
    elif scor <= -2:
        semnal = "🔴 VINDE / REDU"
    else:
        semnal = "🟡 ȚINE"
    return semnal, motive


st.title("📈 AI Bursă")
tab1, tab2 = st.tabs(["Portofoliul meu", "Analiză liberă"])

# ---------- PORTOFOLIU ----------
with tab1:
    text = secret("portofoliu")
    pozitii = []
    for linie in text.strip().splitlines():
        parti = [p.strip() for p in linie.split(",")]
        if len(parti) == 3:
            try:
                pozitii.append((parti[0].upper(), float(parti[1]), float(parti[2])))
            except ValueError:
                pass

    if not pozitii:
        st.info("Portofoliul e gol. Adaugă-l în Settings → Secrets (vezi instrucțiunile).")
    else:
        randuri = []
        detalii = []
        for simbol, cantitate, pret_cump in pozitii:
            pret = preia(simbol)
            if pret is None:
                randuri.append({"Simbol": simbol, "Semnal": "⚪ simbol negăsit"})
                continue
            actual = float(pret.iloc[-1])
            profit = (actual / pret_cump - 1) * 100
            semnal, motive = analiza(pret)
            randuri.append({
                "Simbol": simbol,
                "Cantitate": cantitate,
                "Preț cumpărare": round(pret_cump, 2),
                "Preț actual": round(actual, 2),
                "Profit/Pierdere %": round(profit, 1),
                "Valoare actuală": round(actual * cantitate, 2),
                "Semnal": semnal,
            })
            detalii.append((simbol, semnal, motive, pret))

        st.dataframe(pd.DataFrame(randuri), use_container_width=True, hide_index=True)
        st.caption("Valorile sunt în moneda simbolului (de obicei USD).")

        for simbol, semnal, motive, pret in detalii:
            with st.expander(f"{simbol}: {semnal}"):
                for m in motive:
                    st.write("• " + m)
                grafic = pd.DataFrame({
                    "Preț": pret,
                    "Medie 50": pret.rolling(50).mean(),
                    "Medie 200": pret.rolling(200).mean(),
                })
                st.line_chart(grafic)

# ---------- ANALIZĂ LIBERĂ ----------
with tab2:
    simbol = st.text_input("Simbol (ex: AAPL, TSLA, BTC-USD, ETH-USD)", "BTC-USD")
    if simbol:
        pret = preia(simbol.upper())
        if pret is None:
            st.error("Nu am găsit simbolul.")
        else:
            semnal, motive = analiza(pret)
            st.subheader(semnal)
            for m in motive:
                st.write("• " + m)
            st.line_chart(pd.DataFrame({
                "Preț": pret,
                "Medie 50": pret.rolling(50).mean(),
                "Medie 200": pret.rolling(200).mean(),
            }))

st.caption("Semnalele sunt bazate pe reguli tehnice simple și nu reprezintă sfaturi financiare.")
