#!/usr/bin/env python3
import asyncio
import json
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
from dotenv import load_dotenv

from database.portfolio_db import PortfolioDatabase
from utils.greeks import BlackScholesGreeks

load_dotenv()

# Initialize MCP server
app = Server("indiaquant-mcp")
portfolio_db = PortfolioDatabase()

# Market data functions
def get_live_price(symbol: str) -> dict:
    """Get live stock price"""
    try:
        ticker_symbol = f"{symbol}.NS"
        df = yf.download(ticker_symbol, period="5d", progress=False, show_errors=False)
        if df.empty:
            return {"error": "No data available"}
        
        current = float(df['Close'].iloc[-1])
        prev = float(df['Close'].iloc[-2]) if len(df) > 1 else current
        change = current - prev
        change_pct = (change / prev) * 100 if prev != 0 else 0
        
        return {
            "symbol": symbol,
            "price": round(current, 2),
            "change": round(change, 2),
            "changePercent": round(change_pct, 2),
            "volume": int(df['Volume'].iloc[-1]),
            "high": round(float(df['High'].iloc[-1]), 2),
            "low": round(float(df['Low'].iloc[-1]), 2)
        }
    except Exception as e:
        return {"error": str(e)}

def get_options_chain(symbol: str = "^NSEI") -> dict:
    """Get options chain data with max pain"""
    try:
        ticker = yf.Ticker(symbol)
        expirations = ticker.options
        if not expirations:
            return {"error": "No options data"}
        
        expiry = expirations[0]
        opt_chain = ticker.option_chain(expiry)
        
        strikes = []
        for _, call in opt_chain.calls.head(10).iterrows():
            strike = call['strike']
            put = opt_chain.puts[opt_chain.puts['strike'] == strike]
            if not put.empty:
                put = put.iloc[0]
                strikes.append({
                    "strike": int(strike),
                    "call_oi": int(call.get('openInterest', 0)),
                    "call_ltp": float(call.get('lastPrice', 0)),
                    "put_oi": int(put.get('openInterest', 0)),
                    "put_ltp": float(put.get('lastPrice', 0))
                })
        
        max_pain = BlackScholesGreeks.calculate_max_pain(strikes) if strikes else None
        
        return {"expiry": expiry, "strikes": strikes, "max_pain": max_pain}
    except Exception as e:
        return {"error": str(e)}

def analyze_sentiment(symbol: str) -> dict:
    """Analyze news sentiment"""
    api_key = os.getenv('NEWS_API_KEY', '')
    if not api_key:
        return {"score": 0.5, "signal": "NEUTRAL", "message": "No API key"}
    
    try:
        import requests
        response = requests.get(
            "https://newsapi.org/v2/everything",
            params={'q': f"{symbol} stock", 'apiKey': api_key, 'pageSize': 5},
            timeout=5
        )
        if response.status_code == 200:
            articles = response.json().get('articles', [])
            if articles:
                # Simple sentiment scoring
                positive_words = ['growth', 'profit', 'gain', 'bullish', 'buy']
                negative_words = ['loss', 'fall', 'bearish', 'sell', 'decline']
                
                total_score = 0
                for article in articles:
                    text = (article.get('title', '') + ' ' + article.get('description', '')).lower()
                    pos = sum(1 for w in positive_words if w in text)
                    neg = sum(1 for w in negative_words if w in text)
                    total_score += (pos - neg)
                
                avg_score = 0.5 + (total_score / (len(articles) * 10))
                avg_score = max(0, min(1, avg_score))
                
                signal = "POSITIVE" if avg_score > 0.6 else "NEGATIVE" if avg_score < 0.4 else "NEUTRAL"
                return {"score": round(avg_score, 2), "signal": signal, "articles": len(articles)}
        
        return {"score": 0.5, "signal": "NEUTRAL"}
    except Exception as e:
        return {"error": str(e)}

