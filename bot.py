import discord
import asyncio
import os
import yt_dlp
from aiohttp import web

VC_ID = 1520663619514404894
GUILD_ID = 1485860091197657199
TOKEN = os.environ["BOT_TOKEN"]
FFMPEG_PATH = r"C:\Users\RIY\Desktop\kali Linux\discord-bot\ffmpeg.exe"

intents = discord.Intents.default()
intents.members = True
intents.voice_states = True
intents.message_content = True
client = discord.Client(intents=intents)

music_queue = []
current_volume = 0.5

async def handle(request):
    return web.Response(text="Bot is running!")

async def play_next(guild):
    global current_volume
    vc = guild.voice_client
    if not vc or not music_queue:
        return
    song = music_queue.pop(0)
    source = discord.FFmpegPCMAudio(executable=FFMPEG_PATH, source=song["url"])
    transformer = discord.PCMVolumeTransformer(source, volume=current_volume)
    song["transformer"] = transformer
    vc.play(transformer, after=lambda e: asyncio.run_coroutine_threadsafe(play_next(guild), client.loop))

async def join_vc():
    print("JOIN VC STARTED", flush=True)
    await client.wait_until_ready()
    print("CLIENT READY", flush=True)
    guild = client.get_guild(GUILD_ID)
    print(f"GUILD: {ascii(guild.name)}", flush=True)
    if not guild:
        print("GUILD NOT FOUND", flush=True)
        return
    vc = guild.get_channel(VC_ID)
    vc_name = ascii(vc.name) if vc else "None"
    print(f"VC: {vc_name}", flush=True)
    if not vc:
        print(f"VC {VC_ID} NOT FOUND", flush=True)
        return
    if guild.voice_client and guild.voice_client.channel:
        print("ALREADY IN VC", flush=True)
        return
    for attempt in range(3):
        try:
            await vc.connect()
            print(f"CONNECTED", flush=True)
            return
        except Exception as e:
            print(f"VC ERROR (attempt {attempt+1}): {e}", flush=True)
            await asyncio.sleep(10)
    print("GAVE UP ON VC", flush=True)

@client.event
async def on_ready():
    print(f"ONLINE: {client.user}")
    asyncio.create_task(join_vc())

@client.event
async def on_voice_state_update(member, before, after):
    if member == client.user and after.channel is None:
        b = ascii(before.channel.name) if before.channel else None
        print(f"LEFT VC: {b}", flush=True)
        await asyncio.sleep(30)
        asyncio.create_task(join_vc())

@client.event
async def on_message(msg):
    if msg.content.startswith("p "):
        query = msg.content[2:]
        if not query:
            return
        try:
            ydl_opts = {"format": "bestaudio", "quiet": True, "noplaylist": True, "default_search": "ytsearch"}
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(query, download=False)
                if "entries" in info:
                    info = info["entries"][0]
            music_queue.append({"url": info["url"], "title": info["title"]})
            guild = msg.guild
            vc = guild.voice_client
            if not vc:
                vc_channel = guild.get_channel(VC_ID)
                if vc_channel:
                    await vc_channel.connect()
                    vc = guild.voice_client
            if vc and not vc.is_playing():
                await play_next(guild)
            await msg.channel.send(f"Added: {info['title']}")
        except Exception as e:
            await msg.channel.send(f"Error: {e}")
    elif msg.content.strip() == "s":
        vc = msg.guild.voice_client
        if vc and vc.is_playing():
            vc.stop()
        music_queue.clear()
        await msg.channel.send("Stopped")
    elif msg.content.startswith("v "):
        try:
            vol = int(msg.content[2:])
            global current_volume
            current_volume = max(0, min(200, vol)) / 100
            vc = msg.guild.voice_client
            if vc and vc.source and hasattr(vc.source, "volume"):
                vc.source.volume = current_volume
            await msg.channel.send(f"Volume: {int(current_volume * 100)}%")
        except:
            await msg.channel.send("Use: v <number> (0-200)")
    elif msg.content.strip() == "q":
        if not msg.author.guild_permissions.administrator:
            return
        vc = msg.guild.voice_client
        if vc:
            await vc.disconnect()
        music_queue.clear()

async def main():
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()
    await client.start(TOKEN)

asyncio.run(main())
