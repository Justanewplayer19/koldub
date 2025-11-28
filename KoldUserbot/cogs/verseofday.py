import discord
from discord.ext import commands
import aiohttp
import asyncio
from datetime import datetime, time
import json
from pathlib import Path

class VerseOfDay(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = Path("verseofday.json")
        self.data = self.load_data()
        self.enabled = self.data.get("enabled", False)
        self.channel_id = 1 # put any id here
        self.guild_id = 1 # put any id here
        self.task = None
        self.api_url = "https://beta.ourmanna.com/api/v1/get/?format=json"
        
        if self.enabled:
            self.task = asyncio.create_task(self.daily_verse_loop())
    
    def load_data(self):
        if self.data_file.exists():
            with open(self.data_file, "r") as f:
                return json.load(f)
        return {"enabled": False}
    
    def save_data(self):
        self.data["enabled"] = self.enabled
        with open(self.data_file, "w") as f:
            json.dump(self.data, f, indent=4)
    
    async def get_verse(self):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.api_url) as response:
                    if response.status == 200:
                        data = await response.json()
                        verse = data.get("verse", {})
                        details = verse.get("details", {})
                        text = details.get("text", "No verse available")
                        reference = details.get("reference", "Unknown")
                        return f"**{reference}**\n{text}"
        except Exception as e:
            print(f"error fetching verse: {e}")
        return None
    
    async def send_verse(self):
        guild = self.bot.get_guild(self.guild_id)
        if not guild:
            print("guild not found")
            return
        
        channel = guild.get_channel(self.channel_id)
        if not channel:
            print("channel not found")
            return
        
        verse_text = await self.get_verse()
        if verse_text:
            try:
                await channel.send(f"**Verse of the Day**\n\n{verse_text}")
                print("sent verse of the day")
            except Exception as e:
                print(f"failed to send verse: {e}")
    
    async def daily_verse_loop(self):
        await self.bot.wait_until_ready()
        
        while self.enabled:
            now = datetime.now()
            target_time = now.replace(hour=12, minute=0, second=0, microsecond=0)
            
            if now >= target_time:
                target_time = target_time.replace(day=target_time.day + 1)
            
            wait_seconds = (target_time - now).total_seconds()
            
            await asyncio.sleep(wait_seconds)
            
            if self.enabled:
                await self.send_verse()
    
    @commands.group(name="verseofday", aliases=["votd"], invoke_without_command=True)
    async def verseofday(self, ctx):
        status = "enabled" if self.enabled else "disabled"
        await ctx.send(f"verse of the day is {status}. use >votd on/off/test", delete_after=5)
    
    @verseofday.command(name="on")
    async def votd_on(self, ctx):
        if self.enabled:
            await ctx.send("already enabled", delete_after=3)
            return
        
        self.enabled = True
        self.save_data()
        
        if self.task:
            self.task.cancel()
        self.task = asyncio.create_task(self.daily_verse_loop())
        
        await ctx.send("verse of the day enabled (sends at 12PM daily)", delete_after=5)
    
    @verseofday.command(name="off")
    async def votd_off(self, ctx):
        if not self.enabled:
            await ctx.send("already disabled", delete_after=3)
            return
        
        self.enabled = False
        self.save_data()
        
        if self.task:
            self.task.cancel()
            self.task = None
        
        await ctx.send("verse of the day disabled", delete_after=3)
    
    @verseofday.command(name="test")
    async def votd_test(self, ctx):
        await ctx.send("fetching verse...", delete_after=2)
        await self.send_verse()

async def setup(bot):
    await bot.add_cog(VerseOfDay(bot))