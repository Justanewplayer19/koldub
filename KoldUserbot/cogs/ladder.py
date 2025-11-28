import discord
from discord.ext import commands
import json
from pathlib import Path
import asyncio
import random

class Ladder(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = Path("ladder.json")
        self.data = self.load_data()
        self.active_targets = {}
        self.responses = self.data.get("responses", [
            "pipe down lil dicked dork",
            "nah you done dork",
            "sit down kid",
            "not this time",
            "cucked by kyri",
            "cope harder",
            "even a 3 year old can learn to stay quiet",
            "keep trying maybe youll achieve something in your life.",
            "hold this L for me sissy bitch",
            "holy shit you only talk to hear yourself"
        ])
        
    def load_data(self):
        if self.data_file.exists():
            with open(self.data_file, "r") as f:
                return json.load(f)
        return {"responses": []}
    
    def save_data(self):
        self.data["responses"] = self.responses
        with open(self.data_file, "w") as f:
            json.dump(self.data, f, indent=4)
    
    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or message.author == self.bot.user:
            return
        
        user_id = message.author.id
        
        if user_id in self.active_targets:
            channel_id = self.active_targets[user_id]
            if message.channel.id == channel_id:
                try:
                    await message.channel.send(random.choice(self.responses))
                except:
                    pass
    
    @commands.command()
    async def ladder(self, ctx, target=None):
        if target and target.lower() == "off":
            if self.active_targets:
                self.active_targets.clear()
                await ctx.send("ladder disabled for all users", delete_after=3)
            else:
                await ctx.send("no active ladder targets", delete_after=3)
            return
        
        if target and target.lower() == "list":
            msg_list = "\n".join([f"{i+1}. {msg}" for i, msg in enumerate(self.responses)])
            await ctx.send(f"**ladder responses:**\n{msg_list}", delete_after=30)
            return
        
        if target and target.lower() == "add":
            await ctx.send("use >ladder add [message]", delete_after=3)
            return
        
        if target and target.lower() == "remove":
            await ctx.send("use >ladder remove [message]", delete_after=3)
            return
        
        if not target:
            await ctx.send("use >ladder @user or >ladder off or >ladder list/add/remove", delete_after=5)
            return
        
        try:
            user = await commands.UserConverter().convert(ctx, target)
        except:
            await ctx.send("invalid user", delete_after=3)
            return
        
        if user == self.bot.user:
            await ctx.send("cannot target yourself", delete_after=3)
            return
        
        user_id = str(user.id)
        self.active_targets[user.id] = ctx.channel.id
        await ctx.send(f"ladder activated on {user.name}", delete_after=3)
    
    @commands.command(name="ladderadd")
    async def ladder_add(self, ctx, *, response: str):
        if response in self.responses:
            await ctx.send("response already exists", delete_after=3)
            return
        
        self.responses.append(response)
        self.save_data()
        await ctx.send(f"added response: {response}", delete_after=5)
    
    @commands.command(name="ladderremove")
    async def ladder_remove(self, ctx, *, response: str):
        if response in self.responses:
            self.responses.remove(response)
            self.save_data()
            await ctx.send(f"removed response: {response}", delete_after=5)
        else:
            await ctx.send("response not found", delete_after=3)

async def setup(bot):
    await bot.add_cog(Ladder(bot))