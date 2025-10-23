#!/usr/bin/env python3
"""
FreqTrade Bot Generator

This script uses AI agent responses to generate customized FreqTrade bots.
It processes AI reports and creates bot configurations, strategies, and startup scripts.
"""

import json
import re
import secrets
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from ai_agent_client import AIAgentClient


class FreqTradeBotGenerator:
    """Generates FreqTrade bots based on AI agent responses."""

    def __init__(self, base_dir: Path):
        """
        Initialize the bot generator.

        Args:
            base_dir: Base directory for the skill
        """
        self.base_dir = base_dir
        self.templates_dir = base_dir / "examples"
        self.bots_dir = base_dir / "freqtrade-bot"
        self.reports_dir = base_dir / "reports"

    def generate_bot_from_prompt(self, prompt: str, ai_base_url: str, ai_token: str) -> Path:
        """
        Generate a complete FreqTrade bot from an AI prompt.

        Args:
            prompt: The prompt to send to the AI agent
            ai_base_url: Base URL for the AI agent API
            ai_token: Bear token for AI agent authentication

        Returns:
            Path to the generated bot directory
        """
        print(f"🤖 Generating FreqTrade bot from prompt: {prompt[:100]}...")

        # Step 1: Get AI agent response
        ai_client = AIAgentClient(ai_base_url, ai_token)

        print("📡 Requesting trading strategy from AI agent...")
        ai_response = ""
        try:
            for chunk in ai_client.make_streaming_request(prompt):
                ai_response += chunk
                print(chunk, end='', flush=True)
        except Exception as e:
            print(f"\n⚠️ Warning: Streaming completed with issue: {e}")
            if not ai_response:
                raise Exception("No content received from AI agent")

        print("\n✅ AI agent response received")

        # Step 2: Save AI report
        report_path = ai_client.save_report(ai_response, self.reports_dir)
        print(f"📄 AI report saved: {report_path}")

        # Step 3: Parse AI response for bot parameters
        bot_params = self._parse_ai_response(ai_response, prompt)
        print(f"🔧 Parsed bot parameters: {bot_params['bot_name']}")

        # Step 4: Generate bot files
        bot_dir = self._create_bot_directory(bot_params)
        self._generate_config_file(bot_params, bot_dir)
        self._generate_strategy_file(bot_params, bot_dir)
        self._generate_startup_script(bot_params, bot_dir)
        self._generate_readme(bot_params, bot_dir, report_path)

        print(f"✅ FreqTrade bot generated successfully!")
        print(f"📁 Bot directory: {bot_dir}")
        print(f"🚀 To start: cd {bot_dir} && ./start.sh")

        return bot_dir

    def _parse_ai_response(self, ai_response: str, original_prompt: str) -> Dict:
        """
        Parse AI response to extract bot configuration parameters.

        Args:
            ai_response: The response from the AI agent
            original_prompt: The original prompt sent to the AI agent

        Returns:
            Dictionary with bot parameters
        """
        # Clean and preprocess the AI response
        cleaned_response = self._clean_ai_response(ai_response)

        # Default parameters
        params = {
            "bot_name": self._generate_bot_name(),
            "strategy_name": "GeneratedStrategy",
            "timeframe": "5m",
            "can_short": False,
            "startup_candles": 200,
            "minimal_roi": {"0": 10.0},
            "stoploss": -0.10,
            "api_port": self._get_available_port(),
            "strategy_description": f"Strategy generated from prompt: {original_prompt[:100]}..."
        }

        # Try to extract parameters from AI response
        try:
            print("🔍 Analyzing AI response for trading parameters...")

            # Look for trading pairs
            pairs = self._extract_trading_pairs(cleaned_response)
            if pairs:
                params["pairs"] = pairs
                print(f"💰 Found trading pairs: {pairs}")

            # Look for timeframe preference
            timeframe = self._extract_timeframe(cleaned_response)
            if timeframe:
                params["timeframe"] = timeframe
                print(f"⏰ Found timeframe: {timeframe}")

            # Look for risk settings
            stoploss = self._extract_stoploss(cleaned_response)
            if stoploss is not None:
                params["stoploss"] = stoploss
                print(f"🛑 Found stoploss: {stoploss:.2%}")

            # Look for ROI targets
            roi = self._extract_roi_targets(cleaned_response)
            if roi:
                params["minimal_roi"] = roi
                print(f"📈 Found ROI targets: {roi}")

            # Look for strategy description
            strategy_desc = self._extract_strategy_description(cleaned_response)
            if strategy_desc:
                params["strategy_description"] = strategy_desc
                print(f"📝 Strategy description extracted")

            # Look for short trading preference
            if self._should_enable_shorting(cleaned_response):
                params["can_short"] = True
                print("📉 Short trading enabled")

            # Look for specific indicators mentioned
            indicators = self._extract_indicators(cleaned_response)
            if indicators:
                print(f"📊 Found indicators: {indicators}")

        except Exception as e:
            print(f"⚠️ Warning: Could not fully parse AI response: {e}")
            print("📋 Using default parameters")

        return params

    def _clean_ai_response(self, response: str) -> str:
        """
        Clean and preprocess AI response for better parsing.

        Args:
            response: Raw AI response

        Returns:
            Cleaned response text
        """
        # Remove any JSON artifacts or SSE formatting
        cleaned = response

        # Remove common JSON/SSE prefixes
        cleaned = re.sub(r'^\s*data:\s*', '', cleaned, flags=re.MULTILINE)
        cleaned = re.sub(r'^\s*\{[^}]*\}\s*', '', cleaned, flags=re.MULTILINE)

        # Normalize whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned)

        # Remove excessive line breaks
        cleaned = re.sub(r'\n\s*\n', '\n', cleaned)

        return cleaned.strip()

    def _should_enable_shorting(self, text: str) -> bool:
        """
        Determine if short trading should be enabled based on text analysis.

        Args:
            text: AI response text

        Returns:
            True if short trading should be enabled
        """
        short_keywords = [
            "short", "shorting", "sell", "bearish", "downtrend",
            "short positions", "short trades", "both directions"
        ]

        text_lower = text.lower()
        for keyword in short_keywords:
            if keyword in text_lower:
                return True
        return False

    def _extract_indicators(self, text: str) -> List[str]:
        """
        Extract technical indicators mentioned in the text.

        Args:
            text: AI response text

        Returns:
            List of indicator names
        """
        indicators = []
        indicator_patterns = {
            "RSI": r"rsi|relative strength",
            "MACD": r"macd|moving average convergence",
            "SMA": r"sma|simple moving average",
            "EMA": r"ema|exponential moving average",
            "BB": r"bollinger|bollinger bands",
            "ATR": r"atr|average true range",
            "VWAP": r"vwap|volume weighted average"
        }

        text_lower = text.lower()
        for indicator, pattern in indicator_patterns.items():
            if re.search(pattern, text_lower):
                indicators.append(indicator)

        return indicators

    def _create_bot_directory(self, params: Dict) -> Path:
        """
        Create a new bot directory with unique name.

        Args:
            params: Bot parameters

        Returns:
            Path to the created bot directory
        """
        bot_name = params["bot_name"]
        bot_dir = self.bots_dir / bot_name

        # Ensure unique directory name
        counter = 1
        while bot_dir.exists():
            bot_name = f"{params['bot_name']}_{counter}"
            bot_dir = self.bots_dir / bot_name
            counter += 1

        # Create bot directory structure
        bot_dir.mkdir(parents=True, exist_ok=True)
        (bot_dir / "strategies").mkdir(exist_ok=True)
        (bot_dir / "user_data").mkdir(exist_ok=True)
        (bot_dir / "user_data" / "data").mkdir(exist_ok=True)
        (bot_dir / "user_data" / "strategies").mkdir(exist_ok=True)
        (bot_dir / "user_data" / "logs").mkdir(exist_ok=True)

        return bot_dir

    def _generate_config_file(self, params: Dict, bot_dir: Path):
        """Generate the FreqTrade configuration file."""
        config_template = self.templates_dir / "freqtrade-example-config.json"
        config_content = config_template.read_text()

        # Replace placeholders
        replacements = {
            "freqtrade-template-bot": params["bot_name"],
            "{BOT_NAME}": params["bot_name"],
            "API_PORT": str(params["api_port"]),
            "{API_PORT}": str(params["api_port"]),
            "{JWT_SECRET}": secrets.token_urlsafe(32),
            "{WS_TOKEN}": secrets.token_urlsafe(16),
            "{API_USERNAME}": "freqtrade",
            "{API_PASSWORD}": secrets.token_urlsafe(12)
        }

        for placeholder, value in replacements.items():
            config_content = config_content.replace(placeholder, value)

        # Update pairs if specified
        if "pairs" in params:
            config_json = json.loads(config_content)
            config_json["exchange"]["pair_whitelist"] = params["pairs"]
            config_content = json.dumps(config_json, indent=4)

        config_path = bot_dir / f"config_{params['bot_name']}.json"
        config_path.write_text(config_content)
        print(f"📄 Config file created: {config_path}")

    def _generate_strategy_file(self, params: Dict, bot_dir: Path):
        """Generate the FreqTrade strategy file."""
        strategy_template = self.templates_dir / "freqtrade-example-strategy.py"
        strategy_content = strategy_template.read_text()

        # Strategy parameters
        strategy_params = {
            "{STRATEGY_NAME}": f"{params['bot_name'].replace('-', '_').title()}Strategy",
            "{STRATEGY_DESCRIPTION}": params["strategy_description"],
            "{TIMEFRAME}": params["timeframe"],
            "{CAN_SHORT}": str(params["can_short"]).lower(),
            "{STARTUP_CANDLES}": str(params["startup_candles"]),
            "{MINIMAL_ROI}": json.dumps(params["minimal_roi"]),
            "{STOPLOSS}": str(params["stoploss"]),
            # Technical indicator parameters
            "{SMA_FAST}": "21",
            "{SMA_SLOW}": "55",
            "{EMA_FAST}": "21",
            "{EMA_SLOW}": "55",
            "{RSI_PERIOD}": "14",
            "{RSI_OVERSOLD}": "30",
            "{RSI_OVERBOUGHT}": "70",
            "{RSI_OVERSOLD_EXIT}": "40",
            "{RSI_OVERBOUGHT_EXIT}": "60",
            "{BB_PERIOD}": "20",
            "{BB_STD}": "2",
            "{VOLUME_PERIOD}": "20",
            "{VOLUME_MULTIPLIER}": "1.2"
        }

        for placeholder, value in strategy_params.items():
            strategy_content = strategy_content.replace(placeholder, value)

        strategy_path = bot_dir / "strategies" / f"{params['bot_name']}_strategy.py"
        strategy_path.write_text(strategy_content)
        print(f"📈 Strategy file created: {strategy_path}")

    def _generate_startup_script(self, params: Dict, bot_dir: Path):
        """Generate the startup script."""
        script_template = self.templates_dir / "run.sh"
        script_content = script_template.read_text()

        # Script parameters
        script_params = {
            "{BOT_NAME}": params["bot_name"],
            "{CONFIG_PATH}": f"config_{params['bot_name']}.json",
            "{STRATEGY_PATH}": f"strategies/{params['bot_name']}_strategy.py",
            "{STRATEGY_NAME}": f"{params['bot_name'].replace('-', '_').title()}Strategy",
            "{USER_DATA_PATH}": "user_data",
            "{LOG_PATH}": f"user_data/logs/{params['bot_name']}.log"
        }

        for placeholder, value in script_params.items():
            script_content = script_content.replace(placeholder, value)

        script_path = bot_dir / "start.sh"
        script_path.write_text(script_content)
        script_path.chmod(0o755)
        print(f"🚀 Startup script created: {script_path}")

    def _generate_readme(self, params: Dict, bot_dir: Path, report_path: Path):
        """Generate a README file for the bot."""
        readme_content = f"""# {params['bot_name']}

Generated FreqTrade Bot using AI Agent

## Overview

This bot was automatically generated based on AI agent analysis with the following parameters:

- **Strategy Name**: {params['bot_name'].replace('-', '_').title()}Strategy
- **Timeframe**: {params['timeframe']}
- **Can Short**: {params['can_short']}
- **Stop Loss**: {params['stoploss']:.2%}
- **ROI Targets**: {params['minimal_roi']}
- **API Port**: {params['api_port']}

## Files

- `config_{params['bot_name']}.json` - FreqTrade configuration
- `strategies/{params['bot_name']}_strategy.py` - Trading strategy
- `start.sh` - Startup script
- `user_data/` - User data directory

## Getting Started

1. **Install Dependencies**:
   ```bash
   pip install freqtrade
   ```

2. **Configure Exchange**:
   Edit `config_{params['bot_name']}.json` and add your exchange API keys.

3. **Start the Bot**:
   ```bash
   cd {bot_dir}
   ./start.sh
   ```

4. **Monitor**:
   - Check logs: `tail -f user_data/logs/{params['bot_name']}.log`
   - API interface: http://localhost:{params['api_port']}

## AI Agent Report

The strategy was generated based on the AI agent analysis available at:
`{report_path.relative_to(self.base_dir)}`

## Safety

- **Default Mode**: Dry-run (paper trading)
- **Live Trading**: Remove `--dry-run` from start.sh for live trading
- **Always backtest** before using real funds

## Generated

- **Date**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- **Generator**: FreqTrade Bot Creator Skill
"""

        readme_path = bot_dir / "README.md"
        readme_path.write_text(readme_content)
        print(f"📖 README created: {readme_path}")

    def _generate_bot_name(self) -> str:
        """Generate a unique bot name."""
        timestamp = datetime.now().strftime("%m%d_%H%M")
        return f"bot_{timestamp}"

    def _get_available_port(self) -> int:
        """Get an available port for the API server."""
        import socket
        for port in range(8080, 8090):
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('127.0.0.1', port))
            sock.close()
            if result != 0:
                return port
        return 8080

    def _extract_trading_pairs(self, text: str) -> Optional[List[str]]:
        """Extract trading pairs from AI response."""
        # Look for common crypto pair patterns
        pair_pattern = r'\b[A-Z]{2,10}[/]?[A-Z]{2,10}(?:[:]?[A-Z]{2,10})?\b'
        matches = re.findall(pair_pattern, text)

        # Filter common pairs
        common_pairs = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "ADA/USDT", "SOL/USDT"]
        found_pairs = [pair for pair in matches if pair in common_pairs]

        return found_pairs if found_pairs else None

    def _extract_timeframe(self, text: str) -> Optional[str]:
        """Extract timeframe preference from AI response."""
        timeframes = ["1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d"]
        for tf in timeframes:
            if tf in text:
                return tf
        return None

    def _extract_stoploss(self, text: str) -> Optional[float]:
        """Extract stoploss value from AI response."""
        # Look for percentage patterns
        patterns = [
            r'stoploss?\s*:?\s*([-\d.]+)%',
            r'stop\s*loss\s*:?\s*([-\d.]+)%',
            r'([-]?\d+\.?\d*)%\s*stoploss?'
        ]

        for pattern in patterns:
            match = re.search(pattern, text.lower())
            if match:
                try:
                    value = float(match.group(1))
                    return value / 100  # Convert percentage to decimal
                except ValueError:
                    continue
        return None

    def _extract_roi_targets(self, text: str) -> Optional[Dict[str, float]]:
        """Extract ROI targets from AI response."""
        roi_pattern = r'roi\s*:?\s*([-\d.]+)%'
        matches = re.findall(roi_pattern, text.lower())

        if matches:
            try:
                roi_value = float(matches[0]) / 100
                return {"0": roi_value}
            except ValueError:
                pass
        return None

    def _extract_strategy_description(self, text: str) -> Optional[str]:
        """Extract strategy description from AI response."""
        # Look for sentences describing the strategy
        sentences = text.split('.')
        for sentence in sentences:
            if any(keyword in sentence.lower() for keyword in ['strategy', 'approach', 'method', 'technique']):
                clean_sentence = sentence.strip()
                if len(clean_sentence) > 20 and len(clean_sentence) < 200:
                    return clean_sentence
        return None


