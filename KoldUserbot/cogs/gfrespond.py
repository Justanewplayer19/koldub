import discord
from discord.ext import commands
import json
from pathlib import Path
import asyncio

class GFRespond(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = Path("gfrespond.json")
        self.data = self.load_data()
        self.enabled = self.data.get("enabled", False)
        self.gf_user_id = 1 # put any id here
        self.channel_id = 1 # put any id here
        self.message_count = 0
        self.response_message = self.data.get("message", "hey princess, im at school rn and pretty busy. ill text you back when i can ❤️")
        self.followup_message = self.data.get("followup", "i promise ill respond when im free baby, just give me a bit ❤️")
        self.presets = {
            "school": "Hey princess, im at school rn and pretty busy. ill text you back when i can ❤️",
            "work": "Hey darling, im at work rn and cant really text. ill hit you up when im off ❤️",
            "busy": "Hey babe, im dealing with some stuff rn. ill text you back as soon as i can ❤️",
            "studying": "Hey princess, im studying rn and need to focus. ill text you later ❤️",
            "family": "Hey babe, im with family rn. ill text you when im free ❤️"
        }
        
    def load_data(self):
        if self.data_file.exists():
            with open(self.data_file, "r") as f:
                return json.load(f)
        return {"enabled": False, "message": "", "followup": ""}
    
    def save_data(self):
        self.data["enabled"] = self.enabled
        self.data["message"] = self.response_message
        self.data["followup"] = self.followup_message
        with open(self.data_file, "w") as f:
            json.dump(self.data, f, indent=4)
    
    @commands.Cog.listener()
    async def on_message(self, message):
        if not self.enabled:
            return
        
        if message.author.id != self.gf_user_id:
            return
        
        if message.channel.id != self.channel_id:
            return
        
        if message.author == self.bot.user or message.author.bot:
            return
        
        self.message_count += 1
        
        await asyncio.sleep(2)
        
        try:
            if self.message_count == 1:
                await message.channel.send(self.response_message)
            elif self.message_count == 3:
                await message.channel.send(self.followup_message)
        except:
            pass
    
    @commands.group(name="gfrespond", aliases=["gfr"], invoke_without_command=True)
    async def gfrespond(self, ctx):
        status = "enabled" if self.enabled else "disabled"
        await ctx.send(f"gf auto-respond is {status}. use >gfrespond on/off/message/followup/preset/presets", delete_after=5)
    
    @gfrespond.command(name="on")
    async def gfr_on(self, ctx):
        self.enabled = True
        self.message_count = 0
        self.save_data()
        await ctx.send("gf auto-respond enabled", delete_after=3)
    
    @gfrespond.command(name="off")
    async def gfr_off(self, ctx):
        self.enabled = False
        self.message_count = 0
        self.save_data()
        await ctx.send("gf auto-respond disabled", delete_after=3)
    
    @gfrespond.command(name="message")
    async def gfr_message(self, ctx, *, new_message: str):
        self.response_message = new_message
        self.save_data()
        await ctx.send(f"updated auto-respond message", delete_after=5)
    
    @gfrespond.command(name="followup")
    async def gfr_followup(self, ctx, *, new_message: str):
        self.followup_message = new_message
        self.save_data()
        await ctx.send(f"updated follow-up message", delete_after=5)
    
    @gfrespond.command(name="preset")
    async def gfr_preset(self, ctx, preset_name: str):
        if preset_name.lower() not in self.presets:
            await ctx.send(f"preset not found. available: {', '.join(self.presets.keys())}", delete_after=5)
            return
        
        self.response_message = self.presets[preset_name.lower()]
        self.save_data()
        await ctx.send(f"set message to preset: {preset_name}", delete_after=3)
    
    @gfrespond.command(name="presets")
    async def gfr_presets(self, ctx):
        preset_list = "\n".join([f"{name}: {msg}" for name, msg in self.presets.items()])
        await ctx.send(f"**available presets:**\n{preset_list}", delete_after=30)
    
    @gfrespond.command(name="reset")
    async def gfr_reset(self, ctx):
        self.message_count = 0
        await ctx.send("reset message count", delete_after=3)

async def setup(bot):
    await bot.add_cog(GFRespond(bot))