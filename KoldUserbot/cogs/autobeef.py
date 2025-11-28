import discord
from discord.ext import commands
import asyncio
import random
import json
from pathlib import Path

class AutoBeef(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = Path("autobeef.json")
        self.jokes_file = Path("jokes.txt")
        self.data = self.load_data()
        self.active_target = None
        self.task = None
        self.messages = []
        self.load_jokes()
        
    def load_data(self):
        if self.data_file.exists():
            with open(self.data_file, "r") as f:
                return json.load(f)
        return {"messages": []}
    
    def load_jokes(self):
        if self.jokes_file.exists():
            with open(self.jokes_file, "r") as f:
                jokes = [line.strip() for line in f if line.strip()]
                self.messages = []
                for joke in jokes:
                    if "{user}" not in joke:
                        joke = f"{joke} {{user}}"
                    self.messages.append(joke)
            print(f"loaded {len(self.messages)} jokes from jokes.txt")
        else:
            print("jokes.txt not found, create it with one roast per line")
    
    def save_data(self):
        self.data["messages"] = self.messages
        with open(self.data_file, "w") as f:
            json.dump(self.data, f, indent=4)
    
    async def beef_loop(self, channel, user):
        while self.active_target:
            try:
                message = random.choice(self.messages)
                formatted = message.replace("{user}", user.mention)
                await channel.send(formatted)
                await asyncio.sleep(0.5)
            except asyncio.CancelledError:
                break
            except:
                break
    
    @commands.group(name="autobeef", aliases=["ab"], invoke_without_command=True)
    async def autobeef(self, ctx):
        status = "active" if self.active_target else "inactive"
        await ctx.send(f"autobeef is {status}. use >ab start/stop/add/remove/list", delete_after=5)
    
    @autobeef.command(name="start")
    async def ab_start(self, ctx, user: discord.User):
        if self.active_target:
            await ctx.send("autobeef already active. stop it first", delete_after=3)
            return
        
        if not self.messages:
            await ctx.send("add messages first with >ab add", delete_after=5)
            return
        
        self.active_target = user
        self.task = asyncio.create_task(self.beef_loop(ctx.channel, user))
        await ctx.send(f"started autobeef on {user.name}", delete_after=3)
    
    @autobeef.command(name="stop")
    async def ab_stop(self, ctx):
        if not self.active_target:
            await ctx.send("no active autobeef", delete_after=3)
            return
        
        self.active_target = None
        if self.task:
            self.task.cancel()
            self.task = None
        
        await ctx.send("stopped autobeef", delete_after=3)
    
    @autobeef.command(name="add")
    async def ab_add(self, ctx, *, message: str):
        if "{user}" not in message:
            await ctx.send("message must include {user} placeholder", delete_after=5)
            return
        
        self.messages.append(message)
        self.save_data()
        await ctx.send(f"added message (total: {len(self.messages)})", delete_after=5)
    
    @autobeef.command(name="remove")
    async def ab_remove(self, ctx, index: int):
        if index < 1 or index > len(self.messages):
            await ctx.send(f"invalid index. use >ab list to see messages", delete_after=5)
            return
        
        removed = self.messages.pop(index - 1)
        self.save_data()
        await ctx.send(f"removed message {index}", delete_after=5)
    
    @autobeef.command(name="list")
    async def ab_list(self, ctx):
        if not self.messages:
            await ctx.send("no messages set", delete_after=5)
            return
        
        msg_list = "\n".join([f"{i+1}. {msg}" for i, msg in enumerate(self.messages)])
        await ctx.send(f"**autobeef messages:**\n{msg_list}", delete_after=30)
    
    @autobeef.command(name="clear")
    async def ab_clear(self, ctx):
        self.messages = []
        self.save_data()
        await ctx.send("cleared all messages", delete_after=3)
    
    @autobeef.command(name="reload")
    async def ab_reload(self, ctx):
        old_count = len(self.messages)
        self.messages = []
        self.load_jokes()
        new_count = len(self.messages)
        await ctx.send(f"reloaded jokes.txt ({new_count} messages loaded)", delete_after=5)

async def setup(bot):
    await bot.add_cog(AutoBeef(bot))