# Discord voice keeper

A small Discord bot that stays in one voice channel and comes back when it is thrown out.

**[Try it in your browser](https://nodenexus.github.io/DiscordBot/)**

[![Discord voice keeper, shown in its browser demo](https://nodenexus.github.io/DiscordBot/preview.png)](https://nodenexus.github.io/DiscordBot/)

## What it does

- Joins the voice channel you choose and stays there, muted for incoming sound.
- Looks every 30 seconds whether it is still in the right channel, and goes back if not.
- Has three commands: `/join`, `/leave` and `/status`. Only people who manage channels can send it away.
- Answers with its state on a small web address, so that a host can see whether it is alive.
- Names every setting that is missing instead of stopping without a word.

## Run it

1. Create an application in the [Discord Developer Portal](https://discord.com/developers/applications), add a bot, and copy its token. Invite it to your server with the scopes `bot` and `applications.commands` and the permission **Connect**.
2. In Discord, switch on **Settings > Advanced > Developer Mode**. Right-click your server and the voice channel to copy their IDs.
3. Get the code:
   ```bash
   git clone https://github.com/NodeNexus/DiscordBot.git
   cd DiscordBot
   pip install -r requirements.txt
   ```
4. Set the three values and start it:
   ```bash
   # Linux and macOS; in PowerShell write $env:TOKEN = "..." and so on
   export TOKEN=... GUILD_ID=... VOICE_CHANNEL_ID=...
   python main.py
   ```

## Settings

Environment variables:

| Setting | Default | What it does |
|---|---|---|
| `TOKEN` | required | The secret of the bot. Never put it into Git. |
| `GUILD_ID` | required | ID of your server. |
| `VOICE_CHANNEL_ID` | required | ID of the voice channel. |
| `PORT` | 10000 | Where the state can be read. 503 means that it is not connected to Discord. |

## Tested

8 tests for the settings, the rules and the status page, with stand-ins for Discord. This version was not connected to Discord itself.

```bash
pytest
```

## Good to know

- It needs no access to messages and does not record or play sound.

## Licence

[MIT](LICENSE)
