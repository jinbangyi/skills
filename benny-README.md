## create a new skill example

use external research agent to generate strategy report and create freqtrade bot with strategy by coding agent and strategy report.

1. use skill-creator init a skill

prompt: 
```text
use skill-creator/ to create freqtrade-bot-creator/
```

2. add biz logic to skill dir

prompt: 
```text
agent skill spec: agent_skills_spec.md
skill dir: freqtrade-bot-creator/
download report dir: freqtrade-bot-creator/reports
freqtrade-bot dir: freqtrade-bot-creator/freqtrade-bot
example freqtrade config: freqtrade-bot-creator/examples/freqtrade-example-config.json
example freqtrade strategy: freqtrade-bot-creator/examples/freqtrade-example-strategy.py
example freqtrade start script: freqtrade-bot-creator/examples/run.sh

help me create a skill which will:
- use a python script to create a http request
  - the http request will use a string input as third ai agent chat prompt
  - use bearauth and stream the response
  - auto retry, max=3
  - save the report and name with date
- use the saved report and example freqtrade config and example freqtrade strategy and example freqtrade start script to create a new freqtrade bot into freqtrade-bot dir
  - the dir should include the bot's config and strategy and start shell
  - the config should not conflict to each other bot
```
