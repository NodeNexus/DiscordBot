import asyncio
import json
import urllib.error
import urllib.request
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

import main

GOOD = {"TOKEN": "abc", "GUILD_ID": "123", "VOICE_CHANNEL_ID": "456"}


def test_settings():
    assert main.read_settings(GOOD) == {"token": "abc", "guild_id": 123, "voice_channel_id": 456, "port": 10000}
    with pytest.raises(ValueError) as error:
        main.read_settings({"GUILD_ID": "my server", "PORT": "0"})
    assert all(name in str(error.value) for name in ("TOKEN", "GUILD_ID", "VOICE_CHANNEL_ID", "PORT"))


def bot_with(channel, voice=None):
    """A bot whose server is replaced by a stand-in, so no test talks to Discord."""
    bot = main.VoiceKeeper(123, 456)
    guild = SimpleNamespace(get_channel=lambda number: channel if number == 456 else None, voice_client=voice)
    bot.get_guild = lambda number: guild if number == 123 else None
    return bot


def voice_channel(number=456):
    channel = MagicMock(spec=discord.VoiceChannel, id=number)
    channel.name = "Lounge"
    channel.connect = AsyncMock()
    return channel


def voice_client(channel, connected=True):
    return SimpleNamespace(channel=channel, is_connected=lambda: connected, move_to=AsyncMock(), disconnect=AsyncMock())


def test_joins_when_not_connected():
    channel = voice_channel()
    assert asyncio.run(bot_with(channel).keep_connected()) == "I joined Lounge."
    channel.connect.assert_awaited_once()


def test_stays_when_already_there():
    channel = voice_channel()
    asyncio.run(bot_with(channel, voice_client(channel)).keep_connected())
    channel.connect.assert_not_awaited()


def test_moves_back_when_someone_drags_it_away():
    channel, voice = voice_channel(), voice_client(voice_channel(999))
    asyncio.run(bot_with(channel, voice).keep_connected())
    voice.move_to.assert_awaited_once_with(channel)


def test_replaces_a_dead_connection():
    channel = voice_channel()
    voice = voice_client(channel, connected=False)
    asyncio.run(bot_with(channel, voice).keep_connected())
    voice.disconnect.assert_awaited_once()
    channel.connect.assert_awaited_once()


def test_errors_do_not_stop_the_bot():
    channel = voice_channel()
    channel.connect.side_effect = asyncio.TimeoutError()
    assert "did not answer in time" in asyncio.run(bot_with(channel).keep_connected())
    assert "cannot see" in asyncio.run(bot_with(None).keep_connected())


@pytest.mark.parametrize("ready, code", [(True, 200), (False, 503)])
def test_status_page(ready, code):
    server = main.serve_status(lambda: {"ready": ready}, 0)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/") as response:
            assert (response.status, json.load(response)) == (code, {"ready": ready})
    except urllib.error.HTTPError as error:
        assert error.code == code
    finally:
        server.shutdown()
