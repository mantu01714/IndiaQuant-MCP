# IndiaQuant MCP - Indian Stock Market AI Assistant

A real-time Indian stock market AI assistant using Model Context Protocol (MCP) for Claude Desktop, with live data from 100% free APIs.

## 🎯 Assignment Submission

This project is an MCP server that connects to Claude Desktop and provides 10 tools for Indian stock market intelligence.

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Claude Desktop app

### Setup

```sh
cd mcp-server
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### Configure Claude Desktop

Edit `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "indiaquant": {
      "command": "python",
      "args": ["C:\\Users\\DELL\\OneDrive\\Desktop\\india-ai-trader-main\\mcp-server\\server.py"]
    }
  }
}
```

Restart Claude Desktop and test:
- "What's the current price of RELIANCE?"
- "Generate a trade signal for TCS"
- "Show my portfolio P&L"

## 📚 Documentation

- **MCP Server Setup**: See `mcp-server/README.md`
- **Complete Guide**: See `PROJECT_README.md`
- **Architecture**: See `ARCHITECTURE.md`
- **Quick Reference**: See `QUICK_REFERENCE.md`

## ✨ Features

- ✅ 10 MCP tools for Claude Desktop
- ✅ Live NSE/BSE market data (yfinance)
- ✅ AI trade signals (RSI, MACD, Bollinger Bands)
- ✅ Options chain with Black-Scholes Greeks from scratch
- ✅ Virtual portfolio with SQLite + P&L tracking
- ✅ Market scanner and sector analysis
- ✅ 100% free APIs (no paid services)

## 🛠️ Tech Stack

- Python 3.9+
- MCP (Model Context Protocol)
- yfinance (market data)
- NewsAPI (sentiment)
- SQLite (portfolio)
- pandas, numpy, scipy
- Black-Scholes implementation from scratch

## 🎯 Assignment Requirements

All 10 MCP tools implemented:
1. ✅ get_live_price
2. ✅ get_options_chain
3. ✅ analyze_sentiment
4. ✅ generate_signal
5. ✅ get_portfolio_pnl
6. ✅ place_virtual_trade
7. ✅ calculate_greeks (Black-Scholes from scratch)
8. ✅ detect_unusual_activity
9. ✅ scan_market
10. ✅ get_sector_heatmap

## 📄 License

MIT License

---

**Built for IndiaQuant MCP Software Developer Assignment**
