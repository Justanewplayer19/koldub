import discord
from discord.ext import commands
import asyncio

class Social(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.auto_gc_leave = False
        
    @commands.Cog.listener()
    async def on_group_join(self, channel):
        if self.auto_gc_leave:
            try:
                await channel.leave()
                print(f"auto left gc: {channel.name}")
            except:
                pass
    
    @commands.command()
    async def gcleave(self, ctx):
        if not isinstance(ctx.channel, discord.GroupChannel):
            await ctx.send("this command only works in group chats", delete_after=3)
            return
        
        try:
            await ctx.channel.leave()
        except Exception as e:
            await ctx.send(f"failed to leave: {e}", delete_after=5)
    
    @commands.command()
    async def autogcleave(self, ctx, status: str = None):
        if not status:
            status_text = "enabled" if self.auto_gc_leave else "disabled"
            await ctx.send(f"auto gc leave is {status_text}. use >autogcleave on/off", delete_after=5)
            return
        
        if status.lower() == "on":
            self.auto_gc_leave = True
            await ctx.send("auto gc leave enabled", delete_after=3)
        elif status.lower() == "off":
            self.auto_gc_leave = False
            await ctx.send("auto gc leave disabled", delete_after=3)
        else:
            await ctx.send("use on or off", delete_after=3)
    
    @commands.command()
    async def friend(self, ctx, user: discord.User):
        try:
            await user.send_friend_request()
            await ctx.send(f"sent friend request to {user.name}", delete_after=3)
        except discord.HTTPException as e:
            if e.status == 403:
                await ctx.send("cannot send friend request (privacy settings or already friends)", delete_after=5)
            else:
                await ctx.send(f"failed: {e}", delete_after=5)
    
    @commands.command()
    async def unfriend(self, ctx, user: discord.User):
        try:
            await user.remove_friend()
            await ctx.send(f"removed {user.name} from friends", delete_after=3)
        except Exception as e:
            await ctx.send(f"failed to unfriend: {e}", delete_after=5)
    
    @commands.command()
    async def friendall(self, ctx):
        if not ctx.guild:
            await ctx.send("use this in a server", delete_after=3)
            return
        
        count = 0
        failed = 0
        
        await ctx.send("sending friend requests...", delete_after=3)
        
        for member in ctx.guild.members:
            if member.bot or member == self.bot.user:
                continue
            
            try:
                await member.send_friend_request()
                count += 1
                await asyncio.sleep(2)
            except:
                failed += 1
        
        await ctx.send(f"sent {count} friend requests, {failed} failed", delete_after=5)
    
    @commands.command()
    async def unfriendall(self, ctx):
        friends = self.bot.user.friends
        count = 0
        
        await ctx.send(f"unfriending {len(friends)} users...", delete_after=3)
        
        for friend in friends:
            try:
                await friend.remove_friend()
                count += 1
                await asyncio.sleep(1)
            except:
                pass
        
        await ctx.send(f"unfriended {count} users", delete_after=5)

async def setup(bot):
    await bot.add_cog(Social(bot))