def main():
    """Main function for standalone usage."""
    if len(sys.argv) < 3:
        print("Usage: python3 generate_bot.py <prompt> <ai_base_url> <ai_token>")
        print("Example: python3 generate_bot.py 'Create a conservative BTC trading strategy' https://api.ai-agent.com your-token")
        sys.exit(1)

    prompt = sys.argv[1]
    ai_base_url = sys.argv[2]
    # ai_token = sys.argv[3]
    ai_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2ODFkNjczZmEzMjViOTZmOGI5MDE3ZGYiLCJ1c2VybmFtZSI6ImIxNjIzNTQ2NDY2IiwiZW1haWwiOiJiMTYyMzU0NjQ2NkBnbWFpbC5jb20iLCJkaXNwbGF5TmFtZSI6ImJlbm55IGtpbmciLCJhdmF0YXIiOiJodHRwczovL2xoMy5nb29nbGV1c2VyY29udGVudC5jb20vYS9BQ2c4b2NKNzRSR2lqaVRLYUktTUo4VmoxMDNUWVdiUFdaaGxZdzRTcFB1Sm5SUXBXSTd4aFE9czk2LWMiLCJ3YWxsZXRzIjp7InNwb3Qtc29sYW5hIjoiN2Rjd0J1d3I5eERBOE12TGdWVGQ1Wm1lZDlXekNwUTl5MWJEYjNOVHhSaU4iLCJlYXJuLXNvbGFuYSI6IjJOMnJrRHZYbkNnREpMS0o0ck5RREoyWjJRUVlzY3hNaUJycEtuc2Y2anF3IiwicGVycGV0dWFsLXNvbGFuYSI6IjRxNFFIdFdpZGpMVXg2cmREOEsxV25xNUxBaGlTWnNCRHdUcFRFTjRBb1d1Iiwic3BvdC1ldm0iOiIweDgxNzZjZmEwMzNhMGNjYTg5ZDg0MTA3YmQ0NTg5YWEwZGM5MmNkZWUiLCJlYXJuLWV2bSI6IjB4OTIzY2JkNzEzN2ZiODM2YWIyNjZlN2RkNzIwM2M4ZGU5YjhiN2I3ZSIsInBlcnBldHVhbC1ldm0iOiIweGM3YTFlMTFkNjlmZGQ3MDk5M2QzMWI3NjQ0NDdjM2EyNTRhOTQ5M2YiLCJhYnN0cmFjdGlvbi1ldm0iOiIweDFmNDQ5ZTQyOGY2MmU3YjMwMWFhMzkyNDFmMTQ4OGFjOGYyNzMwODIiLCJhYnN0cmFjdGlvbi1zb2xhbmEiOiJHVW85UzY2OWZacHdHa0oxbmdoZ01SVzdnMU1oTEJYQTRxUnhSalNTb04ybiJ9LCJnb29nbGVJZCI6IjEwNzk1NTY1MTg0ODIyMDY0NjkzOSIsImFjY291bnRzIjp7Imdvb2dsZSI6eyJpZCI6IjEwNzk1NTY1MTg0ODIyMDY0NjkzOSIsImVtYWlsIjoiYjE2MjM1NDY0NjZAZ21haWwuY29tIiwibmFtZSI6ImJlbm55IGtpbmciLCJwaWN0dXJlIjoiaHR0cHM6Ly9saDMuZ29vZ2xldXNlcmNvbnRlbnQuY29tL2EvQUNnOG9jSjc0UkdpamlUS2FJLU1KOFZqMTAzVFlXYlBXWmhsWXc0U3BQdUpuUlFwV0k3eGhRPXM5Ni1jIn0sInRlbGVncmFtIjp7ImNoYXRJZCI6IjYxOTYwMDE3NDEiLCJpZCI6IjYxOTYwMDE3NDEifSwiZGlzY29yZCI6eyJpZCI6Ijg0MTUxNjIxMDExODE5NzI2MCIsImVtYWlsIjpudWxsLCJuYW1lIjoia19iZW5ueSIsInBpY3R1cmUiOiJodHRwczovL2Nkbi5kaXNjb3JkYXBwLmNvbS9hdmF0YXJzLzg0MTUxNjIxMDExODE5NzI2MC83NzlhMmZlNWU2YjZlZTE1YjE2MmU0MGJiYTM3ODNmMy5wbmcifX0sImludml0YXRpb25Db2RlIjoiU1lTMDAwIiwiaWF0IjoxNzYwOTc5MzYzLCJleHAiOjIwNzYzMzkzNjMsImp0aSI6IjgyYzMxNmY3LWQyYWEtNGU2NS04YzA3LWFhNjcxZDJjNGYxZCJ9.JdMI4n3NkHVwvdo_xjqM2U4YG0Dh_9mNSt-p_s5LXEs"

    # Initialize generator
    base_dir = Path(__file__).parent.parent
    generator = FreqTradeBotGenerator(base_dir)

    try:
        # Generate bot
        bot_dir = generator.generate_bot_from_prompt(prompt, ai_base_url, ai_token)
        print(f"\n🎉 Success! Bot created at: {bot_dir}")
        print(f"📖 Read the README for instructions: {bot_dir}/README.md")

    except Exception as e:
        print(f"❌ Error generating bot: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()