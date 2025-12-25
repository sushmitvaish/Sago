#!/usr/bin/env python3
"""
Test script to verify the Sago setup is working correctly.
"""
import sys
import requests
from pathlib import Path


def test_ollama_connection():
    """Test if Ollama is running and Mistral model is available."""
    print("🔍 Testing Ollama connection...")

    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        response.raise_for_status()
        models = response.json()

        # Check if mistral:7b is available
        model_names = [model['name'] for model in models.get('models', [])]

        if 'mistral:7b' in model_names:
            print("  ✅ Ollama is running")
            print("  ✅ Mistral 7B model is available")
            return True
        else:
            print("  ❌ Mistral 7B model not found")
            print("  💡 Run: ollama pull mistral:7b")
            return False

    except requests.exceptions.ConnectionError:
        print("  ❌ Ollama is not running")
        print("  💡 Run: ollama serve")
        return False
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False


def test_dependencies():
    """Test if required Python packages are installed."""
    print("\n🔍 Testing Python dependencies...")

    required = ['PyPDF2', 'requests', 'google.auth', 'googleapiclient']
    missing = []

    for package in required:
        try:
            __import__(package.replace('.', '/').split('/')[0])
            print(f"  ✅ {package}")
        except ImportError:
            print(f"  ❌ {package} not installed")
            missing.append(package)

    if missing:
        print(f"\n  💡 Install missing packages:")
        print(f"     pip install -r requirements.txt")
        return False

    return True


def test_sample_decks():
    """Test if sample pitch decks exist."""
    print("\n🔍 Testing sample pitch decks...")

    decks_dir = Path("decks")
    if not decks_dir.exists():
        print("  ❌ decks/ directory not found")
        return False

    pdfs = list(decks_dir.glob("*.pdf"))
    if pdfs:
        print(f"  ✅ Found {len(pdfs)} sample pitch deck(s)")
        for pdf in pdfs:
            print(f"     - {pdf.name}")
        return True
    else:
        print("  ❌ No PDF files found in decks/")
        return False


def test_gmail_credentials():
    """Test if Gmail credentials are set up."""
    print("\n🔍 Testing Gmail credentials...")

    creds_file = Path("credentials.json")
    token_file = Path("token.json")

    if creds_file.exists():
        print("  ✅ credentials.json found")
    else:
        print("  ⚠️  credentials.json not found (needed for Gmail integration)")
        print("     See GMAIL_SETUP.md for instructions")

    if token_file.exists():
        print("  ✅ token.json found (already authenticated)")
    else:
        print("  ⚠️  token.json not found (will need to authenticate on first run)")

    return True


def test_local_llm_inference():
    """Test if local LLM can generate responses."""
    print("\n🔍 Testing local LLM inference...")

    try:
        url = "http://localhost:11434/api/generate"
        payload = {
            "model": "mistral:7b",
            "prompt": "Say 'Hello, Sago!' in exactly 3 words.",
            "stream": False
        }

        print("  Sending test prompt to Mistral 7B...")
        response = requests.post(url, json=payload, timeout=30)
        response.raise_for_status()

        result = response.json()
        output = result.get('response', '')

        print(f"  ✅ LLM response received: {output[:100]}...")
        return True

    except Exception as e:
        print(f"  ❌ LLM inference failed: {e}")
        return False


def main():
    """Run all tests."""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║         Sago Setup Verification                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    results = []

    # Run tests
    results.append(("Ollama Connection", test_ollama_connection()))
    results.append(("Python Dependencies", test_dependencies()))
    results.append(("Sample Pitch Decks", test_sample_decks()))
    results.append(("Gmail Credentials", test_gmail_credentials()))

    # Only test LLM inference if Ollama is running
    if results[0][1]:
        results.append(("LLM Inference", test_local_llm_inference()))

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:.<40} {status}")

    print("="*60)
    print(f"Tests Passed: {passed}/{total}")

    if passed == total:
        print("\n🎉 All tests passed! You're ready to use Sago.")
        print("\nNext steps:")
        print("  1. python main.py decks/airbnb-original-deck-2008-160901110708.pdf")
        print("  2. python main.py --gmail  (requires Gmail setup)")
    else:
        print("\n⚠️  Some tests failed. Please fix the issues above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
