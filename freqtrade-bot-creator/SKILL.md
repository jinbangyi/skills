---
name: freqtrade-bot-creator
description: Automated FreqTrade bot generation using AI agent analysis. Use when you need to create customized trading bots with AI-generated strategies, configurations, and deployment scripts. Handles AI agent communication with BearAuth, streaming responses, auto-retry logic, and generates complete, non-conflicting bot setups.
---

# FreqTrade Bot Creator

## Overview

This skill enables automated generation of complete FreqTrade trading bots using AI agent analysis. It handles the entire workflow from AI prompt to deployment-ready bot, including HTTP requests with BearAuth authentication, response streaming, automatic retry logic, report saving, and bot file generation with conflict-free configurations.

## Core Capabilities

### 1. AI Agent Integration
- **HTTP Client**: `scripts/ai_agent_client.py` - Handles streaming requests to AI agents with BearAuth authentication
- **Auto-Retry Logic**: Maximum 3 retry attempts with exponential backoff
- **Response Streaming**: Real-time streaming and collection of AI agent responses
- **Report Management**: Automatic saving of AI responses with date-stamped filenames

### 2. Bot Generation Pipeline
- **Strategy Generation**: Creates complete FreqTrade strategies with technical indicators
- **Configuration Management**: Generates non-conflicting bot configurations with unique ports and identifiers
- **Template Processing**: Uses customizable templates for configs, strategies, and startup scripts
- **Directory Structure**: Creates organized bot directories with proper FreqTrade file layout

### 3. Template System
- **Config Template**: `examples/freqtrade-example-config.json` - FreqTrade configuration with placeholder variables
- **Strategy Template**: `examples/freqtrade-example-strategy.py` - Complete trading strategy template
- **Startup Script**: `examples/run.sh` - Automated bot startup script with error handling

## Usage Workflow

### Quick Start

1. **Generate a Bot**:
   ```bash
   python3 scripts/generate_bot.py "Create a conservative BTC strategy" https://api.ai-agent.com your-bearer-token
   ```

2. **Bot Structure Created**:
   ```
   freqtrade-bot/bot_MMDD_HHMM/
   ├── config_bot_MMDD_HHMM.json
   ├── strategies/bot_MMDD_HHMM_strategy.py
   ├── start.sh
   ├── README.md
   └── user_data/
       ├── data/
       ├── strategies/
       └── logs/
   ```

3. **Start the Bot**:
   ```bash
   cd freqtrade-bot/bot_MMDD_HHMM
   ./start.sh
   ```

### Advanced Usage

**Custom AI Prompt Examples**:
- "Create a scalping strategy for ETH with 1-minute timeframe"
- "Generate a trend-following strategy for SOL with dynamic stop loss"
- "Build a mean reversion strategy for BNB with Bollinger Bands"

**Direct Script Usage**:
```bash
# AI client standalone
python3 scripts/ai_agent_client.py https://api.ai-agent.com your-token "Your trading prompt"

# Bot generator with custom parameters
python3 scripts/generate_bot.py "Your prompt" https://api.ai-agent.com your-token
```

## Technical Architecture

### AI Agent Communication
The skill uses a robust HTTP client with:
- BearAuth authentication header
- Server-Sent Events (SSE) streaming support
- JSON and plain text response handling
- Exponential backoff retry mechanism
- Connection timeout management

### Bot Generation Process
1. **AI Analysis**: Sends user prompt to AI agent
2. **Response Parsing**: Extracts trading parameters from AI response
3. **Template Processing**: Replaces placeholders with extracted values
4. **File Generation**: Creates configs, strategies, and scripts
5. **Conflict Prevention**: Ensures unique ports and identifiers

### Conflict Prevention
Each bot gets:
- Unique API port (8080-8089 range)
- Unique bot name with timestamp
- Separate SQLite database files
- Isolated log files
- Unique authentication tokens

## Configuration Parameters

### Extracted from AI Response
- **Trading Pairs**: BTC/USDT, ETH/USDT, etc.
- **Timeframe**: 1m, 5m, 15m, 1h, etc.
- **Risk Management**: Stop loss, ROI targets
- **Strategy Type**: Trend following, mean reversion, scalping
- **Indicators**: RSI, MACD, Bollinger Bands, Moving Averages

### Default Parameters
- **Stop Loss**: -10%
- **ROI**: 10% target
- **Timeframe**: 5m
- **Max Open Trades**: 3
- **Candle History**: 200

## Templates and Customization

### Strategy Template Features
- **Technical Indicators**: SMA, EMA, RSI, MACD, Bollinger Bands
- **Entry Signals**: Trend following, mean reversion, momentum
- **Exit Signals**: Overbought/oversold, trend reversal
- **Risk Management**: Dynamic stop loss, position sizing
- **Volume Analysis**: Volume moving averages and ratios

### Configuration Template Features
- **Exchange Setup**: Binance, spot trading ready
- **API Server**: REST API with authentication
- **Database**: SQLite with unique filenames
- **Logging**: Rotating logs with bot-specific files
- **Security**: JWT tokens, CORS configuration

## Safety and Best Practices

### Security
- **Dry Run Mode**: Default paper trading mode
- **API Key Storage**: Environment variable support
- **Authentication**: Unique tokens per bot
- **Network Isolation**: Localhost API binding

### Trading Safety
- **Capital Management**: Configurable stake amounts
- **Risk Limits**: Stop loss and position sizing
- **Backtesting**: Strategy validation before deployment
- **Monitoring**: Real-time logging and API access

## Troubleshooting

### Common Issues
- **Port Conflicts**: Automatic port selection prevents conflicts
- **AI Parsing Failures**: Falls back to default parameters
- **Template Errors**: Validates generated files
- **Permission Issues**: Scripts include error handling

### Debug Mode
Enable verbose logging:
```bash
export DEBUG=1
python3 scripts/generate_bot.py "Your prompt" https://api.ai-agent.com your-token
```

## Resources

### scripts/
- **ai_agent_client.py**: HTTP client for AI agent communication with streaming and retry logic
- **generate_bot.py**: Main bot generation orchestrator that parses AI responses and creates bot files
- **example.py**: Placeholder script (can be deleted)

### examples/
- **freqtrade-example-config.json**: FreqTrade configuration template with placeholder variables
- **freqtrade-example-strategy.py**: Complete strategy template with technical indicators
- **run.sh**: Automated startup script with error handling and directory management

### references/
- **api_reference.md**: Documentation reference template (customize as needed)

### Generated Directories
- **freqtrade-bot/**: Contains all generated bot instances
- **reports/**: AI agent response reports with timestamps
- **user_data/**: Bot-specific data, strategies, and logs
