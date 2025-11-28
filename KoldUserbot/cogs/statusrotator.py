import discord
from discord.ext import commands
import asyncio
import json
from pathlib import Path

class StatusRotator(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = Path("statusrotator.json")
        self.data = self.load_data()
        self.enabled = False
        self.current_task = None
        self.statuses = self.data.get("statuses", [])
        self.interval = self.data.get("interval", 60)
        
    def load_data(self):
        if self.data_file.exists():
            with open(self.data_file, "r") as f:
                return json.load(f)
        return {"statuses": [], "interval": 60}
    
    def save_data(self):
        self.data["statuses"] = self.statuses
        self.data["interval"] = self.interval
        with open(self.data_file, "w") as f:
            json.dump(self.data, f, indent=4)
    
    async def rotate_statuses(self):
        index = 0
        while self.enabled:
            if not self.statuses:
                await asyncio.sleep(self.interval)
                continue
            
            status_data = self.statuses[index]
            status_type = status_data.get("type", "playing")
            status_text = status_data.get("text", "")
            
            activity_types = {
                "playing": discord.ActivityType.playing,
                "watching": discord.ActivityType.watching,
                "listening": discord.ActivityType.listening,
                "competing": discord.ActivityType.competing
            }
            
            try:
                activity = discord.Activity(
                    type=activity_types.get(status_type, discord.ActivityType.playing),
                    name=status_text
                )
                await self.bot.change_presence(activity=activity)
            except:
                pass
            
            index = (index + 1) % len(self.statuses)
            await asyncio.sleep(self.interval)
    
    @commands.group(name="statusrotate", aliases=["sr"], invoke_without_command=True)
    async def statusrotate(self, ctx):
        status = "enabled" if self.enabled else "disabled"
        await ctx.send(f"status rotator is {status}. use >sr on/off/add/remove/list/interval", delete_after=5)
    
    @statusrotate.command(name="on")
    async def sr_on(self, ctx):
        if not self.statuses:
            await ctx.send("add statuses first with >sr add", delete_after=5)
            return
        
        if self.enabled:
            await ctx.send("already enabled", delete_after=3)
            return
        
        self.enabled = True
        self.current_task = asyncio.create_task(self.rotate_statuses())
        await ctx.send(f"status rotator enabled with {len(self.statuses)} statuses", delete_after=3)
    
    @statusrotate.command(name="off")
    async def sr_off(self, ctx):
        if not self.enabled:
            await ctx.send("already disabled", delete_after=3)
            return
        
        self.enabled = False
        if self.current_task:
            self.current_task.cancel()
            self.current_task = None
        await ctx.send("status rotator disabled", delete_after=3)
    
    @statusrotate.command(name="add")
    async def sr_add(self, ctx, status_type: str, *, text: str):
        status_type = status_type.lower()
        valid_types = ["playing", "watching", "listening", "competing"]
        
        if status_type not in valid_types:
            await ctx.send(f"type must be: {', '.join(valid_types)}", delete_after=5)
            return
        
        self.statuses.append({"type": status_type, "text": text})
        self.save_data()
        await ctx.send(f"added status: {status_type} {text}", delete_after=5)
    
    @statusrotate.command(name="remove")
    async def sr_remove(self, ctx, index: int):
        if index < 1 or index > len(self.statuses):
            await ctx.send(f"invalid index. use >sr list to see statuses", delete_after=5)
            return
        
        removed = self.statuses.pop(index - 1)
        self.save_data()
        await ctx.send(f"removed: {removed['type']} {removed['text']}", delete_after=5)
    
    @statusrotate.command(name="list")
    async def sr_list(self, ctx):
        if not self.statuses:
            await ctx.send("no statuses set", delete_after=5)
            return
        
        status_list = "\n".join([
            f"{i+1}. {s['type']} - {s['text']}"
            for i, s in enumerate(self.statuses)
        ])
        await ctx.send(f"**status list:**\n{status_list}\n\ninterval: {self.interval}s", delete_after=30)
    
    @statusrotate.command(name="interval")
    async def sr_interval(self, ctx, seconds: int):
        if seconds < 10:
            await ctx.send("minimum interval is 10 seconds", delete_after=5)
            return
        
        self.interval = seconds
        self.save_data()
        await ctx.send(f"interval set to {seconds} seconds", delete_after=3)
    
    @statusrotate.command(name="clear")
    async def sr_clear(self, ctx):
        self.statuses = []
        self.save_data()
        await ctx.send("cleared all statuses", delete_after=3)

async def setup(bot):
    await bot.add_cog(StatusRotator(bot))