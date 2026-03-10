from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from openai import OpenAI
import sqlite3

conn = sqlite3.connect("moneybot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    income REAL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    amount REAL,
    category TEXT
)
""")

conn.commit()

TOKEN = "8791343785:AAGkBUOiwZ7cVXCkzcIaIe33QiZkNW4iyyU"
client = OpenAI(api_key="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")

income = 0
expenses = []

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to MoneyPilot 💰\n\nCommands:\n"
        "/income amount\n"
        "/expense amount category\n"
        "/summary"
    )

async def income_command(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id
    amount = float(context.args[0])

    cursor.execute(
        "INSERT OR REPLACE INTO users (user_id, income) VALUES (?, ?)",
        (user_id, amount)
    )

    conn.commit()

    await update.message.reply_text(f"Income set to £{amount}")

async def expense(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /expense amount category\nExample: /expense 20 food"
        )
        return

    user_id = update.effective_user.id
    amount = float(context.args[0])
    category = context.args[1]

    cursor.execute(
        "INSERT INTO expenses (user_id, amount, category) VALUES (?, ?, ?)",
        (user_id, amount, category)
    )

    conn.commit()

    await update.message.reply_text(
        f"Added expense £{amount} for {category}"
    )

async def summary(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    cursor.execute(
        "SELECT income FROM users WHERE user_id=?",
        (user_id,)
    )
    result = cursor.fetchone()

    income = result[0] if result else 0

    cursor.execute(
        "SELECT SUM(amount) FROM expenses WHERE user_id=?",
        (user_id,)
    )
    result = cursor.fetchone()

    spent = result[0] if result[0] else 0

    remaining = income - spent

    await update.message.reply_text(
        f"Income: £{income}\nSpent: £{spent}\nRemaining: £{remaining}"
    )
async def advice(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if len(expenses) == 0:
        await update.message.reply_text("No spending data yet.")
        return

    spending_text = "\n".join([f"{c}: £{a}" for a, c in expenses])

    prompt = f"""
    Analyze this person's spending and give simple advice to save money.

    Income: £{income}

    Expenses:
    {spending_text}

    Keep the advice short and practical.
    """

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt
    )

    advice_text = response.output[0].content[0].text

    await update.message.reply_text(advice_text)


app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("income", income_command))
app.add_handler(CommandHandler("expense", expense))
app.add_handler(CommandHandler("summary", summary))
app.add_handler(CommandHandler("advice", advice))

app.run_polling()
