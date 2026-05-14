import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

# --- CONFIGURATION ---
st.set_page_config(page_title="Indian Stock Live Dashboard", layout="wide")

# Full list of 161 symbols
STOCK_MAP = {
    'Adani Energy Solutions': 'ADANIENSOL.NS', 'Adani Green Energy': 'ADANIGREEN.NS',
    'ADANI PORTS AND SPECIAL': 'ADANIPORTS.NS', 'Adani Power': 'ADANIPOWER.NS',
    'Adani Total Gas': 'ATGL.NS', 'Alkem Laboratories': 'ALKEM.NS',
    'Ambuja Cements': 'AMBUJACEM.NS', 'Apollo Micro Systems': 'APOLLO.NS',
    'Ashok Leyland': 'ASHOKLEY.NS', 'Avenue Supermarts': 'DMART.NS',
    'Berger Paints India': 'BERGEPAINT.NS', 'Bharat Electronics': 'BEL.NS',
    'Bharat Heavy Electricals': 'BHEL.NS', 'Borosil Renewables': 'BORORENEW.NS',
    'Central Depository Services': 'CDSL.NS', 'Coal India': 'COALINDIA.NS',
    'Cochin Shipyard': 'COCHINSHIP.NS', 'DLF': 'DLF.NS',
    'Equitas Small Finance Bank': 'EQUITASBNK.NS', 'Exide Industries': 'EXIDEIND.NS',
    'GAIL (India)': 'GAIL.NS', 'GMR Airports': 'GMRAIRPORT.NS',
    'Gabriel India': 'GABRIEL.NS', 'Genus Power Infrastructure': 'GENUSPOWER.NS',
    'Godrej Properties': 'GODREJPROP.NS', 'Groww Nifty EV & New Age Automotive ETF': 'GROWWEV.NS',
    'HBL Engineering': 'HBLENGINE.NS', 'HDFC Asset Management': 'HDFCAMC.NS',
    'HDFC Life Insurance Company': 'HDFCLIFE.NS', 'HDFC NIFTY Midcap 150 ETF': 'HDFCMID150.NS',
    'HDFC NIFTY Smallcap 250 ETF': 'HDFCSML250.NS', 'HDFC NIFTY100 Quality 30 ETF': 'HDFCQUAL.NS',
    'Himadri Speciality Chemical': 'HSCL.NS', 'Hindustan Copper': 'HINDCOPPER.NS',
    'Housing & Urban Development Corp': 'HUDCO.NS', 'IIFL Securities': 'IIFL.NS',
    'IRB Infrastructure Developers': 'IRB.NS', 'ITC': 'ITC.NS',
    'Ideaforge Technology': 'IDEAFORGE.NS', 'Indian Hotels': 'INDHOTEL.NS',
    'Indian Railway Finance Corp': 'IRFC.NS', 'Infosys': 'INFY.NS',
    'Ircon International': 'IRCON.NS', 'JBM Auto': 'JBMA.NS',
    'JSW Energy': 'JSWENERGY.NS', 'Jaiprakash Power Ventures': 'JPPOWER.NS',
    'Jupiter Wagons': 'JWL.NS', 'Latent View Analytics': 'LATENTVIEW.NS',
    'MIC Electronics': 'MICEL.NS', 'Mahindra & Mahindra': 'M&M.NS',
    'Mazagon Dock Shipbuilders': 'MAZDOCK.NS', 'Mirae Asset Hang Seng TECH ETF': 'MAHKTECH.NS',
    'Mirae Asset NYSE FANG+ ETF': 'MAFANG.NS', 'Motherson Sumi Wiring India': 'MSUMI.NS',
    'Motilal Oswal MOST Shares M50 ETF': 'MOM50.NS', 'Motilal Oswal MOST Shares NASDAQ 100 ETF': 'MON100.NS',
    'NBCC (India)': 'NBCC.NS', 'NHPC': 'NHPC.NS', 'NTPC': 'NTPC.NS',
    'National Aluminium Co': 'NATIONALUM.NS', 'National Fertilizers': 'NFL.NS',
    'Nippon India ETF Hang Seng BeES': 'HNGSNGBEES.NS', 'Nippon India ETF PSU Bank BeES': 'PSUBNKBEES.NS',
    'Nippon India Nifty Auto ETF': 'AUTOBEES.NS', 'Oil India': 'OIL.NS',
    'Paras Defence and Space Technologies': 'PARAS.NS', 'Power Finance Corporation': 'PFC.NS',
    'Power Grid Corporation of India': 'POWERGRID.NS', 'Prestige Estates Projects': 'PRESTIGE.NS',
    'R Systems International': 'RSYSTEMS.NS', 'Railtel Corporation of India': 'RAILTEL.NS',
    'SBI Cards and Payment Services': 'SBICARD.NS', 'SJVN': 'SJVN.NS',
    'Samvardhana Motherson International': 'MOTHERSON.NS', 'SBI BANK': 'SBIN.NS',
    'Sona BLW Precision Forgings': 'SONACOMS.NS', 'State Bank of India': 'SBIN.NS',
    'Sterlite Technologies': 'STLTECH.NS', 'TD Power Systems': 'TDPOWERSYS.NS',
    'Tanla Platforms': 'TANLA.NS', 'Tata Gold Exchange Traded Fund': 'TATAGOLD.NS',
    'Tata Motors Passenger Vehicles': 'TMPV.NS', 'Tata Motors Cmmercial Vehicles': 'TMCV.NS',
    'Tata Power Company': 'TATAPOWER.NS', 'Tata Silver Exchange Traded Fund': 'TATSILV.NS',
    'Tata Steel': 'TATASTEEL.NS', 'The Indian Hotels Company': 'INDHOTEL.NS',
    'The South Indian Bank': 'SOUTHBANK.NS', 'UNO Minda': 'UNOMINDA.NS',
    'Zen Technologies': 'ZENTEC.NS', 'Reliance Industries': 'RELIANCE.NS',
    'Olectra Grentech': 'OLECTRA.NS', 'Amar Raja energy': 'ARE&M.NS',
    'HDFC Bank': 'HDFCBANK.NS', 'KPIT': 'KPITTECH.NS',
    'TENLA Platform': 'TANLA.NS', 'TEJAS Networks': 'TEJASNET.NS',
    'NALCO': 'NATIONALUM.NS', 'BHEL': 'BHEL.NS',
    'Praj industries': 'PRAJIND.NS', 'Happiest mind': 'HAPPSTMNDS.NS',
    'Afcons infra': 'AFCONS.NS', 'TATA Capital': 'TATACAP.NS',
    'ONGC': 'ONGC.NS', 'RVNL': 'RVNL.NS',
    'NIFTYBEES': 'NIFTYBEES.NS', 'JIO FINANALS': 'JIOFIN.NS',
    'Bndhan banks': 'BANDHANBNK.NS', 'EPACK PREFAB TECHNO': 'EPACK.NS',
    'WIPRO': 'WIPRO.NS', 'GROWW': 'GROWWEV.NS',
    'SAIL': 'SAIL.NS', 'HDFC': 'HDFCBANK.NS',
    'HDFCSML250': 'HDFCSML250.NS', 'ASHOK BUILDCON': 'ASHOKA.NS',
    'INDIAN RENEWAL ENERGY': 'IREDA.NS', 'IRFC': 'IRFC.NS',
    'EMBASSY DEVELOPMENT': 'EMBDL.NS', 'IDFC first bank': 'IDFCFIRSTB.NS',
    'MOM 100': 'MON100.NS', 'IFCI': 'IFCI.NS',
    'UJJAVAN SMALL FINANCE BANK': 'UJJIVANSFB.NS', 'RATTAN INDIA ENTR': 'RTNINDIA.NS',
    'NIPPON INDIA ETF IT': 'ITBEES.NS', 'STL NETWORK': 'STLTECH.NS',
    'MAHKTECH': 'MAHKTECH.NS', 'NCC': 'NCC.NS',
    'Green panel industry': 'GREENPANEL.NS', 'AKUM DRUGS': 'AKUMS.NS',
    'ORIENT TECHNOLOGY': 'ORIENTTECH.NS', 'AEROFLEX INDUSTRIES': 'AEROFLEX.NS',
    'responsive industries': 'RESPONIND.NS', 'Lodha developer': 'LODHA.NS',
    'sakti pumps': 'SHAKTIPUMP.NS', 'rolex ring': 'ROLEXRINGS.NS',
    'PATEL ENGG': 'PATELENG.NS', 'PC JWELLERS': 'PCJEWELLER.NS',
    'CUPID': 'CUPID.NS', 'AB INFRABUILD': 'ABINFRA.NS',
    'CAMS': 'CAMS.NS', 'IRCTC': 'IRCTC.NS',
    'SUZLON ENERGY': 'SUZLON.NS', 'SURLA VINEYARD': 'SULA.NS',
    'OLA ELECTRIC': 'OLAELEC.NS', 'ETERNAL': 'ETERNAL.NS',
    'KELTON TECH': 'KELLTONTEC.NS', 'TEXMACO RAIL': 'TEXRAIL.NS',
    'HFCL': 'HFCL.NS', 'MOSCHIP': 'MOSCHIP.NS',
    'BAJAJ HOUSING FINANCE': 'BAJAJHFL.NS', 'WAREE REN': 'WAAREERTL.NS',
    'NSDL': 'NSDL.BO', 'ANANT RAJ': 'ANANTRAJ.NS',
    'SPEL SEMI CONDUCTOR': 'SPELS.BO', 'MEESHO': 'MEESHO.NS', 'INFOSYS':'INFY.NS',
    'BLS -E Service': 'BLSE.NS', 'BHARAT Coking coal': 'BHARATCOAL.NS'
}

