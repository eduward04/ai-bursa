import streamlit as st
import yfinance as yf

st.title("AI Bursă - analiză simplă")

simbol = st.text_input("Simbol (ex: AAPL, TSLA, BTC-USD, ETH-USD)", "BTC-USD")

if simbol:
    date = yf.download(simbol, period="1y", progress=False)
    if date.empty:
        st.error("Nu am găsit simbolul.")
    else:
        pret = date["Close"].squeeze()
        st.line_chart(pret)
        st.write("Ultimul preț:", round(float(pret.iloc[-1]), 2))
      