def generate_signal(symbol: str) -> dict:
    """Generate trade signal with RSI, MACD, Bollinger Bands"""
    try:
        ticker_symbol = f"{symbol}.NS"
        df = yf.download(ticker_symbol, period="3mo", progress=False, show_errors=False)
        if df.empty or len(df) < 30:
            return {"error": "Insufficient data"}
        
        close = df['Close']
        
        # RSI
        delta = close.diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = -delta.where(delta < 0, 0).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        current_rsi = rsi.iloc[-1]
        
        # MACD
        ema12 = close.ewm(span=12).mean()
        ema26 = close.ewm(span=26).mean()
        macd_line = ema12 - ema26
        signal_line = macd_line.ewm(span=9).mean()
        macd_current = macd_line.iloc[-1]
        signal_current = signal_line.iloc[-1]
        
        # Bollinger Bands
        sma = close.rolling(20).mean()
        std = close.rolling(20).std()
        upper_band = sma + (std * 2)
        lower_band = sma - (std * 2)
        current_price = close.iloc[-1]
        
        # Generate signal with multi-factor scoring
        score = 0
        if current_rsi < 30:
            score += 30
        elif current_rsi > 70:
            score -= 30
        
        if macd_current > signal_current:
            score += 25
        else:
            score -= 25
        
        if current_price < lower_band.iloc[-1]:
            score += 20
        elif current_price > upper_band.iloc[-1]:
            score -= 20
        
        signal = "BUY" if score >= 20 else "SELL" if score <= -20 else "HOLD"
        confidence = min(50 + abs(score), 95)
        
        return {
            "symbol": symbol,
            "signal": signal,
            "confidence": int(confidence),
            "rsi": round(current_rsi, 1),
            "macd": "Bullish" if macd_current > signal_current else "Bearish",
            "bb_position": "Below" if current_price < lower_band.iloc[-1] else "Above" if current_price > upper_band.iloc[-1] else "Within"
        }
    except Exception as e:
        return {"error": str(e)}

def calculate_greeks(symbol: str, strike: int, option_type: str = "call") -> dict:
    """Calculate Black-Scholes Greeks from scratch"""
    try:
        ticker_symbol = "^NSEI" if symbol == "NIFTY" else f"{symbol}.NS"
        df = yf.download(ticker_symbol, period="1d", progress=False, show_errors=False)
        if df.empty:
            return {"error": "No price data"}
        
        S = float(df['Close'].iloc[-1])
        K = strike
        T = 30/365
        r = 0.065
        sigma = 0.15
        
        greeks = BlackScholesGreeks.calculate_greeks(S, K, T, r, sigma, option_type)
        return greeks
    except Exception as e:
        return {"error": str(e)}

def get_portfolio_pnl() -> dict:
    """Get portfolio P&L with real live data"""
    try:
        positions = portfolio_db.get_positions()
        cash_balance = portfolio_db.get_cash_balance()
        
        total_invested = 0
        total_current = 0
        position_details = []
        
        for pos in positions:
            price_data = get_live_price(pos['symbol'])
            if "error" not in price_data:
                current_price = price_data['price']
                invested = pos['avgPrice'] * pos['qty']
                current_value = current_price * pos['qty']
                pnl = current_value - invested
                
                total_invested += invested
                total_current += current_value
                
                position_details.append({
                    "symbol": pos['symbol'],
                    "qty": pos['qty'],
                    "avgPrice": pos['avgPrice'],
                    "currentPrice": current_price,
                    "pnl": round(pnl, 2),
                    "pnlPercent": round((pnl/invested)*100, 2) if invested > 0 else 0
                })
        
        total_pnl = total_current - total_invested
        
        return {
            "totalInvested": round(total_invested, 2),
            "currentValue": round(total_current, 2),
            "totalPnL": round(total_pnl, 2),
            "pnlPercent": round((total_pnl/total_invested)*100, 2) if total_invested > 0 else 0,
            "cashBalance": cash_balance,
            "positions": position_details
        }
    except Exception as e:
        return {"error": str(e)}

def place_virtual_trade(symbol: str, qty: int, side: str) -> dict:
    """Place virtual trade with SQLite persistence"""
    try:
        price_data = get_live_price(symbol)
        if "error" in price_data:
            return price_data
        
        order_id = f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Place order in database
        result = portfolio_db.place_order(order_id, symbol, side, qty, price_data['price'])
        
        if result['status'] == 'EXECUTED':
            # Update position
            portfolio_db.add_position(symbol, qty, price_data['price'], side)
        
        return {
            "order_id": order_id,
            "symbol": symbol,
            "qty": qty,
            "side": side,
            "price": price_data['price'],
            "status": result['status']
        }
    except Exception as e:
        return {"error": str(e)}