@st.cache_data(ttl=600)
def fetch_data(stocks_dict):
    symbols = list(stocks_dict.values())
    data = yf.download(symbols, period="1y", group_by='ticker', progress=False)
    
    rows = []
    for name, sym in stocks_dict.items():
        try:
            hist = data[sym].dropna()
            if len(hist) < 2: continue
            
            curr_price = float(hist['Close'].iloc[-1])
            prev_close = float(hist['Close'].iloc[-2])
            
            # Day, Week, Month prices
            week_price = float(hist['Close'].iloc[-6]) if len(hist) >= 6 else float(hist['Close'].iloc[0])
            month_price = float(hist['Close'].iloc[-22]) if len(hist) >= 22 else float(hist['Close'].iloc[0])
            
            # Highs and Lows
            day_high = float(hist['High'].iloc[-1])
            day_low = float(hist['Low'].iloc[-1])
            high_52w = float(hist['High'].max())
            low_52w = float(hist['Low'].min())
            
            # Calculations
            day_change = ((curr_price - prev_close) / prev_close) * 100
            week_change = ((curr_price - week_price) / week_price) * 100
            month_change = ((curr_price - month_price) / month_price) * 100
            dist_from_52wh = ((high_52w - curr_price) / high_52w) * 100
            
            rows.append({
                'Stock Name': name,
                'Symbol': sym,
                'Current Price': round(curr_price, 2),
                'Day Change %': round(day_change, 2),
                'Week Change %': round(week_change, 2),
                'Month Change %': round(month_change, 2),
                'Day High': round(day_high, 2),
                'Day Low': round(day_low, 2),
                '52W High': round(high_52w, 2),
                '52W Low': round(low_52w, 2),
                '% Down from 52W High': round(dist_from_52wh, 2)
            })
        except:
            continue
    return pd.DataFrame(rows)

