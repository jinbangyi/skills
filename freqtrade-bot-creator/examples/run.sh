#!/bin/bash

# FreqTrade Bot Startup Script
# Generated for: {BOT_NAME}

set -e  # Exit on any error

# Configuration
BOT_NAME="{BOT_NAME}"
CONFIG_FILE="{CONFIG_PATH}"
STRATEGY_FILE="{STRATEGY_PATH}"
USER_DATA_DIR="{USER_DATA_PATH}"
LOG_FILE="{LOG_PATH}"

# Create necessary directories
mkdir -p "$(dirname "$LOG_FILE")"
mkdir -p "$USER_DATA_DIR"/{strategies,data,logs}

echo "🚀 Starting FreqTrade Bot: $BOT_NAME"
echo "📁 Config: $CONFIG_FILE"
echo "📈 Strategy: $STRATEGY_FILE"
echo "📊 User Data: $USER_DATA_DIR"
echo "📝 Log: $LOG_FILE"

# Check if config file exists
if [ ! -f "$CONFIG_FILE" ]; then
    echo "❌ Error: Config file not found: $CONFIG_FILE"
    exit 1
fi

# Check if strategy file exists
if [ ! -f "$STRATEGY_FILE" ]; then
    echo "❌ Error: Strategy file not found: $STRATEGY_FILE"
    exit 1
fi

# Start FreqTrade
echo "🔄 Starting FreqTrade..."

# Run FreqTrade with dry-run mode (for testing)
# Remove --dry-run for live trading
freqtrade trade \
    --config "$CONFIG_FILE" \
    --strategy "$STRATEGY_NAME" \
    --userdir "$USER_DATA_DIR" \
    --logfile "$LOG_FILE" \
    --dry-run

echo "✅ FreqTrade bot stopped"