def detect_unusual_activity(symbol: str = "^NSEI") -> dict:
    """Detect unusual options activity"""
    try:
        chain = get_options_chain(symbol)
        if "error" in chain:
            return chain
        
        alerts = []
        for strike in chain.get('strikes', []):
            if strike['call_oi'] > 1000000:
                alerts.append({
                    "strike": strike['strike'],
                    "type": "High Call OI",
                    "value": strike['call_oi']
                })
        
        return {"alerts": alerts, "count": len(alerts)}
    except Exception as e:
        return {"error": str(e)}

def scan_market(criteria: dict = None) -> dict:
    """Scan market for stocks"""
    symbols = ["RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK"]
    results = []
    
    for symbol in symbols:
        data = get_live_price(symbol)
        if "error" not in data:
            results.append(data)
    
    return {"stocks": results, "count": len(results)}

def get_sector_heatmap() -> dict:
    """Get sector performance"""
    sectors = [
        {"name": "IT", "stocks": ["TCS", "INFY"]},
        {"name": "Banking", "stocks": ["HDFCBANK", "ICICIBANK"]},
        {"name": "Energy", "stocks": ["RELIANCE"]}
    ]
    
    sector_data = []
    for sector in sectors:
        changes = []
        for symbol in sector['stocks']:
            data = get_live_price(symbol)
            if "error" not in data:
                changes.append(data['changePercent'])
        
        if changes:
            sector_data.append({
                "name": sector['name'],
                "change": round(sum(changes)/len(changes), 2)
            })
    
    return {"sectors": sector_data}

# Register MCP tools
@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_live_price",
            description="Get live stock price for NSE symbol",
            inputSchema={
                "type": "object",
                "properties": {"symbol": {"type": "string"}},
                "required": ["symbol"]
            }
        ),
        Tool(
            name="get_options_chain",
            description="Get options chain data",
            inputSchema={
                "type": "object",
                "properties": {"symbol": {"type": "string"}},
            }
        ),
        Tool(
            name="analyze_sentiment",
            description="Analyze news sentiment for stock",
            inputSchema={
                "type": "object",
                "properties": {"symbol": {"type": "string"}},
                "required": ["symbol"]
            }
        ),
        Tool(
            name="generate_signal",
            description="Generate AI trade signal with RSI/MACD",
            inputSchema={
                "type": "object",
                "properties": {"symbol": {"type": "string"}},
                "required": ["symbol"]
            }
        ),
        Tool(
            name="get_portfolio_pnl",
            description="Get portfolio P&L summary",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="place_virtual_trade",
            description="Place virtual trade order",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "qty": {"type": "integer"},
                    "side": {"type": "string", "enum": ["BUY", "SELL"]}
                },
                "required": ["symbol", "qty", "side"]
            }
        ),
        Tool(
            name="calculate_greeks",
            description="Calculate option Greeks using Black-Scholes",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "strike": {"type": "integer"},
                    "option_type": {"type": "string", "enum": ["call", "put"]}
                },
                "required": ["symbol", "strike"]
            }
        ),
        Tool(
            name="detect_unusual_activity",
            description="Detect unusual options activity",
            inputSchema={
                "type": "object",
                "properties": {"symbol": {"type": "string"}}
            }
        ),
        Tool(
            name="scan_market",
            description="Scan market for stocks",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="get_sector_heatmap",
            description="Get sector performance heatmap",
            inputSchema={"type": "object", "properties": {}}
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    result = None
    
    if name == "get_live_price":
        result = get_live_price(arguments["symbol"])
    elif name == "get_options_chain":
        result = get_options_chain(arguments.get("symbol", "^NSEI"))
    elif name == "analyze_sentiment":
        result = analyze_sentiment(arguments["symbol"])
    elif name == "generate_signal":
        result = generate_signal(arguments["symbol"])
    elif name == "get_portfolio_pnl":
        result = get_portfolio_pnl()
    elif name == "place_virtual_trade":
        result = place_virtual_trade(arguments["symbol"], arguments["qty"], arguments["side"])
    elif name == "calculate_greeks":
        result = calculate_greeks(arguments["symbol"], arguments["strike"], arguments.get("option_type", "call"))
    elif name == "detect_unusual_activity":
        result = detect_unusual_activity(arguments.get("symbol", "^NSEI"))
    elif name == "scan_market":
        result = scan_market()
    elif name == "get_sector_heatmap":
        result = get_sector_heatmap()
    
    return [TextContent(type="text", text=json.dumps(result, indent=2))]

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
