# 🤖 Moodle Quiz Bot

An AI-powered bot that automatically answers Moodle MCQ quizzes using **Google Gemini 2.5 Flash**.  
Works on **any standard Moodle installation** — just point it at your university's Moodle URL.

> Originally built for Rawalpindi Medical University (RMU) CLMS, but fully compatible with any Moodle 3.x / 4.x instance.

---

## ✨ Features

- 🧠 Uses **Gemini 2.5 Flash** to answer medical/general MCQs
- 🌐 Works on **any Moodle LMS** (not just RMU)
- 🖱️ Auto-clicks answers and navigates to the next question
- ⌨️ Falls back to **manual selection** if Gemini is unsure
- 🔍 Debug output when a question can't be detected
- 🔒 API key stored safely in `.env` — never hardcoded

---

## 🖥️ Requirements

- Python 3.9 or higher
- A free **Gemini API key** → [Get one here](https://aistudio.google.com/app/apikey)
- Google Chrome (Playwright downloads it automatically)

---

## 🚀 Setup

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/moodle-quiz-bot.git
cd moodle-quiz-bot
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 4. Configure your `.env` file

```bash
cp .env.example .env
```

Open `.env` and fill in your values:

```env
GEMINI_API_KEY=your_gemini_api_key_here
MOODLE_URL=https://your.university.moodle.url/
```

---

## ▶️ Usage

```bash
python bot.py
```

1. A browser window will open and navigate to your Moodle URL
2. **Log in manually** with your university credentials
3. Navigate to your course → start the quiz
4. The bot auto-detects each question and answers it

> **Tip:** Keep the browser window visible. The bot uses `slow_mo=50` so you can follow along.

---

## ⚙️ Configuration

All settings live in your `.env` file:

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | *(required)* | Your Google Gemini API key |
| `MOODLE_URL` | *(required)* | Your university's Moodle base URL |
| `PAUSE_AFTER_ANSWER` | `1.5` | Seconds to wait after clicking an answer |
| `PAUSE_AFTER_NEXT` | `2.0` | Seconds to wait before clicking Next |
| `AUTO_CLICK_NEXT` | `true` | Auto-advance to next question |
| `AUTO_SUBMIT` | `false` | Auto-submit at the end (keep `false` to review first) |

---

## 🏫 Tested / Compatible Universities

Any university running **Moodle 3.9 – 4.x** with default themes should work out of the box.

| University | URL | Status |
|---|---|---|
| Rawalpindi Medical University | clms.rmur.edu.pk | ✅ Tested |
| Your university | — | Add yours via PR! |

> If it works at your institution, feel free to open a Pull Request to add it to this table.

---

## 🔧 Troubleshooting

**Bot stuck scanning (only dots printing)**
- Make sure you're on the actual quiz attempt page (`attempt.php` must be in the URL)
- Some Moodle themes use non-standard CSS classes — check the `[DEBUG]` output in the terminal, it will show what the bot sees on screen

**Gemini returns wrong answer**
- The bot falls back to manual — just click the right option yourself and it will continue automatically

**`playwright install` fails**
- Try: `playwright install --with-deps chromium`

**`ModuleNotFoundError`**
- Make sure your virtual environment is activated before running

---

## ⚠️ Disclaimer

This tool is provided for **educational and research purposes only**.  
Using automated tools during exams may violate your institution's academic integrity policy.  
**Use responsibly and at your own risk.**

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.