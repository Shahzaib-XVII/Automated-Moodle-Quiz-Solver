import re
import os
import time
from google import genai
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────────────────────────────────────
#  CONFIG  —  edit these or set them as environment variables in your .env file
# ─────────────────────────────────────────────────────────────────────────────
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "") #paste your gemini api key here
MOODLE_URL     = os.environ.get("MOODLE_URL", "your.university.moodle.url")    #replace with your lms url

PAUSE_AFTER_ANSWER = float(os.environ.get("PAUSE_AFTER_ANSWER", 1.5))
PAUSE_AFTER_NEXT   = float(os.environ.get("PAUSE_AFTER_NEXT",   2.0))
AUTO_CLICK_NEXT    = os.environ.get("AUTO_CLICK_NEXT", "true").lower() == "true"
AUTO_SUBMIT        = os.environ.get("AUTO_SUBMIT",     "false").lower() == "true"
# ─────────────────────────────────────────────────────────────────────────────


def setup_gemini():
    if not GEMINI_API_KEY:
        raise ValueError(
            "\n[!] GEMINI_API_KEY is not set.\n"
            "    Copy .env.example → .env and paste your key.\n"
            "    Get a free key at: https://aistudio.google.com/app/apikey\n"
        )
    return genai.Client(api_key=GEMINI_API_KEY)


