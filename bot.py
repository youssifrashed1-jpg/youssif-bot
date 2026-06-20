from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

import google.generativeai as genai

from config import (
    BOT_TOKEN,
    GEMINI_API_KEY,
    OWNER_CHAT_ID
)

from prompts import SYSTEM_PROMPT
from database import conn, cursor

# ==========================
# Gemini Setup
# ==========================

genai.configure(api_key=GEMINI_API_KEY)

model = genai.GenerativeModel(
    "gemini-2.5-flash"
)

# ==========================
# Database Helpers
# ==========================

def save_user(user_id, username, full_name):

    cursor.execute(
        """
        SELECT user_id
        FROM users
        WHERE user_id=?
        """,
        (user_id,)
    )

    existing = cursor.fetchone()

    if existing:
        return False

    cursor.execute(
        """
        INSERT INTO users
        (user_id, username, full_name)
        VALUES (?, ?, ?)
        """,
        (
            user_id,
            username,
            full_name
        )
    )

    conn.commit()

    return True


def save_message(user_id, message):

    cursor.execute(
        """
        INSERT INTO messages
        (user_id, message)
        VALUES (?, ?)
        """,
        (
            user_id,
            message
        )
    )

    conn.commit()


def get_users_count():

    cursor.execute(
        "SELECT COUNT(*) FROM users"
    )

    return cursor.fetchone()[0]


def get_messages_count():

    cursor.execute(
        "SELECT COUNT(*) FROM messages"
    )

    return cursor.fetchone()[0]


def save_memory(user_id, key_name, value):

    cursor.execute(
        """
        INSERT INTO memory
        (user_id, memory_key, memory_value)
        VALUES (?, ?, ?)
        """,
        (
            user_id,
            key_name,
            value
        )
    )

    conn.commit()


def get_memory(user_id):

    cursor.execute(
        """
        SELECT memory_key, memory_value
        FROM memory
        WHERE user_id=?
        """,
        (user_id,)
    )

    return cursor.fetchall()


def increase_lead_score(user_id):

    cursor.execute(
        """
        INSERT OR IGNORE INTO leads
        (user_id, score)
        VALUES (?, 0)
        """,
        (user_id,)
    )

    cursor.execute(
        """
        UPDATE leads
        SET score = score + 1
        WHERE user_id = ?
        """,
        (user_id,)
    )

    conn.commit()


def main_menu():

    keyboard = [
        ["🌐 موقع ويب"],
        ["📱 تطبيق موبايل"],
        ["🤖 بوت تيليجرام"],
        ["🧠 ذكاء اصطناعي"],
        ["💬 التواصل مع Youssif"],
        ["👨‍💻 المطور Youssif Rashed"]
    ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    ) 
     # ==========================
# Commands
# ==========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        """
🤖 أهلاً بك

أنا المساعد الذكي الخاص بـ Youssif Rashed

🌐 تطوير مواقع
📱 تطبيقات موبايل
🤖 بوتات تيليجرام
🧠 حلول ذكاء اصطناعي
        """,
        reply_markup=main_menu()
    )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id != OWNER_CHAT_ID:
        return

    users = get_users_count()
    messages = get_messages_count()

    await update.message.reply_text(
        f"""
📊 الإحصائيات

👥 المستخدمين: {users}
💬 الرسائل: {messages}
        """
    )


async def reply_command(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id != OWNER_CHAT_ID:
        return

    try:

        user_id = int(context.args[0])

        text = " ".join(context.args[1:])

        await context.bot.send_message(
            chat_id=user_id,
            text=f"📩 رسالة من Youssif:\n\n{text}"
        )

        await update.message.reply_text(
            "✅ تم الإرسال"
        )

    except Exception:

        await update.message.reply_text(
            "استخدم:\n/reply user_id الرسالة"
        )


async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id != OWNER_CHAT_ID:
        return

    text = " ".join(context.args)

    cursor.execute(
        "SELECT user_id FROM users"
    )

    users = cursor.fetchall()

    sent = 0

    for user in users:

        try:

            await context.bot.send_message(
                chat_id=user[0],
                text=f"📢 رسالة عامة\n\n{text}"
            )

            sent += 1

        except Exception:
            pass

    await update.message.reply_text(
        f"✅ تم الإرسال إلى {sent} مستخدم"
    )


# ==========================
# Messages
# ==========================

async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user = update.effective_user
    text = update.message.text

    is_new_user = save_user(
    user.id,
    user.username,
    user.full_name
   )

    if is_new_user:

     try:

        await context.bot.send_message(
            OWNER_CHAT_ID,
            f"""
        🚀 مستخدم جديد

          👤 {user.full_name}

         🆔 {user.id}

        📛 @{user.username}
            """
        )

     except Exception:
        pass

    save_message(
        user.id,
        text
    )

    # Memory

    if text.startswith("اسمي"):

        name = text.replace(
            "اسمي",
            ""
        ).strip()

        save_memory(
            user.id,
            "name",
            name
        )

        await update.message.reply_text(
            f"تشرفت بك يا {name} ❤️"
        )

        return

    if "مين انا" in text:

        memories = get_memory(
            user.id
        )

        for key_name, value in memories:

            if key_name == "name":

                await update.message.reply_text(
                    f"أنت {value} 😊"
                )

                return

    # Hot Leads

    hot_words = [
        "سعر",
        "تكلفة",
        "اشتراك",
        "شراء",
        "موقع",
        "تطبيق",
        "بوت"
    ]

    for word in hot_words:

        if word in text:

            increase_lead_score(
                user.id
            )

            try:

                await context.bot.send_message(
                    OWNER_CHAT_ID,
                    f"""
                 🔥 عميل مهتم

                 👤 {user.full_name}
                 🆔 {user.id}

                 💬 {text}
                    """
                )

            except Exception:
                pass

            break

    # إرسال الرسالة لك

    try:

        await context.bot.send_message(
            OWNER_CHAT_ID,
            f"""
📩 رسالة جديدة

👤 {user.full_name}
🆔 {user.id}

💬 {text}
            """
        )

    except Exception:
        pass

    # زر المطور

    if text == "👨‍💻 المطور Youssif Rashed":

        await update.message.reply_text(
            """
👨‍💻 المطور

Youssif Rashed

🌐 تطوير مواقع
📱 تطبيقات
🤖 بوتات
🧠 ذكاء اصطناعي
            """
        )

        return

    # Gemini AI

    try:

        prompt = f"""
{SYSTEM_PROMPT}

رسالة العميل:

{text}
        """

        response = model.generate_content(
            prompt
        )

        answer = response.text

    except Exception:

        answer = "حدث خطأ مؤقت، حاول مرة أخرى."

    await update.message.reply_text(
        answer
    )


# ==========================
# Main
# ==========================

def main():

    app = Application.builder().token(
        BOT_TOKEN
    ).build()

    app.add_handler(
        CommandHandler(
            "start",
            start
        )
    )

    app.add_handler(
        CommandHandler(
            "stats",
            stats
        )
    )

    app.add_handler(
        CommandHandler(
            "reply",
            reply_command
        )
    )

    app.add_handler(
        CommandHandler(
            "broadcast",
            broadcast
        )
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message
        )
    )

    print("🚀 Bot Running...")

    app.run_polling()


if __name__ == "__main__":
    main()