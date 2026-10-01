"""A Discord bot that stays in one voice channel, with a small status page for the host."""
import asyncio
import json
import os
import signal
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import discord
from discord import app_commands

CHECK_EVERY_S = 30
started = time.time()


def read_settings(env):
    """Read the settings, and name every one that is missing or wrong."""
    problems, settings = [], {}
    settings["token"] = env.get("TOKEN", "").strip()
    if not settings["token"]:
        problems.append("TOKEN is missing.")
    for name in ("GUILD_ID", "VOICE_CHANNEL_ID"):
        value = env.get(name, "").strip()
        if value.isdecimal():
            settings[name.lower()] = int(value)
        else:
            problems.append(f"{name} must be the number that Discord shows with 'Copy ID'.")
    port = env.get("PORT", "10000").strip()
    if port.isdecimal() and 0 < int(port) < 65536:
        settings["port"] = int(port)
    else:
        problems.append("PORT must be between 1 and 65535.")
    if problems:
        raise ValueError("\n".join(problems))
    return settings


class VoiceKeeper(discord.Client):
    def __init__(self, guild_id, voice_channel_id):
        super().__init__(intents=discord.Intents(guilds=True, voice_states=True))
        self.guild_id, self.channel_id = guild_id, voice_channel_id
        self.wanted = True  # /leave turns this off, /join turns it on
        self.keeper = None
        self.tree = app_commands.CommandTree(self)
        self.add_commands()

    def add_commands(self):
        server = discord.Object(self.guild_id)
        only_managers = app_commands.default_permissions(manage_channels=True)

        @self.tree.command(name="join", description="Stay in the voice channel", guild=server)
        @only_managers
        async def join(interaction):
            await interaction.response.defer(ephemeral=True)
            self.wanted = True
            await interaction.followup.send(await self.keep_connected())

        @self.tree.command(name="leave", description="Leave the voice channel and stay out", guild=server)
        @only_managers
        async def leave(interaction):
            self.wanted = False
            await interaction.response.defer(ephemeral=True)
            voice = interaction.guild.voice_client
            if voice:
                await voice.disconnect(force=True)
            await interaction.followup.send("I left. Use /join to bring me back.")

        @self.tree.command(name="status", description="Show whether the bot is connected", guild=server)
        async def status(interaction):
            state = self.status()
            await interaction.response.send_message(
                f"In voice: {'yes' if state['in_voice'] else 'no'}. Delay: {state['latency_ms']} ms. Up for {state['uptime_s'] // 60} min.", ephemeral=True)

    async def setup_hook(self):
        """Runs once. on_ready can run again after every reconnect, so the loop does not start there."""
        await self.tree.sync(guild=discord.Object(self.guild_id))
        self.keeper = asyncio.create_task(self.keep_loop())

    async def on_ready(self):
        print(f"Signed in as {self.user}", flush=True)

    async def keep_connected(self):
        """Connect or move to the right channel. Returns one sentence about the result."""
        guild = self.get_guild(self.guild_id)
        channel = guild and guild.get_channel(self.channel_id)
        if not isinstance(channel, (discord.VoiceChannel, discord.StageChannel)):
            return "I cannot see that voice channel. Check GUILD_ID, VOICE_CHANNEL_ID and my permissions."
        voice = guild.voice_client
        try:
            if voice and voice.is_connected():
                if voice.channel.id != channel.id:
                    await voice.move_to(channel)
                return f"I am in {channel.name}."
            if voice:
                await voice.disconnect(force=True)
            await channel.connect(timeout=20, reconnect=True, self_deaf=True)
            return f"I joined {channel.name}."
        except (discord.DiscordException, asyncio.TimeoutError) as error:
            return f"I could not join {channel.name}: {str(error) or 'Discord did not answer in time'}"

    async def keep_loop(self):
        await self.wait_until_ready()
        last = None
        while not self.is_closed():
            if self.wanted:
                result = await self.keep_connected()
                if result != last:
                    print(result, flush=True)
                    last = result
            await asyncio.sleep(CHECK_EVERY_S)

    def status(self):
        guild = self.get_guild(self.guild_id)
        voice = guild and guild.voice_client
        ready = self.is_ready()
        return {"ready": ready, "in_voice": bool(voice and voice.is_connected()),
                "latency_ms": round(self.latency * 1000) if ready else None, "uptime_s": int(time.time() - started)}


def serve_status(status, port):
    """Answer health checks. 503 tells the host that the bot is not connected to Discord."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            state = status()
            body = json.dumps(state).encode()
            self.send_response(200 if state["ready"] else 503)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    return server


async def run(settings):
    bot = VoiceKeeper(settings["guild_id"], settings["voice_channel_id"])
    serve_status(bot.status, settings["port"])
    async with bot:
        if sys.platform != "win32":  # leave the channel cleanly when the host stops the bot
            asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, lambda: asyncio.create_task(bot.close()))
        await bot.start(settings["token"])


if __name__ == "__main__":
    try:
        discord.utils.setup_logging()
        asyncio.run(run(read_settings(os.environ)))
    except ValueError as error:
        sys.exit(f"The bot cannot start:\n{error}")
    except discord.LoginFailure:
        sys.exit("Discord refused the TOKEN. Create a new one in the Developer Portal.")
    except KeyboardInterrupt:
        pass
