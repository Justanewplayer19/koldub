import sys
import os
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.11/site-packages'))

print(f"python version: {sys.version}")
print(f"python paths: {sys.path}")

import discord
print(f"discord.py version: {discord.__version__}")
print(f"discord attributes: {dir(discord)[:10]}")

from discord.ext import commands
import asyncio
import json
from pathlib import Path
import warnings
import logging

warnings.filterwarnings('ignore')
logging.getLogger('discord').setLevel(logging.CRITICAL)
logging.getLogger('discord.gateway').setLevel(logging.CRITICAL)
logging.getLogger('discord.state').setLevel(logging.CRITICAL)

class SelfBot(commands.Bot):
    def __init__(self, config):
        self.config = config
        
        prefix = config.get("prefix", ">")
        if prefix.lower() == "none":
            prefix = ""
            
        super().__init__(
            command_prefix=commands.when_mentioned if prefix == "" else commands.when_mentioned_or(prefix),
            self_bot=True,
            help_command=None
        )
        
    async def setup_hook(self):
        print("loading cogs...")
        
        cogs_path = Path("cogs")
        if not cogs_path.exists():
            print("no cogs folder found, creating one")
            cogs_path.mkdir()
            return
            
        loaded = 0
        failed = 0
        
        for file in cogs_path.glob("*.py"):
            if file.stem.startswith("_"):
                continue
                
            try:
                await self.load_extension(f"cogs.{file.stem}")
                print(f"loaded {file.stem}")
                loaded += 1
            except Exception as e:
                print(f"failed to load {file.stem}: {e}")
                failed += 1
                
        print(f"done. {loaded} loaded, {failed} failed")
    
    async def on_ready(self):
        prefix_display = self.config.get("prefix", ">")
        if prefix_display.lower() == "none":
            prefix_display = "mention only"
        print(f"logged in as {self.user}")
        print(f"in {len(self.guilds)} servers")
        print(f"prefix: {prefix_display}")
        
    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f"missing argument: {error.param.name}", delete_after=self.config.get("delete_after", 5))
        elif isinstance(error, commands.BadArgument):
            await ctx.send(f"bad argument: {error}", delete_after=self.config.get("delete_after", 5))
        else:
            print(f"error in {ctx.command}: {error}")
            
    async def on_command_completion(self, ctx):
        if self.config.get("auto_delete_commands", False):
            try:
                await ctx.message.delete()
            except:
                pass

def load_config():
    config_path = Path("config.json")
    
    if not config_path.exists():
        print("config.json not found, creating default")
        default_config = {
            "token": "YOUR_TOKEN_HERE",
            "prefix": ">",
            "prefix_info": "set to 'none' to disable prefix (only mentions will work)",
            "delete_after": 5,
            "embed_color": "0x2b2d31",
            "status": {
                "enabled": True,
                "type": "playing",
                "text": "with fire"
            },
            "auto_delete_commands": True
        }
        with open(config_path, "w") as f:
            json.dump(default_config, f, indent=4)
        print("fill in your token in config.json and restart")
        return None
        
    with open(config_path, "r") as f:
        config = json.load(f)
        
    if config.get("token") == "YOUR_TOKEN_HERE" or not config.get("token"):
        print("set your token in config.json")
        return None
        
    return config

async def main():
    config = load_config()
    if not config:
        return
        
    bot = SelfBot(config)
    
    try:
        await bot.start(config["token"])
    except discord.LoginFailure:
        print("invalid token, check config.json")
    except KeyboardInterrupt:
        print("\nshutting down...")
        await bot.close()
    except Exception as e:
        print(f"error: {e}")
        await bot.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nbye")