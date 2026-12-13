# Evil Bot

A dark and mysterious Discord and [Fluxer](https://fluxer.app) chatbot tasked with spreading mischief powered by Ollama.

## Prerequisites

- SQLite3 
- Python 3.10 or higher

## Setup

1. Install [Ollama](https://ollama.ai):
```bash
curl https://ollama.ai/install.sh | sh  # On Linux/Mac
```

2. Pull the default model:
```bash
ollama pull dolphin-mixtral:8x7b
```

3. Create and activate virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Linux/Mac
# or
.\venv\Scripts\activate  # On Windows
```

4. Install Python dependencies:
```bash
pip install -r requirements.txt
```

5. Create a `.env` file in the project's root directory.
   - Set `DISCORD_TOKEN` to run on Discord, `FLUXER_TOKEN` to run on Fluxer, or both to run on both at once.
   - For a self-hosted Fluxer instance, also set `FLUXER_API_URL`.

6. Run the bot:
```bash
python3 main.py
```

## Environment Variables

| Variable                 | Description                              | Default                       |
|--------------------------|------------------------------------------|-------------------------------|
| `DISCORD_TOKEN`          | Discord bot token                        | None                          |
| `FLUXER_TOKEN`           | Fluxer bot token                         | None                          |
| `FLUXER_API_URL`         | API URL of a self-hosted Fluxer instance | https://api.fluxer.app/v1     |
| `BOT_NAME`               | Name of the bot                          | "Evil Bot"                    |
| `COMMAND_PREFIX`         | Command prefix                           | "!"                           |
| `MODEL_NAME`             | Ollama model                             | "dolphin-mixtral:8x7b"        |
| `MAX_MESSAGE_LENGTH`     | Max chat message length                  | 2000                          |
| `EMBED_COLOR`            | Embeds color                             | "0x800000"                    |
| `RESPONSE_TIMEOUT`       | Responses Timeout                        | 300                           |
| `MAX_CONTEXT_MESSAGES`   | Max number of messages in context window | 5                             |
| `DEFAULT_TRIGGER_WORDS`  | Comma-separated list of trigger words    | "evil,evil bot,good,good bot" |
| `DEFAULT_RANDOM_ENABLED` | Default random responses boolean         | "True"                        |
| `DEFAULT_RANDOM_CHANCE`  | Default random responses percentage      | 10                            |
| `DEFAULT_PERSONA`        | Default system prompt                    | See config.py                 |
| `DATABASE_NAME`          | SQLite database file                     | "bot_settings.db"             |
| `LOG_FILE_NAME`          | Log file                                 | "bot.log"                     |
| `LOG_MAX_SIZE`           | Maximum size of log files in bytes       |50 MB|
| `LOG_BACKUP_COUNT`       | Number of backup log files to keep       | 4                             |

## Commands

- `!set` - Set the bot's personality/system prompt
- `!get` - Show current personality settings
- `!default` - Reset all settings to default
- `!trigger` - Manage trigger words
- `!random` - Control random response settings
- `!help` - Show all available commands
