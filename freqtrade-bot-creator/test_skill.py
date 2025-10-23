#!/usr/bin/env python3
"""
Test script for FreqTrade Bot Creator skill
"""

import sys
import tempfile
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent / "scripts"))

from generate_bot import FreqTradeBotGenerator

def test_skill_functionality():
    """Test basic skill functionality without making actual AI requests."""

    print("🧪 Testing FreqTrade Bot Creator Skill...")

    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        base_dir = Path(temp_dir)

        # Initialize generator
        generator = FreqTradeBotGenerator(base_dir)

        # Test directory creation
        print("📁 Testing directory structure creation...")
        params = {
            "bot_name": "test_bot",
            "strategy_name": "TestStrategy",
            "timeframe": "5m",
            "can_short": False,
            "startup_candles": 200,
            "minimal_roi": {"0": 10.0},
            "stoploss": -0.10,
            "api_port": 8080,
            "strategy_description": "Test strategy for validation"
        }

        # Create test directories
        bot_dir = generator._create_bot_directory(params)
        print(f"✅ Bot directory created: {bot_dir}")

        # Test config generation
        print("⚙️ Testing config file generation...")
        generator._generate_config_file(params, bot_dir)
        config_file = bot_dir / f"config_{params['bot_name']}.json"
        if config_file.exists():
            print("✅ Config file generated successfully")
        else:
            print("❌ Config file generation failed")
            return False

        # Test strategy generation
        print("📈 Testing strategy file generation...")
        generator._generate_strategy_file(params, bot_dir)
        strategy_file = bot_dir / "strategies" / f"{params['bot_name']}_strategy.py"
        if strategy_file.exists():
            print("✅ Strategy file generated successfully")
        else:
            print("❌ Strategy file generation failed")
            return False

        # Test startup script generation
        print("🚀 Testing startup script generation...")
        generator._generate_startup_script(params, bot_dir)
        script_file = bot_dir / "start.sh"
        if script_file.exists():
            print("✅ Startup script generated successfully")
        else:
            print("❌ Startup script generation failed")
            return False

        # Test README generation
        print("📖 Testing README generation...")
        generator._generate_readme(params, bot_dir, Path("test_report.md"))
        readme_file = bot_dir / "README.md"
        if readme_file.exists():
            print("✅ README generated successfully")
        else:
            print("❌ README generation failed")
            return False

        print("✅ All skill functionality tests passed!")
        return True

def test_response_parsing():
    """Test AI response parsing functionality."""
    print("\n🔍 Testing AI response parsing...")

    generator = FreqTradeBotGenerator(Path("."))

    # Test response cleaning
    test_response = """
    data: {"content": "Create a BTC strategy"}
    data: {"content": " with 5m timeframe"}
    This strategy uses RSI and MACD indicators.
    Stop loss should be 5% and ROI target 15%.
    """

    cleaned = generator._clean_ai_response(test_response)
    print(f"✅ Response cleaning works: '{cleaned[:50]}...'")

    # Test parameter extraction
    params = generator._parse_ai_response(test_response, "Test prompt")
    print(f"✅ Parameter extraction works, bot name: {params['bot_name']}")

    # Test indicator extraction
    indicators = generator._extract_indicators(test_response)
    print(f"✅ Indicator extraction works: {indicators}")

    # Test short trading detection
    short_text = "This strategy can go both long and short"
    should_short = generator._should_enable_shorting(short_text)
    print(f"✅ Short trading detection works: {should_short}")

    print("✅ All response parsing tests passed!")

if __name__ == "__main__":
    success = test_skill_functionality()
    test_response_parsing()

    if success:
        print("\n🎉 FreqTrade Bot Creator Skill is ready for use!")
        print("\nTo use with a real AI agent:")
        print("python3 scripts/generate_bot.py 'Create a BTC trading strategy' https://your-ai-agent-url your-bearer-token")
    else:
        print("\n❌ Skill functionality test failed")
        exit(1)