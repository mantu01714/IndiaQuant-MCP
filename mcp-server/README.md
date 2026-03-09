# IndiaQuant MCP Server - Setup Guide

## MCP Server for Claude Desktop

This is a Model Context Protocol (MCP) server that provides Indian stock market intelligence to Claude Desktop.

## Installation

### 1. Install Dependencies

```bash
cd mcp-server
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 2. Configure Claude Desktop

Add this to your Claude Desktop config file:

**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
**Mac**: `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "indiaquant": {
      "command": "python",
      "args": ["C:\\Users\\DELL\\OneDrive\\Desktop\\india-ai-trader-main\\mcp-server\\server.py"],
      "env": {
        "NEWS_API_KEY": "your_newsapi_key_optional"
      }
    }
  }
}
```

**Important**: Update the path to match your actual location.

### 3. Restart Claude Desktop

Close and reopen Claude Desktop app.

## Usage in Claude

Once configured, you can ask Claude:

- "What's the current price of RELIANCE?"
- "Generate a trade signal for TCS"
- "Show me the options chain for NIFTY"
- "Calculate Greeks for NIFTY 24200 call option"
- "Analyze sentiment for HDFC Bank"
- "Place a virtual trade: buy 10 shares of INFY"
- "Show my portfolio P&L"
- "Scan the market for opportunities"
- "Show sector performance heatmap"
- "Detect unusual options activity"

## 10 MCP Tools

1. **get_live_price** - Live NSE stock prices
2. **get_options_chain** - Options chain data
3. **analyze_sentiment** - News sentiment analysis
4. **generate_signal** - AI trade signals (RSI + MACD)
5. **get_portfolio_pnl** - Portfolio P&L tracking
6. **place_virtual_trade** - Virtual order execution
7. **calculate_greeks** - Black-Scholes Greeks
8. **detect_unusual_activity** - Options activity alerts
9. **scan_market** - Market screening
10. **get_sector_heatmap** - Sector performance

## Features

✅ 100% Free APIs (yfinance, NewsAPI)
✅ Real live market data
✅ Black-Scholes Greeks from scratch
✅ Technical indicators (RSI, MACD)
✅ No mock data
✅ Works with Claude Desktop

## Troubleshooting

**MCP server not showing in Claude:**
- Check config file path is correct
- Verify Python path in config
- Restart Claude Desktop
- Check Claude logs: `%APPDATA%\Claude\logs`

**No data returned:**
- Yahoo Finance may be rate-limiting
- Wait 1-2 hours and try again
- Check internet connection

## API Keys (Optional)

NewsAPI key enables real sentiment analysis. Without it, returns neutral sentiment.

Get free key: https://newsapi.org/register

## Architecture

```
Claude Desktop
    ↓ (stdio)
MCP Server (server.py)
    ↓
Market Data Functions
    ↓
yfinance API (Yahoo Finance)
```

## Testing

Test the server directly:

```bash
python server.py
```

It should start and wait for stdio input from Claude.

---

**Built for IndiaQuant MCP Assignment**
