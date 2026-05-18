import requests
import time
import os
from flask import Flask
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TELEGRAM_TOKEN = "8995110546:AAGgfOhg0PmDA0KomXO4xlNFF7U2Up83ELg"
GEMINI_KEY = "AlzaSyCmMkcmvmiYMUr7VZkly8KB0tWiCH2Z8zE"
SWIFT_HOST = "https://your-school.swiftassess.com"
STUDENT_ID = "TEST_STUDENT_001"

app = Flask(__name__)

def solve_question(question_text, options):
    options_text = "\n".join([f"{k}. {v}" for k, v in options.items()])
    prompt = f"أجب فقط بالحرف (A,B,C,D):\n{question_text}\n{options_text}"
    url = f"https://generativelanguage.googleapis.com/v1/models/gemini-pro:generateContent?key={GEMINI_KEY}"
    try:
        resp = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.0, "maxOutputTokens": 5}}, timeout=10)
        if resp.status_code == 200:
            answer = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip().upper()
            for letter in ["A", "B", "C", "D"]:
                if letter in answer:
                    return letter
        return "A"
    except:
        return "A"

def login(session, access_code):
    try:
        resp = session.post(f"{SWIFT_HOST}/api/login", json={"candidate_id": STUDENT_ID, "access_code": access_code}, timeout=10)
        return resp.status_code == 200
    except:
        return False

def fetch_questions(session):
    try:
        resp = session.get(f"{SWIFT_HOST}/api/exam/questions", timeout=10)
        if resp.status_code == 200:
            return resp.json().get("questions", [])
        return []
    except:
        return []

def select_answer(session, question_id, option):
    try:
        session.post(f"{SWIFT_HOST}/api/exam/select", json={"question_id": question_id, "selected_option": option}, timeout=5)
    except:
        pass

def cancel_exam(session):
    try:
        session.post(f"{SWIFT_HOST}/api/exam/cancel", timeout=5)
    except:
        pass

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🎓 أرسل كود الاختبار.\nسأدخل وأختار الإجابات الصحيحة، ولن أضغط تسليم.")

async def handle_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    code = update.message.text.strip()
    await update.message.reply_text("🔐 جاري الدخول...")
    session = requests.Session()
    if not login(session, code):
        await update.message.reply_text("❌ فشل الدخول")
        return
    questions = fetch_questions(session)
    if not questions:
        await update.message.reply_text("❌ لا توجد أسئلة")
        cancel_exam(session)
        return
    await update.message.reply_text(f"📋 {len(questions)} سؤال. جاري الحل...")
    for i, q in enumerate(questions, 1):
        text = q.get("text", "")
        opts = q.get("options", {})
        q_id = q.get("id")
        answer = solve_question(text, opts)
        select_answer(session, q_id, answer)
        time.sleep(0.5)
        if i % 5 == 0:
            await update.message.reply_text(f"⏳ تم حل {i}/{len(questions)}")
    cancel_exam(session)
    await update.message.reply_text("✅ تم حل جميع الأسئلة واختيار الإجابات.\n❌ لم يتم تسليم أي شيء.\n🔒 الإجابات محددة داخل الاختبار.")

def run_bot():
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_code))
    application.run_polling()

@app.route('/')
def home():
    return "Swift Bot is running!"

if __name__ == "__main__":
    import threading
    threading.Thread(target=run_bot).start()
    app.run(host="0.0.0.0", port=8080)