def ask_gemini(client, question: str, options: list) -> int:
    """
    Ask Gemini which option is correct.
    Returns 0-based index of the best answer, or -1 on failure.
    """
    options_text = "\n".join([f"{i+1}. {opt}" for i, opt in enumerate(options)])
    prompt = (
        "You are answering a medical university MCQ exam question.\n"
        "Choose the single best answer. Reply with ONLY the number (1, 2, 3, …) "
        "of the correct option. Nothing else. No explanation.\n\n"
        f"Question: {question}\n\nOptions:\n{options_text}\n\nAnswer (number only):"
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        answer_text = response.text.strip()
        print(f"   [Gemini] → '{answer_text}'")
        match = re.search(r'\d+', answer_text)
        if match:
            idx = int(match.group()) - 1
            if 0 <= idx < len(options):
                return idx
            print(f"   [Warning] Index out of range: {idx + 1}")
    except Exception as e:
        print(f"   [Gemini error] {e}")

    print("   [!] Gemini failed — please click the correct option manually!")
    return -1


def extract_question_data(page):
    """
    Extract the current question text and answer options from any standard
    Moodle quiz page.

    Works by:
      1. Trying multiple CSS selectors for the question text (most → least specific).
      2. Scoping radio-button lookup to the .answer container to avoid picking up
         hidden Moodle UI radios (messaging / privacy settings, etc.).
      3. Using 4 label-matching strategies so it handles every Moodle theme.
    """
    question_text   = ""
    option_texts    = []
    option_elements = []

    # ── 1. Question text ──────────────────────────────────────────────────
    for sel in [".qtext", ".formulation .qtext", ".formulation p",
                ".questiontext", ".formulation", ".que .content"]:
        el = page.query_selector(sel)
        if el:
            t = el.inner_text().strip()
            if t:
                question_text = t
                break

    # ── 2. Radio buttons — scoped to avoid junk ───────────────────────────
    answer_container = page.query_selector(".answer")
    if answer_container:
        radios = answer_container.query_selector_all("input[type='radio']")
    else:
        radios = page.query_selector_all(
            ".que input[type='radio'], .formulation input[type='radio']"
        )
    if not radios:
        radios = page.query_selector_all("input[type='radio']")

    JUNK_PHRASES = [
        "clear my choice", "my contacts", "anyone on the site",
        "anyone in my courses", "privacy",
    ]

    for radio in radios:
        r_id    = radio.get_attribute("id")
        r_value = radio.get_attribute("value") or ""
        label   = None

        # Strategy A — <label for="radio_id">
        if r_id:
            label = page.query_selector(f"label[for='{r_id}']")

        # Strategy B — radio is wrapped inside <label>
        if not label:
            try:
                label = radio.evaluate_handle("el => el.closest('label')").as_element()
            except Exception:
                pass

        # Strategy C — sibling <label> (some custom themes)
        if not label:
            try:
                label = radio.evaluate_handle(
                    "el => el.parentElement?.querySelector('label') ?? null"
                ).as_element()
            except Exception:
                pass

        # Strategy D — next sibling element
        if not label:
            try:
                label = radio.evaluate_handle("el => el.nextElementSibling").as_element()
            except Exception:
                pass

        if label:
            raw = label.inner_text().strip()
        elif r_value and r_value not in ("1", "0", "on", "off"):
            raw = r_value.strip()
        else:
            continue

        # Strip letter/number prefixes: "a.", "a)", "A.", "1.", "1)" …
        text = re.sub(r'^([a-eA-E]\s*[.)]\s*|[1-9]\s*[.)]\s*)', '', raw).strip()

        if not text:
            continue
        if any(j in text.lower() for j in JUNK_PHRASES):
            continue

        option_texts.append(text)
        option_elements.append(radio)

    # ── 3. Debug output when something is missing ─────────────────────────
    if not question_text:
        print("   [DEBUG] ⚠ Could not extract question text.")
        try:
            body    = page.query_selector("body")
            snippet = body.inner_text()[:300].replace("\n", " ") if body else "(empty)"
            print(f"   [DEBUG] Page text snippet: {snippet}")
        except Exception:
            pass

    if not option_texts:
        total_radios = len(page.query_selector_all("input[type='radio']"))
        print(f"   [DEBUG] ⚠ No options extracted. Total radios on page: {total_radios}")

    return question_text, option_texts, option_elements


def is_on_quiz_page(page) -> bool:
    return "attempt.php" in page.url


def click_next(page) -> bool:
    for sel in [
        "input[value='Next page']", "button:has-text('Next page')",
        "input[value='Next']",      "button:has-text('Next')",
        "[class*='mod_quiz-next-nav']", "input[name='next']",
    ]:
        btn = page.query_selector(sel)
        if btn:
            btn.click()
            print("  ✓ Clicked Next")
            return True
    return False


def click_finish(page) -> bool:
    for sel in [
        "input[value='Finish attempt']",       "button:has-text('Finish attempt')",
        "input[value='Submit all and finish']", "button:has-text('Submit all and finish')",
    ]:
        btn = page.query_selector(sel)
        if btn:
            btn.click()
            print("  ✓ Clicked Finish")
            time.sleep(1)
            confirm = page.query_selector("button:has-text('Submit all and finish')")
            if confirm:
                confirm.click()
            return True
    return False


def run_bot():
    print("=" * 58)
    print("  Moodle Quiz Bot  —  Gemini 2.5 Flash")
    print("=" * 58)
    print(f"  Target : {MOODLE_URL}")
    print(f"  AutoNext: {AUTO_CLICK_NEXT}   AutoSubmit: {AUTO_SUBMIT}")
    print("=" * 58)

    client = setup_gemini()
    print("\n✓ Gemini client ready\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50)
        page    = browser.new_context().new_page()
        page.goto(MOODLE_URL)

        print("LOG IN  →  open your course  →  START the quiz")
        print("Bot will auto-detect questions and answer them.\n")
        print("-" * 58)

        question_number = 0
        last_question   = ""
        scan_counter    = 0

        while True:
            try:
                page.wait_for_timeout(1000)
                scan_counter += 1

                if scan_counter % 5 == 0:
                    print(".", end="", flush=True)

                if not is_on_quiz_page(page):
                    continue

                question, options, elements = extract_question_data(page)

                if not question or not options or question == last_question:
                    continue

                print("")   # newline after scanning dots
                question_number += 1
                last_question = question

                print(f"\n📋 Q{question_number}: {question[:120]}{'...' if len(question) > 120 else ''}")
                for i, opt in enumerate(options):
                    print(f"   {i+1}. {opt[:90]}")

                print("   🤖 Asking Gemini...")
                answer_idx = ask_gemini(client, question, options)

                if answer_idx == -1:
                    print("   ⏳ Waiting for your manual selection…")
                    while True:
                        page.wait_for_timeout(500)
                        if page.query_selector("input[type='radio']:checked"):
                            print("   ✓ Manual selection detected — continuing…")
                            break

                    if AUTO_CLICK_NEXT:
                        time.sleep(PAUSE_AFTER_NEXT)
                        if not click_next(page) and AUTO_SUBMIT:
                            click_finish(page)
                    last_question = question
                    continue

                print(f"   ✅ Option {answer_idx + 1}: {options[answer_idx][:70]}")
                time.sleep(PAUSE_AFTER_ANSWER)

                try:
                    elements[answer_idx].scroll_into_view_if_needed()
                    elements[answer_idx].click()
                    print("   ✓ Clicked")
                except Exception as e:
                    print(f"   [!] Click failed ({e}) — please click manually")

                if AUTO_CLICK_NEXT:
                    time.sleep(PAUSE_AFTER_NEXT)
                    if not click_next(page) and AUTO_SUBMIT:
                        click_finish(page)

            except PlaywrightTimeout:
                continue
            except KeyboardInterrupt:
                print("\n⛔  Stopped by user.")
                break
            except Exception as e:
                print(f"\n  [Error] {e}")
                time.sleep(2)

        browser.close()
        print("\n✅ Done.")


if __name__ == "__main__":
    run_bot()