st.title("📊 Indian Stock Market Master Dashboard")

with st.spinner("Updating Live Prices..."):
    df = fetch_data(STOCK_MAP)

# --- SIDEBAR FILTERS ---
st.sidebar.header("Advanced Filters")
filter_val = st.sidebar.selectbox("Filter by 52W Proximity", [
    "All Stocks", "10% Down from 52W High", "20% Down from 52W High", "30% Down from 52W High", "Near 52W Low"
])

if "Down from 52W High" in filter_val:
    pct = int(filter_val.split("%")[0])
    df = df[df['% Down from 52W High'] >= pct]
elif filter_val == "Near 52W Low":
    df = df[df['Current Price'] <= df['52W Low'] * 1.02]

# --- MAIN TABLE ---
st.metric("Total Stocks Monitored", len(df))

change_cols = ['Day Change %', 'Week Change %', 'Month Change %']

st.dataframe(
    df.style.background_gradient(subset=change_cols, cmap='RdYlGn')
            .format({
                'Current Price': '{:.2f}', 
                'Day Change %': '{:.2f}%', 
                'Week Change %': '{:.2f}%', 
                'Month Change %': '{:.2f}%',
                'Day High': '{:.2f}',
                'Day Low': '{:.2f}',
                '52W High': '{:.2f}',
                '52W Low': '{:.2f}',
                '% Down from 52W High': '{:.2f}%'
            }),
    use_container_width=True,
    height=800
)

st.info("💡 Pro-Tip: You can sort by clicking any column header. Try sorting by '% Down from 52W High' to find breakout or value opportunities.")