import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px

# 1. 網頁基礎設定
st.set_page_config(page_title="個人資產智慧紀錄中心", layout="wide")

# 注入自訂麻布風 CSS
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [data-testid="stMarkdownContainer"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    .networth-card {
        background: linear-gradient(135deg, #1e3c72, #2a5298);
        color: white;
        padding: 30px;
        border-radius: 16px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        text-align: center;
        margin-bottom: 25px;
    }
    .networth-label { font-size: 14px; opacity: 0.8; letter-spacing: 1px; text-transform: uppercase; }
    .networth-value { font-size: 40px; font-weight: 700; margin: 10px 0; }
    
    .asset-group-card {
        background: #ffffff;
        border: 1px solid #eef2f5;
        padding: 25px;
        border-radius: 14px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.03);
        margin-bottom: 20px;
    }
    .group-title { font-size: 18px; font-weight: 600; color: #1e293b; margin-bottom: 15px; border-left: 4px solid #3498db; padding-left: 10px; }
    .account-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 12px 0;
        border-bottom: 1px solid #f1f5f9;
    }
    .account-name { font-size: 14px; color: #64748b; }
    .account-value { font-size: 15px; font-weight: 600; color: #0f172a; }
    .debt-color { color: #df4759 !important; }
    </style>
""", unsafe_allow_html=True)

# 2. 初始化 Session State (確保網頁重新整理時，使用者的輸入不會消失)
if "cash_tw" not in st.session_state: st.session_state.cash_tw = 500000.0
if "cash_us" not in st.session_state: st.session_state.cash_us = 3000.0
if "debt_card" not in st.session_state: st.session_state.debt_card = 25000.0

# 預設的股票資產清單
if "stock_df" not in st.session_state:
    st.session_state.stock_df = pd.DataFrame([
        {"股票代號": "2330.TW", "持有股數": 1000},
        {"股票代號": "NVDA", "持有股數": 50},
        {"股票代號": "MSFT", "持有股數": 10}
    ])

# 3. 核心數據抓取（根據使用者在網頁上的 Input 動態執行）
def calculate_assets(stock_dataframe, cash_twd, cash_usd, debt):
    try:
        # 抓取即時匯率
        usdtwd = yf.Ticker("TWD=X")
        rate = usdtwd.history(period="1d")['Close'].iloc[-1]
    except:
        rate = 32.0 # 萬一網路斷線的預設防呆匯率
        
    total_stock_twd = 0
    calculated_stocks = []
    
    # 遍歷網頁表格內使用者輸入的每一行股票
    for index, row in stock_dataframe.iterrows():
        ticker = str(row["股票代號"]).strip().upper()
        shares = row["持有股數"]
        
        if not ticker or shares <= 0:
            continue
            
        try:
            # 即時連線抓取該代號股價
            stock = yf.Ticker(ticker)
            current_price = stock.history(period="1d")['Close'].iloc[-1]
            
            # 判斷台股美股並換算 TWD
            if ".TW" in ticker:
                val_twd = current_price * shares
            else:
                val_twd = current_price * shares * rate
                
            total_stock_twd += val_twd
            calculated_stocks.append({
                "資產名稱": ticker, 
                "價值 (TWD)": round(val_twd), 
                "類型": "證券股票",
                "詳細資訊": f"{shares:,.0f} 股 | 現價: {current_price:.2f}"
            })
        except:
            # 如果使用者輸入了查不到的代號，防呆不讓程式崩潰
            calculated_stocks.append({
                "資產名稱": f"{ticker} (代號錯誤或無數據)", 
                "價值 (TWD)": 0, 
                "類型": "錯誤",
                "詳細資訊": "無法抓取數據"
            })
            
    total_cash_twd = cash_twd + (cash_usd * rate)
    net_worth = total_cash_twd + total_stock_twd - debt
    
    return rate, calculated_stocks, total_cash_twd, total_stock_twd, net_worth

# ---- 主畫面 UI 配置 ----
st.title("💼 互動式個人資產智慧儀表板")
st.markdown("直接在下方的編輯區修改您的資產、負債或股票庫存，上方的圖表與總資產將會**動態即時重算**。")
st.markdown("---")

# 建立左右兩大排版區塊
col_input, col_display = st.columns([1.1, 1])

with col_input:
    st.markdown('<div class="asset-group-card"><div class="group-title">✏️ 網頁即時資料輸入區</div>', unsafe_allow_html=True)
    
    # 現金與負債輸入
    c_tw = st.number_input("新台幣現金餘額 (TWD)", value=st.session_state.cash_tw, step=10000.0)
    c_us = st.number_input("美金帳戶餘額 (USD)", value=st.session_state.cash_us, step=500.0)
    d_card = st.number_input("信用卡未結帳總額 (TWD)", value=st.session_state.debt_card, step=1000.0)
    
    st.markdown("<br>**📈 證券股票持股明細編輯（可自由自由新增/刪除列）**", unsafe_allow_html=True)
    # 🌟 殺手級元件：讓網頁直接變成可互動編輯的 Excel 表格
    edited_stock_df = st.data_editor(
        st.session_state.stock_df,
        num_rows="dynamic", # 允許使用者動態自由增加、刪除行數！
        use_container_width=True,
        column_config={
            "股票代號": st.column_config.TextColumn("股票代號 (例如: 2330.TW 或 NVDA)", required=True),
            "持有股數": st.column_config.NumberColumn("持有股數", min_value=1, step=1, required=True)
        }
    )
    # 儲存最新的輸入狀態
    st.session_state.stock_df = edited_stock_df
    st.markdown('</div>', unsafe_allow_html=True)

# 觸發動態計算
with st.spinner("正在根據您的輸入重新計算最新資產..."):
    rate, stock_list, total_cash, total_stocks, net_worth = calculate_assets(edited_stock_df, c_tw, c_us, d_card)

with col_display:
    # 頂部大卡片：動態顯示總淨資產
    st.markdown(f"""
        <div class="networth-card">
            <div class="networth-label">目前個人總淨資產 (Net Worth)</div>
            <div class="networth-value">${net_worth:,.0f} TWD</div>
            <div style="font-size: 13px; opacity: 0.7;">即時換算美金匯率：{rate:.2f}</div>
        </div>
    """, unsafe_allow_html=True)
    
    # 麻布風帳戶明細呈現
    # 區塊一：流動資產
    st.markdown(f"""
        <div class="asset-group-card">
            <div class="group-title">📱 流動現金支付 (${total_cash:,.0f})</div>
            <div class="account-item"><div class="account-name">新台幣現金</div><div class="account-value">${c_tw:,.0f} TWD</div></div>
            <div class="account-item"><div class="account-name">美金資產 (換算後)</div><div class="account-value">${c_us * rate:,.0f} TWD <span style='font-size:12px; color:#94a3b8;'>(${c_us:,.0f} USD)</span></div></div>
        </div>
    """, unsafe_allow_html=True)
    
    # 區塊二：證券資產（動態生成）
    stock_items_html = "".join([
        f'<div class="account-item"><div class="account-name">{s["資產名稱"]} <span style="font-size:12px; color:#94a3b8;">({s["詳細資訊"]})</span></div><div class="account-value">${s["價值 (TWD)"]:,.0f} TWD</div></div>'
        for s in stock_list
    ])
    st.markdown(f"""
        <div class="asset-group-card">
            <div class="group-title">📈 證券與投資 (${total_stocks:,.0f})</div>
            {stock_items_html if stock_items_html else '<div class="account-item" style="color:#94a3b8;">目前無持有股票</div>'}
        </div>
    """, unsafe_allow_html=True)

    # 區塊三：負債
    st.markdown(f"""
        <div class="asset-group-card">
            <div class="group-title" style="border-left-color: #df4759;">💳 未結負債 (-${d_card:,.0f})</div>
            <div class="account-item"><div class="account-name">信用卡未結帳款</div><div class="account-value debt-color">-${d_card:,.0f} TWD</div></div>
        </div>
    """, unsafe_allow_html=True)

    # 圓餅圖動態連動
    df_pie = pd.DataFrame([
        {"資產": "流動現金", "金額": total_cash},
        {"資產": "證券股票", "金額": total_stocks}
    ])
    fig = px.pie(df_pie, values="金額", names="資產", hole=0.5, color_discrete_sequence=["#2ecc71", "#3498db"])
    fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=250, showlegend=True)
    st.plotly_chart(fig, use_container_width=True)