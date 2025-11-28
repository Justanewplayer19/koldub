import discord
from discord.ext import commands
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import asyncio

class AFK(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.afk_file = Path("afk.json")
        self.afk_data = self.load_afk()
        self.armed = False
        
    def load_afk(self):
        if self.afk_file.exists():
            with open(self.afk_file, "r") as f:
                return json.load(f)
        return {}
    
    def save_afk(self):
        with open(self.afk_file, "w") as f:
            json.dump(self.afk_data, f, indent=4)
    
    def get_cst_time(self):
        cst = timezone(timedelta(hours=-6))
        return datetime.now(cst)
    
    def format_duration(self, start_time):
        start = datetime.fromisoformat(start_time)
        now = datetime.now(timezone.utc)
        duration = now - start
        
        hours, remainder = divmod(duration.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        if duration.days > 0:
            hours += duration.days * 24
        
        return f"{hours}h {minutes}m {seconds}s"
    
    @commands.Cog.listener()
    async def on_message(self, message):
        user_id = str(self.bot.user.id)
        
        if message.author == self.bot.user:
            if user_id in self.afk_data:
                if not self.armed:
                    return
                
                if message.content.startswith("set you as afk:") or message.content.startswith("welcome back") or message.content.startswith("im afk:"):
                    return
                
                prefix = self.bot.config.get("prefix", ">")
                if prefix.lower() == "none":
                    prefix = ""
                
                is_command = False
                if prefix and message.content.startswith(prefix):
                    is_command = True
                elif self.bot.user.mentioned_in(message) and message.content.startswith(f"<@{self.bot.user.id}>"):
                    is_command = True
                
                if not is_command:
                    del self.afk_data[user_id]
                    self.save_afk()
                    self.armed = False
                    try:
                        await message.channel.send("welcome back, removed your afk", delete_after=5)
                    except:
                        pass
            return
        
        if user_id in self.afk_data:
            afk_info = self.afk_data[user_id]
            reason = afk_info.get("reason", "no reason")
            duration = self.format_duration(afk_info["time"])
            reply_content = f"im afk: {reason}\ngone for: {duration}"
            
            if isinstance(message.channel, discord.DMChannel):
                try:
                    await message.reply(reply_content, mention_author=False)
                except:
                    pass
            elif message.guild:
                if self.bot.user in message.mentions or (message.reference and message.reference.resolved and message.reference.resolved.author == self.bot.user):
                    try:
                        await message.reply(reply_content, mention_author=False)
                    except:
                        pass
    
    @commands.command()
    async def afk(self, ctx, *, reason: str = "no reason"):
        user_id = str(ctx.author.id)
        cst_time = self.get_cst_time()
        
        self.afk_data[user_id] = {
            "reason": reason,
            "time": datetime.now(timezone.utc).isoformat(),
            "cst_time": cst_time.strftime("%I:%M %p CST")
        }
        self.save_afk()
        self.armed = False
        
        await ctx.send(f"set you as afk: {reason} (left at {cst_time.strftime('%I:%M %p CST')})", delete_after=5)
        
        await asyncio.sleep(1.5)
        self.armed = True
    
    @commands.command()
    async def unafk(self, ctx):
        user_id = str(ctx.author.id)
        if user_id in self.afk_data:
            del self.afk_data[user_id]
            self.save_afk()
            self.armed = False
            await ctx.send("removed your afk", delete_after=3)
        else:
            await ctx.send("you're not afk", delete_after=3)

async def setup(bot):
    await bot.add_cog(AFK(bot))