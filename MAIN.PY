from pyrogram import Client, filters
from pyrogram.types import Message
import json
import asyncio
from pathlib import Path
import logging
from dotenv import load_dotenv
load_dotenv()
import os
logging.basicConfig(level=logging.INFO)
logging.getLogger("pyrogram").setLevel(logging.WARNING)

API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")
SESSION_NAME = "broadcast_bot"

app = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH)

DATA_FILE = Path("broadcast_data.json")

def load_data():
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {"groups": [], "messages": [], "enabled": False, "interval": 300}

def save_data(data):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except:
        pass

broadcast_data = load_data()
broadcasting = False

async def auto_delete(msg, delay=60):
    await asyncio.sleep(delay)
    try:
        await msg.delete()
    except:
        pass

async def handle_response(msg, text):
    chat_type = msg.chat.type
    if chat_type in ["group", "supergroup"]:
        try:
            await msg.delete()
        except:
            pass
    else:
        try:
            await msg.edit(text)
            asyncio.create_task(auto_delete(msg, 60))
        except:
            pass

@app.on_message(filters.me & filters.regex(r"^\.فحص"))
async def test_command(_, msg: Message):
    await handle_response(msg, "السورس يعمل بنجاح")

@app.on_message(filters.me & filters.regex(r"^مشتاقين"))
async def add_group(_, msg: Message):
    try:
        parts = msg.text.split()
        if len(parts) > 1:
            chat_id = int(parts[1])
        else:
            chat_id = msg.chat.id
        
        if chat_id not in broadcast_data["groups"]:
            broadcast_data["groups"].append(chat_id)
            save_data(broadcast_data)
    except:
        await handle_response(msg, "فشل الاضافة")

@app.on_message(filters.me & filters.regex(r"^ملل") & ~filters.reply)
async def remove_group(_, msg: Message):
    try:
        parts = msg.text.split()
        if len(parts) > 1:
            chat_id = int(parts[1])
        else:
            chat_id = msg.chat.id
        
        if chat_id in broadcast_data["groups"]:
            broadcast_data["groups"].remove(chat_id)
            save_data(broadcast_data)
    except:
        await handle_response(msg, "فشل الحذف")

@app.on_message(filters.me & filters.regex(r"^\.م(جموعات|ج)$"))
async def list_groups(_, msg: Message):
    if not broadcast_data["groups"]:
        await handle_response(msg, "لا توجد مجموعات")
        return
    
    text = "المجموعات المضافة:\n\n"
    
    for chat_id in broadcast_data["groups"]:
        try:
            chat = await app.get_chat(chat_id)
            text += f"{chat.title} - {chat_id}\n"
        except:
            text += f"غير متاح - {chat_id}\n"
    
    await handle_response(msg, text)

@app.on_message(filters.me & filters.regex(r"^\.تعيين") & filters.reply)
async def add_message(_, msg: Message):
    if not msg.reply_to_message:
        await handle_response(msg, "قم بالرد على رسالة")
        return
    
    if len(broadcast_data["messages"]) >= 2:
        await handle_response(msg, "الحد الاقصى 2 رسائل")
        return
    
    message = msg.reply_to_message
    msg_data = {}
    
    if message.text:
        msg_data = {"type": "text", "text": message.text}
    elif message.photo:
        msg_data = {"type": "photo", "file_id": message.photo.file_id, "caption": message.caption or ""}
    elif message.video:
        msg_data = {"type": "video", "file_id": message.video.file_id, "caption": message.caption or ""}
    elif message.voice:
        msg_data = {"type": "voice", "file_id": message.voice.file_id, "caption": message.caption or ""}
    elif message.audio:
        msg_data = {"type": "audio", "file_id": message.audio.file_id, "caption": message.caption or ""}
    elif message.document:
        msg_data = {"type": "document", "file_id": message.document.file_id, "caption": message.caption or ""}
    else:
        await handle_response(msg, "نوع الرسالة غير مدعوم")
        return
    
    broadcast_data["messages"].append(msg_data)
    save_data(broadcast_data)
    await handle_response(msg, f"تم التعيين ({len(broadcast_data['messages'])}/2)")

@app.on_message(filters.me & filters.regex(r"^\.حذفر") & filters.reply)
async def remove_message(_, msg: Message):
    if not msg.reply_to_message:
        return
    
    message = msg.reply_to_message
    removed = False
    
    for i, msg_data in enumerate(broadcast_data["messages"]):
        match = False
        if message.text and msg_data.get("type") == "text" and msg_data.get("text") == message.text:
            match = True
        elif message.photo and msg_data.get("type") == "photo" and msg_data.get("file_id") == message.photo.file_id:
            match = True
        elif message.video and msg_data.get("type") == "video" and msg_data.get("file_id") == message.video.file_id:
            match = True
        elif message.voice and msg_data.get("type") == "voice" and msg_data.get("file_id") == message.voice.file_id:
            match = True
        elif message.audio and msg_data.get("type") == "audio" and msg_data.get("file_id") == message.audio.file_id:
            match = True
        elif message.document and msg_data.get("type") == "document" and msg_data.get("file_id") == message.document.file_id:
            match = True
        
        if match:
            broadcast_data["messages"].pop(i)
            save_data(broadcast_data)
            removed = True
            break
    
    if removed:
        await handle_response(msg, f"تم حذف الرسالة ({len(broadcast_data['messages'])}/2)")
    else:
        await handle_response(msg, "الرسالة غير موجودة في النشر")

