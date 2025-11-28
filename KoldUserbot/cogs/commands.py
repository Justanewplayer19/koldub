import discord
from discord.ext import commands
import asyncio
import random
import aiohttp
import json
import os

class Commands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.snipe_cache = {}
        self.stream_scroll = None
        self.giphy_api_key = "x6ZbT7gVp8dM5DtK9tBl25lPWUhFuMCP"
        self.load_snipes()
        
    def load_snipes(self):
        if os.path.exists("snipes.json"):
            try:
                with open("snipes.json", "r") as f:
                    data = json.load(f)
                    for channel_id, messages in data.items():
                        self.snipe_cache[int(channel_id)] = messages
            except:
                pass
    
    def save_snipes(self):
        try:
            save_data = {}
            for channel_id, messages in self.snipe_cache.items():
                save_data[str(channel_id)] = messages
            with open("snipes.json", "w") as f:
                json.dump(save_data, f, indent=2, default=str)
        except:
            pass
        
    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot or not message.content or message.content.startswith(self.bot.config.get("prefix", ">")):
            return
        
        if message.channel.id not in self.snipe_cache:
            self.snipe_cache[message.channel.id] = []
        
        self.snipe_cache[message.channel.id].insert(0, {
            "content": message.content,
            "author": str(message.author.id),
            "author_name": message.author.display_name,
            "timestamp": message.created_at.isoformat()
        })
        
        if len(self.snipe_cache[message.channel.id]) > 50:
            self.snipe_cache[message.channel.id].pop()
        
        self.save_snipes()
    
    @commands.command()
    async def ping(self, ctx):
        latency = round(self.bot.latency * 1000)
        await ctx.send(f"pong {latency}ms", delete_after=self.bot.config.get("delete_after", 5))
    
    @commands.command()
    async def purge(self, ctx, amount: int = 10):
        if amount > 100:
            await ctx.send("max 100 messages", delete_after=3)
            return
            
        deleted = 0
        async for msg in ctx.channel.history(limit=amount + 1):
            if msg.author == self.bot.user:
                try:
                    await msg.delete()
                    deleted += 1
                    await asyncio.sleep(0.5)
                except:
                    pass
                    
        confirm = await ctx.send(f"deleted {deleted} messages", delete_after=3)
        await asyncio.sleep(3)
        try:
            await confirm.delete()
        except:
            pass
    
    @commands.command()
    async def snipe(self, ctx, index: int = 1):
        data = self.snipe_cache.get(ctx.channel.id)
        if not data:
            return
        
        if index < 1 or index > len(data):
            return
        
        msg = data[index - 1]
        from datetime import datetime
        timestamp = datetime.fromisoformat(msg["timestamp"]).strftime("%I:%M %p")
        await ctx.send(f"**{msg['author_name']}** ({timestamp}): {msg['content']}")
    
    @commands.command()
    async def clearsnipes(self, ctx):
        if ctx.channel.id in self.snipe_cache:
            del self.snipe_cache[ctx.channel.id]
            self.save_snipes()
        await ctx.send("snipes cleared", delete_after=3)
    
    @commands.command()
    async def spam(self, ctx, amount: int, *, message: str):
        if amount > 50:
            await ctx.send("max 50 messages", delete_after=3)
            return
            
        for i in range(amount):
            await ctx.send(message)
            await asyncio.sleep(0.8)
    
    @commands.command()
    async def edit(self, ctx, *, text: str):
        if not ctx.message.reference:
            await ctx.send("reply to a message to edit it", delete_after=3)
            return
            
        try:
            msg = await ctx.channel.fetch_message(ctx.message.reference.message_id)
            if msg.author != self.bot.user:
                await ctx.send("can only edit your own messages", delete_after=3)
                return
            await msg.edit(content=text)
        except:
            await ctx.send("failed to edit", delete_after=3)
    
    @commands.command()
    async def embed(self, ctx, *, text: str):
        embed = discord.Embed(
            description=text,
            color=int(self.bot.config.get("embed_color", "0x2b2d31"), 16)
        )
        await ctx.send(embeds=[embed])
    
    @commands.command()
    async def avatar(self, ctx, user: discord.User = None):
        user = user or ctx.author
        await ctx.send(f"**{user.display_name}'s avatar:**\n{user.display_avatar.url}", delete_after=30)
    
    @commands.command()
    async def serverinfo(self, ctx):
        guild = ctx.guild
        created = f"<t:{int(guild.created_at.timestamp())}:R>"
        info = f"**{guild.name}**\n\nowner: {guild.owner.mention}\nmembers: {guild.member_count}\nchannels: {len(guild.channels)}\nroles: {len(guild.roles)}\ncreated: {created}"
        await ctx.send(info, delete_after=30)
    
    @commands.command()
    async def userinfo(self, ctx, user: discord.Member = None):
        user = user or ctx.author
        joined = f"<t:{int(user.joined_at.timestamp())}:R>"
        created = f"<t:{int(user.created_at.timestamp())}:R>"
        info = f"**{user.display_name}**\n\nid: {user.id}\nnickname: {user.nick or 'none'}\nstatus: {user.status}\njoined: {joined}\ncreated: {created}\nroles: {len(user.roles) - 1}"
        await ctx.send(info, delete_after=30)
    
    @commands.command()
    async def nick(self, ctx, *, nickname: str = None):
        try:
            await ctx.guild.me.edit(nick=nickname)
            await ctx.send(f"nickname changed to {nickname or 'none'}", delete_after=3)
        except:
            await ctx.send("failed to change nickname", delete_after=3)
    
    @commands.command()
    async def clone(self, ctx, user: discord.Member = None):
        user = user or (ctx.message.reference and await ctx.channel.fetch_message(ctx.message.reference.message_id)).author
        if not user:
            await ctx.send("mention someone or reply to their message", delete_after=3)
            return
            
        try:
            await ctx.guild.me.edit(nick=user.display_name)
            await self.bot.user.edit(avatar=await user.display_avatar.read())
            await ctx.send(f"cloned {user.display_name}", delete_after=3)
        except:
            await ctx.send("failed to clone", delete_after=3)
    
    @commands.command()
    async def setpfp(self, ctx, url: str = None):
        if ctx.message.attachments:
            url = ctx.message.attachments[0].url
        elif ctx.message.reference:
            ref_msg = await ctx.channel.fetch_message(ctx.message.reference.message_id)
            if ref_msg.attachments:
                url = ref_msg.attachments[0].url
            elif ref_msg.embeds and ref_msg.embeds[0].image:
                url = ref_msg.embeds[0].image.url
        
        if not url:
            await ctx.send("provide image url or attach image or reply to image", delete_after=5)
            return
        
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as resp:
                    if resp.status == 200:
                        data = await resp.read()
                        await self.bot.user.edit(avatar=data)
                        await ctx.send("pfp updated", delete_after=3)
                    else:
                        await ctx.send("failed to download image", delete_after=3)
        except Exception as e:
            await ctx.send(f"failed to set pfp: {e}", delete_after=5)
    
    @commands.command()
    async def setbanner(self, ctx, url: str = None):
        if ctx.message.attachments:
            url = ctx.message.attachments[0].url
        elif ctx.message.reference:
            ref_msg = await ctx.channel.fetch_message(ctx.message.reference.message_id)
            if ref_msg.attachments:
                url = ref_msg.attachments[0].url
            elif ref_msg.embeds and ref_msg.embeds[0].image:
                url = ref_msg.embeds[0].image.url
        
        if not url:
            await ctx.send("provide image url or attach image or reply to image", delete_after=5)
            return
        
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as resp:
                    if resp.status == 200:
                        data = await resp.read()
                        await self.bot.user.edit(banner=data)
                        await ctx.send("banner updated", delete_after=3)
                    else:
                        await ctx.send("failed to download image", delete_after=3)
        except Exception as e:
            await ctx.send(f"failed to set banner: {e}", delete_after=5)
    
    @commands.command()
    async def stream(self, ctx, *, text: str = None):
        if not text:
            if self.stream_scroll:
                self.stream_scroll.cancel()
                self.stream_scroll = None
            await self.bot.change_presence(activity=None)
            await ctx.send("stream disabled", delete_after=3)
            return
        
        if self.stream_scroll:
            self.stream_scroll.cancel()
            self.stream_scroll = None
        
        twitch_url = self.bot.config.get("twitch_url", "https://twitch.tv/ninja")
        
        if "|" in text:
            parts = text.split("|")
            static_text = parts[0].strip()
            scroll_texts = [t.strip() for t in parts[1].split("|") if t.strip()]
            
            if len(scroll_texts) > 1:
                index = 0
                
                async def scroll_stream():
                    nonlocal index
                    while True:
                        try:
                            current = scroll_texts[index]
                            full_text = f"{static_text} {current}" if static_text else current
                            activity = discord.Streaming(name=full_text, url=twitch_url)
                            await self.bot.change_presence(activity=activity)
                            index = (index + 1) % len(scroll_texts)
                            await asyncio.sleep(4)
                        except asyncio.CancelledError:
                            break
                        except:
                            break
                
                self.stream_scroll = asyncio.create_task(scroll_stream())
                await ctx.send(f"scrolling stream set ({len(scroll_texts)} phrases)", delete_after=5)
            else:
                full_text = f"{static_text} {scroll_texts[0]}" if scroll_texts else static_text
                activity = discord.Streaming(name=full_text, url=twitch_url)
                await self.bot.change_presence(activity=activity)
                await ctx.send(f"stream set: {full_text}", delete_after=5)
        else:
            activity = discord.Streaming(name=text, url=twitch_url)
            await self.bot.change_presence(activity=activity)
            await ctx.send(f"stream set: {text}", delete_after=5)
    
    @commands.command(name="8ball")
    async def eightball(self, ctx, *, question: str):
        responses = [
            "yes", "no", "maybe", "definitely", "absolutely not",
            "ask again later", "better not tell you", "cannot predict now",
            "doubtful", "looking good", "not looking good", "probably",
            "signs point to yes", "very doubtful", "without a doubt"
        ]
        await ctx.send(f"{random.choice(responses)}", delete_after=10)
    
    async def get_giphy_gif(self, query, rating="pg-13"):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://api.giphy.com/v1/gifs/search",
                    params={
                        "api_key": self.giphy_api_key,
                        "q": query,
                        "limit": 50,
                        "rating": rating
                    }
                ) as resp:
                    print(f"giphy status: {resp.status}")
                    if resp.status == 200:
                        data = await resp.json()
                        print(f"giphy data: {data.get('data', [])[:1]}")
                        if data.get("data"):
                            gif = random.choice(data["data"])
                            return gif["images"]["original"]["url"]
                    else:
                        print(f"giphy error: {await resp.text()}")
        except Exception as e:
            print(f"giphy exception: {e}")
        return None
    
    @commands.command()
    async def kiss(self, ctx, user: discord.Member = None):
        if not user:
            await ctx.send("mention someone to kiss", delete_after=3)
            return
        
        print(f"kiss command triggered for {user.name}")
        gif_url = await self.get_giphy_gif("anime kiss")
        print(f"gif url: {gif_url}")
        if gif_url:
            await ctx.send(f"{ctx.author.mention} kissed {user.mention}\n{gif_url}")
        else:
            await ctx.send(f"{ctx.author.mention} kissed {user.mention} (no gif found)")
    
    @commands.command()
    async def hug(self, ctx, user: discord.Member = None):
        if not user:
            await ctx.send("mention someone to hug", delete_after=3)
            return
        
        print(f"hug command triggered for {user.name}")
        gif_url = await self.get_giphy_gif("anime hug")
        print(f"gif url: {gif_url}")
        if gif_url:
            await ctx.send(f"{ctx.author.mention} hugged {user.mention}\n{gif_url}")
        else:
            await ctx.send(f"{ctx.author.mention} hugged {user.mention} (no gif found)")
    
    @commands.command()
    async def fuck(self, ctx, user: discord.Member = None):
        if not user:
            await ctx.send("mention someone", delete_after=3)
            return
        
        print(f"fuck command triggered for {user.name}")
        gif_url = await self.get_giphy_gif("sex", rating="r")
        print(f"gif url: {gif_url}")
        if gif_url:
            await ctx.send(f"{ctx.author.mention} and {user.mention}\n{gif_url}")
        else:
            await ctx.send(f"{ctx.author.mention} and {user.mention} (no gif found)")
    
    @commands.command()
    async def help(self, ctx, *, command: str = None):
        prefix = self.bot.config.get("prefix", ">")
        if prefix.lower() == "none":
            prefix = "@mention"
        
        if command:
            cmd_help = {
                "ping": {
                    "usage": f"{prefix}ping",
                    "desc": "shows bot latency in milliseconds",
                    "example": f"{prefix}ping"
                },
                "purge": {
                    "usage": f"{prefix}purge [amount]",
                    "desc": "deletes your recent messages in current channel. max 100 messages. defaults to 10 if no amount given",
                    "example": f"{prefix}purge 25"
                },
                "snipe": {
                    "usage": f"{prefix}snipe [index]",
                    "desc": "shows deleted messages in channel. use index to see older messages. stores up to 50 messages. saved in snipes.json",
                    "example": f"{prefix}snipe or {prefix}snipe 2"
                },
                "clearsnipes": {
                    "usage": f"{prefix}clearsnipes",
                    "desc": "clears all sniped messages in current channel",
                    "example": f"{prefix}clearsnipes"
                },
                "spam": {
                    "usage": f"{prefix}spam [amount] [message]",
                    "desc": "sends a message multiple times. max 50 messages with 0.8s delay between each",
                    "example": f"{prefix}spam 10 hello world"
                },
                "edit": {
                    "usage": f"{prefix}edit [text]",
                    "desc": "edits one of your messages. reply to the message you want to edit then use this command",
                    "example": f"reply to message then: {prefix}edit new text here"
                },
                "embed": {
                    "usage": f"{prefix}embed [text]",
                    "desc": "sends your message as an embed with custom color from config",
                    "example": f"{prefix}embed this is an embed message"
                },
                "avatar": {
                    "usage": f"{prefix}avatar [user]",
                    "desc": "shows avatar of mentioned user or yourself if no user mentioned",
                    "example": f"{prefix}avatar @user or {prefix}avatar"
                },
                "serverinfo": {
                    "usage": f"{prefix}serverinfo",
                    "desc": "displays server stats including owner, member count, channels, roles, and creation date",
                    "example": f"{prefix}serverinfo"
                },
                "userinfo": {
                    "usage": f"{prefix}userinfo [user]",
                    "desc": "shows user information including id, nickname, status, join date, and roles. shows your info if no user mentioned",
                    "example": f"{prefix}userinfo @user or {prefix}userinfo"
                },
                "nick": {
                    "usage": f"{prefix}nick [name]",
                    "desc": "changes your nickname in the server. leave empty to reset nickname",
                    "example": f"{prefix}nick cool name or {prefix}nick"
                },
                "clone": {
                    "usage": f"{prefix}clone [user]",
                    "desc": "copies user's display name and profile picture. mention user or reply to their message",
                    "example": f"{prefix}clone @user or reply then {prefix}clone"
                },
                "setpfp": {
                    "usage": f"{prefix}setpfp [url]",
                    "desc": "sets your profile picture. provide url, attach image, or reply to image",
                    "example": f"{prefix}setpfp https://i.imgur.com/example.png or attach image"
                },
                "setbanner": {
                    "usage": f"{prefix}setbanner [url]",
                    "desc": "sets your profile banner. provide url, attach image, or reply to image",
                    "example": f"{prefix}setbanner https://i.imgur.com/example.png or attach image"
                },
                "8ball": {
                    "usage": f"{prefix}8ball [question]",
                    "desc": "ask the magic 8ball a question and get a random response",
                    "example": f"{prefix}8ball will i pass my test?"
                },
                "stream": {
                    "usage": f"{prefix}stream [text] or {prefix}stream text1 | text2 | text3",
                    "desc": "sets streaming status. use | to rotate through multiple texts every 4 seconds",
                    "example": f"{prefix}stream gaming or {prefix}stream coding | gaming | vibing"
                },
                "help": {
                    "usage": f"{prefix}help [command]",
                    "desc": "shows all commands or detailed info about a specific command",
                    "example": f"{prefix}help or {prefix}help purge"
                },
                "ar": {
                    "usage": f"{prefix}ar add/remove/list/off/on/preset",
                    "desc": "autoreact system. add users with emojis to auto react to their messages. supports custom and super emojis. use 'self' or 'me' to target yourself. presets let you save emoji sets",
                    "example": f"{prefix}ar add self ?? ?? or {prefix}ar add @user ?? or {prefix}ar preset create fire ?? ??"
                },
                "afk": {
                    "usage": f"{prefix}afk [reason]",
                    "desc": "sets you as afk. shows CST time you left and duration. auto replies when pinged or replied to with reason and time gone",
                    "example": f"{prefix}afk sleeping or {prefix}afk"
                },
                "unafk": {
                    "usage": f"{prefix}unafk",
                    "desc": "manually removes your afk status. also auto removes when you send a message",
                    "example": f"{prefix}unafk"
                },
                "kiss": {
                    "usage": f"{prefix}kiss @user",
                    "desc": "kiss someone with anime gif",
                    "example": f"{prefix}kiss @user"
                },
                "hug": {
                    "usage": f"{prefix}hug @user",
                    "desc": "hug someone with anime gif",
                    "example": f"{prefix}hug @user"
                },
                "fuck": {
                    "usage": f"{prefix}fuck @user",
                    "desc": "you know what this does",
                    "example": f"{prefix}fuck @user"
                },
                "calc": {
                    "usage": f"{prefix}calc [expression]",
                    "desc": "calculator for math expressions",
                    "example": f"{prefix}calc 5 + 3 * 2"
                },
                "remind": {
                    "usage": f"{prefix}remind [minutes] [message]",
                    "desc": "sets a reminder. max 1440 minutes (24 hours)",
                    "example": f"{prefix}remind 30 check pizza"
                },
                "coinflip": {
                    "usage": f"{prefix}coinflip",
                    "desc": "flips a coin (heads or tails)",
                    "example": f"{prefix}coinflip"
                },
                "dice": {
                    "usage": f"{prefix}dice [sides]",
                    "desc": "rolls a dice. default 6 sides, max 100",
                    "example": f"{prefix}dice 20"
                },
                "say": {
                    "usage": f"{prefix}say [text]",
                    "desc": "makes the bot repeat your text",
                    "example": f"{prefix}say hello world"
                },
                "reverse": {
                    "usage": f"{prefix}reverse [text]",
                    "desc": "reverses your text",
                    "example": f"{prefix}reverse hello"
                },
                "mock": {
                    "usage": f"{prefix}mock [text]",
                    "desc": "makes text look mocking",
                    "example": f"{prefix}mock this is dumb"
                },
                "nuke": {
                    "usage": f"{prefix}nuke",
                    "desc": "clones and recreates current channel (admin only)",
                    "example": f"{prefix}nuke"
                },
                "setbio": {
                    "usage": f"{prefix}setbio [text]",
                    "desc": "changes your about me section",
                    "example": f"{prefix}setbio im cool"
                },
                "setactivity": {
                    "usage": f"{prefix}setactivity [type] [text]",
                    "desc": "sets custom activity. types: playing, watching, listening, competing",
                    "example": f"{prefix}setactivity playing minecraft"
                },
                "ask": {
                    "usage": f"{prefix}ask [question]",
                    "desc": "ask chatgpt a question using openrouter api",
                    "example": f"{prefix}ask what is the meaning of life?"
                },
                "setprefix": {
                    "usage": f"{prefix}setprefix [prefix]",
                    "desc": "changes bot prefix. use 'none' to disable prefix (mentions only)",
                    "example": f"{prefix}setprefix ! or {prefix}setprefix none"
                },
                "timezone": {
                    "usage": f"{prefix}timezone [zone]",
                    "desc": "shows current time in timezone. format: Continent/City",
                    "example": f"{prefix}timezone America/New_York or {prefix}timezone Europe/London"
                },
                "restart": {
                    "usage": f"{prefix}restart",
                    "desc": "restarts the selfbot cleanly",
                    "example": f"{prefix}restart"
                },
                "fm": {
                    "usage": f"{prefix}fm set/np/recent",
                    "desc": "last.fm integration. shows now playing, recent tracks, total scrobbles. setup: >fm set [username] [apikey]",
                    "example": f"{prefix}fm np or {prefix}fm recent"
                },
                "autobeef": {
                    "usage": f"{prefix}autobeef start/stop/add/remove/list",
                    "desc": "spam insults at someone every 1.5-2.5 seconds. use {user} in messages to mention them. highly detectable",
                    "example": f"{prefix}ab add {user} sit down or {prefix}ab start @user"
                },
                "verseofday": {
                    "usage": f"{prefix}verseofday on/off/test",
                    "desc": "sends daily bible verse at 12PM to specific channel. use test to manually send",
                    "example": f"{prefix}votd on or {prefix}votd test"
                },
                "gcleave": {
                    "usage": f"{prefix}gcleave",
                    "desc": "leaves current group chat",
                    "example": f"{prefix}gcleave"
                },
                "autogcleave": {
                    "usage": f"{prefix}autogcleave on/off",
                    "desc": "automatically leaves any group chat you get added to",
                    "example": f"{prefix}autogcleave on"
                },
                "friend": {
                    "usage": f"{prefix}friend @user",
                    "desc": "sends friend request to user",
                    "example": f"{prefix}friend @user"
                },
                "unfriend": {
                    "usage": f"{prefix}unfriend @user",
                    "desc": "removes user from friends",
                    "example": f"{prefix}unfriend @user"
                },
                "friendall": {
                    "usage": f"{prefix}friendall",
                    "desc": "sends friend request to everyone in server (risky)",
                    "example": f"{prefix}friendall"
                },
                "unfriendall": {
                    "usage": f"{prefix}unfriendall",
                    "desc": "unfriends all your friends",
                    "example": f"{prefix}unfriendall"
                },
                "statusrotate": {
                    "usage": f"{prefix}statusrotate on/off/add/remove/list/interval",
                    "desc": "rotates through multiple custom statuses. prevents status resets",
                    "example": f"{prefix}sr add playing minecraft or {prefix}sr on"
                },
                "gfrespond": {
                    "usage": f"{prefix}gfrespond on/off/message/followup/preset/presets/reset",
                    "desc": "auto-responds to your gf. responds once on first message, then again after 3 messages if she keeps texting. use presets for common situations",
                    "example": f"{prefix}gfrespond on or {prefix}gfrespond preset school"
                },
                "pipedown": {
                    "usage": f"{prefix}pipedown on/off/triggers/responses",
                    "desc": "auto responds when someone says trigger phrases like 'i get the last word'. manage custom triggers and responses",
                    "example": f"{prefix}pipedown on or {prefix}pipedown triggers add your phrase"
                },
                "ladder": {
                    "usage": f"{prefix}ladder @user or {prefix}ladder off",
                    "desc": "spam responds to every message from target user until disabled. use ladderadd/ladderremove to manage responses",
                    "example": f"{prefix}ladder @user or {prefix}ladder off or {prefix}ladderadd your response"
                },
                "superreact": {
                    "usage": f"{prefix}superreact [emoji]",
                    "desc": "auto reacts to all messages with specified emoji. works with custom and super emojis",
                    "example": f"{prefix}superreact ?? or {prefix}superreact <:custom:123456>"
                },
                "dsuperreact": {
                    "usage": f"{prefix}dsuperreact @user [emoji1] [emoji2]...",
                    "desc": "rotates reactions on specific user's messages through emoji list",
                    "example": f"{prefix}dsuperreact @user ?? ?? ??"
                },
                "stopsuperreact": {
                    "usage": f"{prefix}stopsuperreact",
                    "desc": "stops all superreact and dsuperreact",
                    "example": f"{prefix}stopsuperreact"
                },
                "srpreset": {
                    "usage": f"{prefix}srpreset create/delete/list/use",
                    "desc": "manage superreact presets. save emoji sets and apply them quickly",
                    "example": f"{prefix}srpreset create fire ?? ?? or {prefix}srpreset use fire @user"
                },
                "credits": {
                    "usage": f"{prefix}credits",
                    "desc": "shows credits for superreact system",
                    "example": f"{prefix}credits"
                }
            }
            
            if command.lower() in cmd_help:
                info = cmd_help[command.lower()]
                help_text = f"```ansi\n\u001b[1;34m{command.lower()}\u001b[0m\n\n\u001b[1;33mUsage:\u001b[0m {info['usage']}\n\n\u001b[1;33mDescription:\u001b[0m {info['desc']}\n\n\u001b[1;33mExample:\u001b[0m {info['example']}\n```"
                await ctx.send(help_text, delete_after=30)
            else:
                await ctx.send(f"command '{command}' not found. use {prefix}help to see all commands", delete_after=5)
            return
        
        welcome = self.bot.config.get('help_welcome', '')
        
        help_text = f"""```ansi
\u001b[1;35m{welcome}\u001b[0m

\u001b[1;32mprefix:\u001b[0m {prefix if prefix else 'mention only'}
\u001b[1;32muse {prefix}help [command] for detailed info\u001b[0m

\u001b[1;36m[ UTILITY ]\u001b[0m
  {prefix}ping - check bot latency
  {prefix}purge [amount] - delete your messages
  {prefix}snipe [index] - show deleted messages
  {prefix}clearsnipes - clear all snipes
  {prefix}help [command] - show command help

\u001b[1;36m[ MESSAGING ]\u001b[0m
  {prefix}spam [amount] [msg] - spam messages
  {prefix}edit [text] - edit message (reply to it)
  {prefix}embed [text] - send as embed

\u001b[1;36m[ INFO ]\u001b[0m
  {prefix}avatar [user] - show user avatar
  {prefix}serverinfo - server information
  {prefix}userinfo [user] - user information

\u001b[1;36m[ FUN ]\u001b[0m
  {prefix}nick [name] - change your nickname
  {prefix}clone [user] - copy user name and pfp
  {prefix}setpfp [url/image] - set profile picture
  {prefix}setbanner [url/image] - set profile banner
  {prefix}8ball [question] - magic 8ball
  {prefix}stream [text] - set streaming status

\u001b[1;36m[ AUTOREACT ]\u001b[0m
  {prefix}ar add self/user emoji1 emoji2 - add autoreact
  {prefix}ar remove self/user - remove autoreact
  {prefix}ar list - show all autoreacts
  {prefix}ar off/on - toggle autoreact
  {prefix}ar preset create/delete/edit/list/use - manage presets

\u001b[1;36m[ SUPERREACT ]\u001b[0m
  {prefix}superreact [emoji] - auto react all messages
  {prefix}dsuperreact @user [emojis] - rotate reactions on user
  {prefix}stopsuperreact - stop all superreacts
  {prefix}srpreset create/delete/list/use - manage presets
  {prefix}credits - superreact credits

\u001b[1;36m[ AFK ]\u001b[0m
  {prefix}afk [reason] - set afk with reason
  {prefix}unafk - remove afk status

\u001b[1;36m[ ROLEPLAY ]\u001b[0m
  {prefix}kiss @user - kiss someone
  {prefix}hug @user - hug someone
  {prefix}fuck @user - yk what this does

\u001b[1;36m[ UTILITY ]\u001b[0m
  {prefix}calc [expression] - calculator
  {prefix}remind [mins] [msg] - set reminder
  {prefix}coinflip - flip a coin
  {prefix}dice [sides] - roll dice
  {prefix}say [text] - repeat text
  {prefix}reverse [text] - reverse text
  {prefix}mock [text] - mocking text
  {prefix}nuke - recreate channel (admin)
  {prefix}setbio [text] - change about me
  {prefix}setactivity [type] [text] - set activity
  {prefix}ladder @user/off - spam lock user
  {prefix}autobeef start/stop - spam insults at user
  {prefix}ask [question] - ask chatgpt
  {prefix}setprefix [prefix] - change bot prefix
  {prefix}timezone [zone] - show time in timezone
  {prefix}restart - restart the bot
  {prefix}fm set/np/recent - last.fm integration
  {prefix}verseofday on/off/test - daily bible verse
  {prefix}gfrespond on/off/message - auto-respond to gf

\u001b[1;36m[ SOCIAL ]\u001b[0m
  {prefix}gcleave - leave group chat
  {prefix}autogcleave on/off - auto leave gcs
  {prefix}friend @user - send friend request
  {prefix}unfriend @user - remove friend
  {prefix}friendall - friend everyone in server
  {prefix}unfriendall - unfriend all friends
  {prefix}statusrotate on/off/add - rotate statuses
```"""
        
        await ctx.send(help_text, delete_after=60)

async def setup(bot):
    await bot.add_cog(Commands(bot))