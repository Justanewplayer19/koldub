import discord
from discord.ext import commands
import asyncio
import random
import math
import aiohttp

class Utility(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.reminders = {}
        
    @commands.command()
    async def calc(self, ctx, *, expression: str):
        try:
            expression = expression.replace('^', '**')
            allowed_chars = set('0123456789+-*/.() ')
            if not all(c in allowed_chars or c == '*' for c in expression):
                await ctx.send("invalid expression", delete_after=5)
                return
            
            result = eval(expression, {"__builtins__": {}}, {})
            await ctx.send(f"{expression} = {result}", delete_after=10)
        except Exception as e:
            await ctx.send(f"error: {e}", delete_after=5)
    
    @commands.command()
    async def remind(self, ctx, time: int, *, message: str = "reminder"):
        if time > 1440:
            await ctx.send("max reminder time is 1440 minutes (24 hours)", delete_after=5)
            return
        
        await ctx.send(f"reminder set for {time} minutes", delete_after=3)
        await asyncio.sleep(time * 60)
        
        try:
            await ctx.send(f"{ctx.author.mention} reminder: {message}")
        except:
            pass
    
    @commands.command()
    async def coinflip(self, ctx):
        result = random.choice(["heads", "tails"])
        await ctx.send(f"coinflip: {result}", delete_after=5)
    
    @commands.command()
    async def dice(self, ctx, sides: int = 6):
        if sides < 2 or sides > 100:
            await ctx.send("dice must be between 2 and 100 sides", delete_after=5)
            return
        
        result = random.randint(1, sides)
        await ctx.send(f"rolled d{sides}: {result}", delete_after=5)
    
    @commands.command()
    async def say(self, ctx, *, text: str):
        await ctx.send(text)
    
    @commands.command()
    async def reverse(self, ctx, *, text: str):
        await ctx.send(text[::-1])
    
    @commands.command()
    async def mock(self, ctx, *, text: str):
        mocked = ''.join(c.upper() if i % 2 else c.lower() for i, c in enumerate(text))
        await ctx.send(mocked)
    
    @commands.command()
    async def nuke(self, ctx):
        if not ctx.author.guild_permissions.administrator:
            await ctx.send("you need admin permissions", delete_after=3)
            return
        
        channel = ctx.channel
        position = channel.position
        
        try:
            new_channel = await channel.clone(reason="channel nuked")
            await new_channel.edit(position=position)
            await channel.delete()
            
            await new_channel.send("channel nuked and recreated", delete_after=5)
        except Exception as e:
            await ctx.send(f"failed to nuke: {e}", delete_after=5)
    
    @commands.command()
    async def setbio(self, ctx, *, bio: str):
        try:
            await self.bot.user.edit(bio=bio)
            await ctx.send("bio updated", delete_after=3)
        except Exception as e:
            await ctx.send(f"failed to set bio: {e}", delete_after=5)
    
    @commands.command()
    async def setactivity(self, ctx, activity_type: str, *, text: str):
        activity_type = activity_type.lower()
        
        activity_types = {
            "playing": discord.ActivityType.playing,
            "watching": discord.ActivityType.watching,
            "listening": discord.ActivityType.listening,
            "competing": discord.ActivityType.competing
        }
        
        if activity_type not in activity_types:
            await ctx.send("activity type must be: playing, watching, listening, or competing", delete_after=5)
            return
        
        try:
            activity = discord.Activity(type=activity_types[activity_type], name=text)
            await self.bot.change_presence(activity=activity)
            await ctx.send(f"activity set: {activity_type} {text}", delete_after=3)
        except Exception as e:
            await ctx.send(f"failed to set activity: {e}", delete_after=5)
    
    @commands.command()
    async def ask(self, ctx, *, question: str):
        api_key = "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"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "openai/gpt-4o-mini",
            "messages": [
                {"role": "user", "content": question}
            ]
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json=payload
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        answer = data["choices"][0]["message"]["content"]
                        
                        if len(answer) > 2000:
                            chunks = [answer[i:i+2000] for i in range(0, len(answer), 2000)]
                            for chunk in chunks:
                                await ctx.send(chunk)
                        else:
                            await ctx.send(answer)
                    else:
                        await ctx.send(f"api error: {response.status}", delete_after=5)
        except Exception as e:
            await ctx.send(f"error: {e}", delete_after=5)
    
    @commands.command()
    async def setprefix(self, ctx, *, new_prefix: str = None):
        import json
        from pathlib import Path
        
        if not new_prefix:
            await ctx.send("provide a prefix or use 'none' to disable", delete_after=5)
            return
        
        config_path = Path("config.json")
        
        with open(config_path, "r") as f:
            config = json.load(f)
        
        if new_prefix.lower() == "none":
            config["prefix"] = "none"
            self.bot.command_prefix = commands.when_mentioned
            await ctx.send("prefix disabled, use mentions only", delete_after=3)
        else:
            config["prefix"] = new_prefix
            self.bot.command_prefix = commands.when_mentioned_or(new_prefix)
            await ctx.send(f"prefix changed to: {new_prefix}", delete_after=3)
        
        with open(config_path, "w") as f:
            json.dump(config, f, indent=4)
        
        self.bot.config = config
    
    @commands.command()
    async def timezone(self, ctx, *, zone: str = "America/Chicago"):
        zone_encoded = zone.replace(" ", "%20").replace("/", "%2F")
        url = f"https://timeapi.io/api/time/current/zone?timeZone={zone_encoded}"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        time = data.get("time", "unknown")
                        date = data.get("date", "unknown")
                        timezone_name = data.get("timeZone", zone)
                        
                        await ctx.send(f"**{timezone_name}**\n{date} {time}", delete_after=15)
                    else:
                        await ctx.send(f"invalid timezone. examples: America/New_York, Europe/London, Asia/Tokyo", delete_after=5)
        except Exception as e:
            await ctx.send(f"error: {e}", delete_after=5)
    
    @commands.command()
    async def restart(self, ctx):
        await ctx.send("restarting bot...", delete_after=2)
        await asyncio.sleep(1)
        await self.bot.close()
        import os
        import sys
        os.execv(sys.executable, ['python'] + sys.argv)

async def setup(bot):
    await bot.add_cog(Utility(bot))