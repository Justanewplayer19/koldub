import discord
from discord.ext import commands
import json
from pathlib import Path
import asyncio
import random

class AutoReact(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.data_file = Path("autoreact.json")
        self.preset_file = Path("autoreact_presets.json")
        self.autoreact_data = self.load_data()
        self.presets = self.load_presets()
        self.enabled = True
        
    def load_data(self):
        if self.data_file.exists():
            with open(self.data_file, "r") as f:
                return json.load(f)
        return {}
    
    def load_presets(self):
        if self.preset_file.exists():
            with open(self.preset_file, "r") as f:
                return json.load(f)
        return {}
    
    def save_data(self):
        with open(self.data_file, "w") as f:
            json.dump(self.autoreact_data, f, indent=4)
    
    def save_presets(self):
        with open(self.preset_file, "w") as f:
            json.dump(self.presets, f, indent=4)
    
    @commands.Cog.listener()
    async def on_message(self, message):
        if not self.enabled or message.author.bot:
            return
            
        user_id = str(message.author.id)
        if user_id in self.autoreact_data:
            emojis = self.autoreact_data[user_id]
            if emojis:
                random_emoji = random.choice(emojis)
                try:
                    await message.add_reaction(random_emoji)
                except Exception as e:
                    print(f"failed to react with {random_emoji}: {e}")
    
    @commands.group(name="ar", invoke_without_command=True)
    async def autoreact(self, ctx):
        await ctx.send("use >ar add/remove/list/off/on/preset", delete_after=5)
    
    @autoreact.command(name="add")
    async def ar_add(self, ctx, user, *emojis):
        if user.lower() in ["self", "me"]:
            target_user = ctx.author
        else:
            try:
                target_user = await commands.UserConverter().convert(ctx, user)
            except:
                await ctx.send("invalid user. use @user, user id, or 'self'", delete_after=5)
                return
        
        if not emojis:
            await ctx.send("provide emojis to add", delete_after=5)
            return
        
        emoji_list = []
        for emoji in emojis:
            emoji = emoji.strip().rstrip(',')
            emoji_list.append(emoji)
        
        user_id = str(target_user.id)
        if user_id not in self.autoreact_data:
            self.autoreact_data[user_id] = []
        
        self.autoreact_data[user_id].extend(emoji_list)
        self.autoreact_data[user_id] = list(set(self.autoreact_data[user_id]))
        self.save_data()
        
        await ctx.send(f"added {len(emoji_list)} emojis to {target_user.name}", delete_after=5)
    
    @autoreact.command(name="remove")
    async def ar_remove(self, ctx, user):
        if user.lower() in ["self", "me"]:
            target_user = ctx.author
        else:
            try:
                target_user = await commands.UserConverter().convert(ctx, user)
            except:
                await ctx.send("invalid user. use @user, user id, or 'self'", delete_after=5)
                return
        
        user_id = str(target_user.id)
        if user_id in self.autoreact_data:
            del self.autoreact_data[user_id]
            self.save_data()
            await ctx.send(f"removed autoreact for {target_user.name}", delete_after=5)
        else:
            await ctx.send(f"no autoreact set for {target_user.name}", delete_after=5)
    
    @autoreact.command(name="list")
    async def ar_list(self, ctx):
        if not self.autoreact_data:
            await ctx.send("no autoreacts set", delete_after=5)
            return
        
        list_text = "**autoreact list:**\n\n"
        for user_id, emojis in self.autoreact_data.items():
            try:
                user = await self.bot.fetch_user(int(user_id))
                emoji_str = " ".join(emojis)
                list_text += f"{user.name} - {emoji_str}\n"
            except:
                list_text += f"unknown user ({user_id}) - {' '.join(emojis)}\n"
        
        await ctx.send(list_text, delete_after=30)
    
    @autoreact.command(name="off")
    async def ar_off(self, ctx):
        self.enabled = False
        await ctx.send("autoreact disabled", delete_after=3)
    
    @autoreact.command(name="on")
    async def ar_on(self, ctx):
        self.enabled = True
        await ctx.send("autoreact enabled", delete_after=3)
    
    @autoreact.group(name="preset", invoke_without_command=True)
    async def ar_preset(self, ctx):
        await ctx.send("use >ar preset create/delete/edit/list/use", delete_after=5)
    
    @ar_preset.command(name="create")
    async def preset_create(self, ctx, name: str, *emojis):
        if not emojis:
            await ctx.send("provide emojis for preset", delete_after=5)
            return
        
        emoji_list = [emoji.strip().rstrip(',') for emoji in emojis]
        self.presets[name.lower()] = emoji_list
        self.save_presets()
        
        await ctx.send(f"created preset '{name}' with {len(emoji_list)} emojis", delete_after=5)
    
    @ar_preset.command(name="delete")
    async def preset_delete(self, ctx, name: str):
        name = name.lower()
        if name in self.presets:
            del self.presets[name]
            self.save_presets()
            await ctx.send(f"deleted preset '{name}'", delete_after=5)
        else:
            await ctx.send(f"preset '{name}' not found", delete_after=5)
    
    @ar_preset.command(name="edit")
    async def preset_edit(self, ctx, name: str, *emojis):
        name = name.lower()
        if name not in self.presets:
            await ctx.send(f"preset '{name}' not found", delete_after=5)
            return
        
        if not emojis:
            await ctx.send("provide emojis to update preset", delete_after=5)
            return
        
        emoji_list = [emoji.strip().rstrip(',') for emoji in emojis]
        self.presets[name] = emoji_list
        self.save_presets()
        
        await ctx.send(f"updated preset '{name}' with {len(emoji_list)} emojis", delete_after=5)
    
    @ar_preset.command(name="list")
    async def preset_list(self, ctx):
        if not self.presets:
            await ctx.send("no presets created", delete_after=5)
            return
        
        list_text = "**autoreact presets:**\n\n"
        for name, emojis in self.presets.items():
            emoji_str = " ".join(emojis)
            list_text += f"{name} - {emoji_str}\n"
        
        await ctx.send(list_text, delete_after=30)
    
    @ar_preset.command(name="use")
    async def preset_use(self, ctx, preset_name: str, user):
        preset_name = preset_name.lower()
        if preset_name not in self.presets:
            await ctx.send(f"preset '{preset_name}' not found", delete_after=5)
            return
        
        if user.lower() in ["self", "me"]:
            target_user = ctx.author
        else:
            try:
                target_user = await commands.UserConverter().convert(ctx, user)
            except:
                await ctx.send("invalid user. use @user, user id, or 'self'", delete_after=5)
                return
        
        emoji_list = self.presets[preset_name]
        user_id = str(target_user.id)
        
        if user_id not in self.autoreact_data:
            self.autoreact_data[user_id] = []
        
        self.autoreact_data[user_id].extend(emoji_list)
        self.autoreact_data[user_id] = list(set(self.autoreact_data[user_id]))
        self.save_data()
        
        await ctx.send(f"applied preset '{preset_name}' to {target_user.name}", delete_after=5)

async def setup(bot):
    await bot.add_cog(AutoReact(bot))