@app.on_message(filters.me & filters.regex(r"^\.ريست"))
async def reset_command(_, msg: Message):
    parts = msg.text.split()
    
    if len(parts) == 1:
        broadcast_data["messages"] = []
        broadcast_data["interval"] = 300
        broadcast_data["enabled"] = False
        save_data(broadcast_data)
        await handle_response(msg, "تم اعادة تعيين الرسائل والوقت")
    elif len(parts) > 1:
        if parts[1] == "مجموعات":
            broadcast_data["groups"] = []
            broadcast_data["enabled"] = False
            save_data(broadcast_data)
            await handle_response(msg, "تم حذف جميع المجموعات")
        elif parts[1] == "رسائل":
            broadcast_data["messages"] = []
            broadcast_data["enabled"] = False
            save_data(broadcast_data)
            await handle_response(msg, "تم حذف جميع الرسائل")
        elif parts[1] == "وقت":
            broadcast_data["interval"] = 300
            save_data(broadcast_data)
            await handle_response(msg, "تم اعادة تعيين الوقت الى 300 ثانية")
        else:
            await handle_response(msg, "استخدام خاطئ")

@app.on_message(filters.me & filters.regex(r"^\.تفع"))
async def enable_broadcast(_, msg: Message):
    if not broadcast_data["messages"]:
        await handle_response(msg, "لا توجد رسائل للنشر")
        return
    
    if not broadcast_data["groups"]:
        await handle_response(msg, "لا توجد مجموعات")
        return
    
    broadcast_data["enabled"] = True
    save_data(broadcast_data)
    await handle_response(msg, "تم تفعيل النشر")
    asyncio.create_task(start_broadcasting())

@app.on_message(filters.me & filters.regex(r"^\.تعط"))
async def disable_broadcast(_, msg: Message):
    broadcast_data["enabled"] = False
    save_data(broadcast_data)
    await handle_response(msg, "تم تعطيل النشر")

@app.on_message(filters.me & filters.regex(r"^\.وقت"))
async def set_interval(_, msg: Message):
    try:
        interval = int(msg.text.split()[1])
        if interval < 60:
            await handle_response(msg, "الحد الادنى 60 ثانية")
        else:
            broadcast_data["interval"] = interval
            save_data(broadcast_data)
            await handle_response(msg, f"تم تعيين الوقت: {interval} ثانية")
    except:
        await handle_response(msg, "استخدام خاطئ\nمثال: .وقت 300")

@app.on_message(filters.me & filters.regex(r"^\.ا(لاوامر|وامر)"))
async def commands(_, msg: Message):
    text = """اوامر البوت:

.فحص - فحص السورس
ملل - اضافة مجموعة
ملل -100xxx - اضافة بالايدي
اخخ - حذف مجموعة
اخخ -100xxx - حذف بالايدي
.مجموعات او .مج - عرض المجموعات
.تعيين - تعيين رسالة بالرد
.حذفر - حذف رسالة بالرد
.تفع - تفعيل النشر
.تعط - تعطيل النشر
.وقت 300 - تعيين الوقت بالثواني
.ريست - حذف الرسائل والوقت
.ريست مجموعات - حذف المجموعات
.ريست رسائل - حذف الرسائل
.ريست وقت - اعادة تعيين الوقت"""
    
    await handle_response(msg, text)

async def send_message_to_group(group_id, msg_data):
    try:
        if msg_data["type"] == "text":
            await app.send_message(group_id, msg_data["text"])
        elif msg_data["type"] == "photo":
            await app.send_photo(group_id, msg_data["file_id"], caption=msg_data["caption"])
        elif msg_data["type"] == "video":
            await app.send_video(group_id, msg_data["file_id"], caption=msg_data["caption"])
        elif msg_data["type"] == "voice":
            await app.send_voice(group_id, msg_data["file_id"], caption=msg_data["caption"])
        elif msg_data["type"] == "audio":
            await app.send_audio(group_id, msg_data["file_id"], caption=msg_data["caption"])
        elif msg_data["type"] == "document":
            await app.send_document(group_id, msg_data["file_id"], caption=msg_data["caption"])
        return True
    except:
        return False

async def start_broadcasting():
    global broadcasting
    if broadcasting:
        return
    
    broadcasting = True
    
    while broadcast_data["enabled"]:
        if not broadcast_data["messages"] or not broadcast_data["groups"]:
            broadcast_data["enabled"] = False
            save_data(broadcast_data)
            broadcasting = False
            return
        
        for group_id in broadcast_data["groups"]:
            if not broadcast_data["enabled"]:
                break
            
            for msg_data in broadcast_data["messages"]:
                await send_message_to_group(group_id, msg_data)
                await asyncio.sleep(0.5)
            
            await asyncio.sleep(4)
        
        if broadcast_data["enabled"]:
            await asyncio.sleep(broadcast_data["interval"])
    
    broadcasting = False

app.run()