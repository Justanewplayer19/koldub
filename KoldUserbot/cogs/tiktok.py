import discord
from discord.ext import commands
import aiohttp
import re

class TikTok(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.api_url = "https://www.tikwm.com/api/?url={url}&hd=1"
        
    @commands.command()
    async def tiktok(self, ctx, url: str):
        if "tiktok.com" not in url and "vm.tiktok.com" not in url:
            await ctx.send("provide a valid tiktok url", delete_after=5)
            return
        
        msg = await ctx.send("retrieving from api...")
        
        try:
            api_url = f"https://www.tikwm.com/api/?url={url}&hd=1"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(api_url) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if data.get("code") != 0:
                            await msg.edit(content="failed to get video from api")
                            return
                        
                        video_data = data.get("data", {})
                        video_url = video_data.get("hdplay") or video_data.get("play")
                        
                        if not video_url:
                            await msg.edit(content="no video found")
                            return
                        
                        title = video_data.get("title", "tiktok video")
                        author = video_data.get("author", {}).get("unique_id", "unknown")
                        author_url = f"https://www.tiktok.com/@{author}?lang=en"
                        
                        credits = "this command was not created by kyri instead given from smnt (kyo) or 1211009833663336458."
                        
                        await msg.delete()
                        info_msg = await ctx.send(f"**{title}**\nby [@{author}]({author_url})\n\n{credits}")
                        await info_msg.edit(suppress=True)
                        await ctx.send(f"[here you go]({video_url}) ??")
                    else:
                        await msg.edit(content=f"api error: {response.status}")
        except Exception as e:
            await msg.edit(content=f"error: {e}")

async def setup(bot):
    await bot.add_cog(TikTok(bot))