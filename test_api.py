import os
import sys
from dotenv import load_dotenv

load_dotenv(override=True)


def test_gemini() -> bool:
    print("\n--- Testing Gemini API ---")
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        print("[-] GEMINI_API_KEY not found in environment.")
        return False

    try:
        from google import genai

        client = genai.Client(api_key=gemini_key)
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents="Say hello! Confirm you are responding.",
            )
            print("[+] Success from Gemini API (gemini-2.5-flash):")
        except Exception as e:
            print(f"[!] gemini-2.5-flash failed ({e}). Falling back to gemini-2.0-flash...")
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents="Say hello! Confirm you are responding.",
            )
            print("[+] Success from Gemini API (gemini-2.0-flash):")

        print(response.text.strip())
        return True
    except Exception as e:
        print(f"[-] Gemini API Test Failed: {e}")
        return False


def test_anthropic() -> bool:
    print("\n--- Testing Anthropic API ---")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if not anthropic_key:
        print("[-] ANTHROPIC_API_KEY not found in environment.")
        return False

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=anthropic_key)
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=100,
            messages=[{"role": "user", "content": "Say hello! Confirm you are Claude."}],
        )
        print("[+] Success from Anthropic API:")
        print(response.content[0].text.strip())
        return True
    except Exception as e:
        print(f"[-] Anthropic API Test Failed: {e}")
        return False


if __name__ == "__main__":
    print("InsightGen API Diagnostic Tool")
    print("=============================")

    gemini_ok = test_gemini()
    anthropic_ok = test_anthropic()

    if not gemini_ok and not anthropic_ok:
        print("\n[!] WARNING: Neither API succeeded. Check GEMINI_API_KEY or ANTHROPIC_API_KEY in .env.")
        sys.exit(1)
    else:
        print("\n[+] Diagnostic complete.")
