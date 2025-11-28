import discord
from discord.ext import commands
import aiohttp
import re
import json
from pathlib import Path
from typing import Optional, Dict, Tuple, List

class SuperReact(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_emoji: Optional[str] = None
        self.dsuperreact_targets: Dict[int, Tuple[List[str], int]] = {}
        self.custom_emoji_pattern = re.compile(r"<a?:(\w+):(\d+)>")
        self.preset_file = Path("superreact_presets.json")
        self.presets = self.load_presets()
        
    def load_presets(self):
        if self.preset_file.exists():
            with open(self.preset_file, "r") as f:
                return json.load(f)
        return {}
    
    def save_presets(self):
        with open(self.preset_file, "w") as f:
            json.dump(self.presets, f, indent=4)
        
    def encode_emoji(self, emoji: str) -> str:
        custom_match = self.custom_emoji_pattern.match(emoji)
        if custom_match:
            animated = "a" if emoji.startswith("<a") else ""
            return f"{animated}:{custom_match.group(1)}:{custom_match.group(2)}"
        return "".join(f"%{b:02X}" for b in emoji.encode("utf-8"))
    
    async def react_to_message(self, message: discord.Message, emoji: str):
        encoded_emoji = self.encode_emoji(emoji)
        url = f"https://discord.com/api/v9/channels/{message.channel.id}/messages/{message.id}/reactions/{encoded_emoji}/@me"
        
        token = self.bot.config.get("token")
        headers = {
            "Authorization": token,
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.put(url, headers=headers) as response:
                    if response.status not in (200, 204):
                        print(f"superreact failed: {response.status}")
        except Exception as e:
            print(f"superreact error: {e}")
    
    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author == self.bot.user or message.author.bot:
            return
        
        if self.active_emoji:
            await self.react_to_message(message, self.active_emoji)
        
        if message.author.id in self.dsuperreact_targets:
            emoji_list, index = self.dsuperreact_targets[message.author.id]
            current_emoji = emoji_list[index]
            await self.react_to_message(message, current_emoji)
            
            next_index = (index + 1) % len(emoji_list)
            self.dsuperreact_targets[message.author.id] = (emoji_list, next_index)
    
    @commands.command()
    async def superreact(self, ctx, *, emoji: str):
        self.active_emoji = emoji
        await ctx.send(f"superreact set to {emoji}", delete_after=3)
    
    @commands.command()
    async def dsuperreact(self, ctx, user: discord.User, *, emojis: str):
        emoji_list = [emoji.strip() for emoji in emojis.split() if emoji.strip()]
        if not emoji_list:
            await ctx.send("provide valid emojis", delete_after=3)
            return
        
        self.dsuperreact_targets[user.id] = (emoji_list, 0)
        await ctx.send(f"dsuperreact set for {user.name} with {len(emoji_list)} emojis", delete_after=3)
    
    @commands.command()
    async def dsuperreactstop(self, ctx, user: discord.User):
        if user.id in self.dsuperreact_targets:
            del self.dsuperreact_targets[user.id]
            await ctx.send(f"stopped dsuperreact for {user.name}", delete_after=3)
        else:
            await ctx.send(f"no active dsuperreact for {user.name}", delete_after=3)
    
    @commands.command()
    async def stopsuperreact(self, ctx):
        self.active_emoji = None
        self.dsuperreact_targets.clear()
        await ctx.send("stopped all superreact", delete_after=3)
    
    @commands.group(name="srpreset", invoke_without_command=True)
    async def sr_preset(self, ctx):
        await ctx.send("use >srpreset create/delete/list/use", delete_after=5)
    
    @sr_preset.command(name="create")
    async def preset_create(self, ctx, name: str, *emojis):
        if not emojis:
            await ctx.send("provide emojis for preset", delete_after=5)
            return
        
        emoji_list = [emoji.strip() for emoji in emojis]
        self.presets[name.lower()] = emoji_list
        self.save_presets()
        
        await ctx.send(f"created preset '{name}' with {len(emoji_list)} emojis", delete_after=5)
    
    @sr_preset.command(name="delete")
    async def preset_delete(self, ctx, name: str):
        name = name.lower()
        if name in self.presets:
            del self.presets[name]
            self.save_presets()
            await ctx.send(f"deleted preset '{name}'", delete_after=5)
        else:
            await ctx.send(f"preset '{name}' not found", delete_after=5)
    
    @sr_preset.command(name="list")
    async def preset_list(self, ctx):
        if not self.presets:
            await ctx.send("no presets created", delete_after=5)
            return
        
        list_text = "**superreact presets:**\n\n"
        for name, emojis in self.presets.items():
            emoji_str = " ".join(emojis)
            list_text += f"{name} - {emoji_str}\n"
        
        await ctx.send(list_text, delete_after=30)
    
    @sr_preset.command(name="use")
    async def preset_use(self, ctx, preset_name: str, user=None):
        preset_name = preset_name.lower()
        if preset_name not in self.presets:
            await ctx.send(f"preset '{preset_name}' not found", delete_after=5)
            return
        
        emoji_list = self.presets[preset_name]
        
        if user:
            try:
                target_user = await commands.UserConverter().convert(ctx, user)
            except:
                await ctx.send("invalid user", delete_after=5)
                return
            
            self.dsuperreact_targets[target_user.id] = (emoji_list, 0)
            await ctx.send(f"applied preset '{preset_name}' to {target_user.name}", delete_after=5)
        else:
            if len(emoji_list) == 1:
                self.active_emoji = emoji_list[0]
                await ctx.send(f"set superreact to preset '{preset_name}'", delete_after=3)
            else:
                await ctx.send("preset has multiple emojis, specify a user for dsuperreact", delete_after=5)
    
    @commands.command()
    async def credits(self, ctx):
        await ctx.send("superreact system by alex/1mkg (1411175052791250964)", delete_after=10)

async def setup(bot):
    await bot.add_cog(SuperReact(bot))