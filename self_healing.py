import os
import json
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from playwright.sync_api import sync_playwright

# Load environment variables (.env should contain a fresh GEMINI_API_KEY)
load_dotenv()

# Initialize Google GenAI Client
client = genai.Client()

def ask_gemini_for_healed_selector(dom_html: str, element_intent: str) -> str:
    """
    Sends the broken DOM snapshot and original element intent to Gemini
    via client.interactions.create to get an updated, working Playwright selector.
    """
    prompt = f"""
    You are an AI Self-Healing Engine for automated web testing.
    An automated test script failed to find an element.

    ORIGINAL ELEMENT INTENT:
    "{element_intent}"

    CURRENT DOM SNAPSHOT:
    ```html
    {dom_html}
    ```

    TASK:
    Analyze the DOM snippet and identify the element that matches the original intent, 
    even if its ID, class, or structure changed. 

    OUTPUT INSTRUCTIONS:
    Return ONLY a valid JSON object with a single key "healed_selector". 
    No markdown formatting, no code blocks, no explanations.
    Example: {{"healed_selector": "#new-id-123"}}
    """

    # Using client.interactions.create with gemini-3.5-flash
    interaction = client.interactions.create(
        model="gemini-3.5-flash",
        input=prompt
    )

    raw_text = interaction.output_text.strip()
    
    # Strip markdown formatting if the model wraps output in standard code blocks
    if raw_text.startswith("```json"):
        raw_text = raw_text.replace("```json", "", 1).rstrip("` \n")
    elif raw_text.startswith("```"):
        raw_text = raw_text.replace("```", "", 1).rstrip("` \n")

    try:
        data = json.loads(raw_text)
        return data.get("healed_selector")
    except Exception as e:
        print(f"[AI ERROR] Failed to parse Gemini response: {raw_text}")
        return None


def run_ai_self_healing_demo():
    html_content = """
    <!DOCTYPE html>
    <html>
    <body>
        <h2>Checkout Portal</h2>
        <!-- Intentionally mutated ID & Class by developers -->
        <button id="btn-submit-v2-renamed-99" class="btn btn-success checkout-action" data-action="pay">
            Pay Now ($49.99)
        </button>
    </body>
    </html>
    """
    
    temp_html = Path("temp_target.html")
    temp_html.write_text(html_content, encoding="utf-8")
    file_url = f"file://{temp_html.absolute()}"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(file_url)

        legacy_selector = "#btn-submit-v1" 
        element_intent = "The primary blue button used to complete payment and checkout"

        print("\n=== STEP 1: ATTEMPTING PRIMARY SELECTOR ===")
        print(f"[EXEC] Looking for: '{legacy_selector}'")

        try:
            page.click(legacy_selector, timeout=2000)
            print("[SUCCESS] Found with primary selector!")
        except Exception:
            print(f"[FAIL] Selector '{legacy_selector}' not found in DOM!")
            
            print("\n=== STEP 2: TRIGGERING GEMINI AI SELF-HEALING ===")
            current_dom = page.content()
            
            print("[AI] Sending page DOM snapshot and element intent to Gemini...")
            healed_selector = ask_gemini_for_healed_selector(current_dom, element_intent)
            
            print(f"[AI RESPONSE] Gemini identified new selector: '{healed_selector}'")

            print("\n=== STEP 3: EXECUTING ACTION WITH HEALED SELECTOR ===")
            if healed_selector:
                page.click(healed_selector)
                print(f"[SUCCESS] Test healed and clicked successfully using '{healed_selector}'!")
            else:
                print("[FATAL] AI could not determine a healed selector.")

        page.wait_for_timeout(3000)
        browser.close()
        
    if temp_html.exists():
        temp_html.unlink()


if __name__ == "__main__":
    run_ai_self_healing_demo()