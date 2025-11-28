import discord
from discord.ext import commands
import aiohttp
import asyncio
import json
from pathlib import Path
from datetime import datetime

class LastFM(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = Path("lastfm.json")
        self.data = self.load_data()
        
    def load_data(self):
        if self.data_file.exists():
            with open(self.data_file, "r") as f:
                return json.load(f)
        return {}
    
    def save_data(self):
        with open(self.data_file, "w") as f:
            json.dump(self.data, f, indent=4)
    
    @commands.group(name="fm", invoke_without_command=True)
    async def lastfm(self, ctx):
        if not self.data.get("username") or not self.data.get("api_key"):
            await ctx.send(
                "**last.fm setup required**\n\n"
                "1. get API key: https://www.last.fm/api/account/create\n"
                "2. use: >fm set [username] [apikey]\n\n"
                "⚠️ WARNING: only use this command in a private place (alt dm, dead gc, or your own server with no users). "
                "anyone who sees this command can steal your API key",
                delete_after=30
            )
            return
        
        await ctx.send("use >fm np (now playing) or >fm recent", delete_after=5)
    
    @lastfm.command(name="set")
    async def fm_set(self, ctx, username: str, api_key: str):
        self.data["username"] = username
        self.data["api_key"] = api_key
        self.save_data()
        
        await ctx.send(
            f"last.fm configured for user: {username}\n\n"
            "⚠️ delete this message immediately - your API key is visible\n"
            "use >fm np or >fm recent now",
            delete_after=10
        )
        
        await asyncio.sleep(2)
        try:
            await ctx.message.delete()
        except:
            pass
    
    @lastfm.command(name="np")
    async def fm_nowplaying(self, ctx):
        if not self.data.get("username") or not self.data.get("api_key"):
            await ctx.send("use >fm first to set up last.fm", delete_after=5)
            return
        
        username = self.data["username"]
        api_key = self.data["api_key"]
        
        url = f"http://ws.audioscrobbler.com/2.0/?method=user.getrecenttracks&user={username}&api_key={api_key}&format=json&limit=1"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if "recenttracks" not in data or "track" not in data["recenttracks"]:
                            await ctx.send("no recent tracks found", delete_after=5)
                            return
                        
                        track = data["recenttracks"]["track"]
                        if isinstance(track, list):
                            track = track[0]
                        
                        track_name = track.get("name", "unknown")
                        artist_name = track.get("artist", {})
                        if isinstance(artist_name, dict):
                            artist_name = artist_name.get("#text", "unknown")
                        
                        album_name = track.get("album", {})
                        if isinstance(album_name, dict):
                            album_name = album_name.get("#text", "unknown")
                        
                        is_nowplaying = "@attr" in track and "nowplaying" in track["@attr"]
                        
                        user_info_url = f"http://ws.audioscrobbler.com/2.0/?method=user.getinfo&user={username}&api_key={api_key}&format=json"
                        async with session.get(user_info_url) as user_response:
                            if user_response.status == 200:
                                user_data = await user_response.json()
                                total_scrobbles = user_data.get("user", {}).get("playcount", "unknown")
                            else:
                                total_scrobbles = "unknown"
                        
                        now = datetime.now()
                        timestamp = now.strftime("%I:%M %p")
                        
                        status = "now playing" if is_nowplaying else "last played"
                        
                        message = f"**{status} - {username}**\n\n**{track_name}**\n{artist_name} - {album_name}\n\n{total_scrobbles} total scrobbles\nrequested at {timestamp}"
                        
                        await ctx.send(message)
                    else:
                        await ctx.send(f"error: {response.status}", delete_after=5)
        except Exception as e:
            await ctx.send(f"error: {e}", delete_after=5)
    
    @lastfm.command(name="recent")
    async def fm_recent(self, ctx, limit: int = 5):
        if not self.data.get("username") or not self.data.get("api_key"):
            await ctx.send("use >fm first to set up last.fm", delete_after=5)
            return
        
        if limit > 10:
            limit = 10
        
        username = self.data["username"]
        api_key = self.data["api_key"]
        
        url = f"http://ws.audioscrobbler.com/2.0/?method=user.getrecenttracks&user={username}&api_key={api_key}&format=json&limit={limit}"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if "recenttracks" not in data or "track" not in data["recenttracks"]:
                            await ctx.send("no recent tracks found", delete_after=5)
                            return
                        
                        tracks = data["recenttracks"]["track"]
                        if not isinstance(tracks, list):
                            tracks = [tracks]
                        
                        message = f"**recent tracks - {username}**\n\n"
                        
                        for i, track in enumerate(tracks[:limit], 1):
                            track_name = track.get("name", "unknown")
                            artist_name = track.get("artist", {})
                            if isinstance(artist_name, dict):
                                artist_name = artist_name.get("#text", "unknown")
                            
                            message += f"{i}. {track_name} - {artist_name}\n"
                        
                        now = datetime.now()
                        timestamp = now.strftime("%I:%M %p")
                        message += f"\nrequested at {timestamp}"
                        
                        await ctx.send(message, delete_after=60)
                    else:
                        await ctx.send(f"error: {response.status}", delete_after=5)
        except Exception as e:
            await ctx.send(f"error: {e}", delete_after=5)

async def setup(bot):
    await bot.add_cog(LastFM(bot))