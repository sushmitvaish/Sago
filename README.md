# Sago Pitch Deck Verification Agent

AI-powered agent that automatically verifies claims in startup pitch decks and generates personalized investor questions using local LLM (Mistral 7B).

## 🎯 Design Principles

1. **Seamless Integration** - Gmail API integration, works within existing workflow
2. **Hyper-Personalization** - Customizable investor profiles and tailored questions
3. **True Agency** - Autonomous verification and action, not just information provision

## 📁 File Structure

```
Sago/
├── src/
│   ├── pdf_extractor.py          # PDF text extraction with OCR support
│   ├── claim_verifier.py         # Claim extraction & verification (Mistral 7B + Tavily)
│   ├── question_generator.py     # Personalized question generation (Mistral 7B)
│   ├── pitch_deck_analyzer.py    # Main orchestrator
│   └── gmail_integration.py      # Gmail monitoring & email sending
├── decks/                        # Sample pitch decks
│   ├── airbnb-original-deck-2008-160901110708.pdf
│   ├── wework-pitch-deck.pdf
│   └── intercom.pdf
├── sample_outputs/               # Analysis results (JSON + TXT reports)
├── docs/
│   └── ARCHITECTURE.md           # System architecture document
├── main.py                       # Entry point
├── requirements.txt              # Python dependencies
├── .env                          # API keys (Tavily)
└── README.md
```

## 🚀 Installation

### Prerequisites

1. **Python 3.8+**
2. **Ollama with Mistral 7B** (local LLM)
3. **Tesseract** (for OCR)
4. **Gmail API credentials** (optional, for Gmail integration)
5. **Tavily API key** (optional, for web search)

### Step 1: Install System Dependencies

```bash
# Install Ollama (macOS/Linux)
curl -fsSL https://ollama.com/install.sh | sh

# Pull Mistral 7B model
ollama pull mistral:7b

# Start Ollama server (runs on localhost:11434)
ollama serve

# Install Tesseract (for OCR)
brew install tesseract  # macOS
# OR
sudo apt-get install tesseract-ocr  # Ubuntu/Debian

# Install Poppler (for PDF to image conversion)
brew install poppler  # macOS
# OR
sudo apt-get install poppler-utils  # Ubuntu/Debian
```

### Step 2: Install Python Dependencies

```bash
cd Sago
pip install -r requirements.txt
```

### Step 3: Configure API Keys

```bash
# Create .env file
echo "TAVILY_API_KEY=your_tavily_api_key_here" > .env
```

Get Tavily API key: https://tavily.com

## 🎬 Execution

### Analyze Local Pitch Deck

```bash
python main.py decks/airbnb-original-deck-2008-160901110708.pdf
python main.py decks/wework-pitch-deck.pdf
python main.py decks/intercom.pdf
```

### Monitor Gmail for Pitch Decks

```bash
# Default search: subject contains "pitch deck" OR "investor deck"
python main.py --gmail

# Custom query: specific sender
python main.py --gmail 'has:attachment filename:pdf from:founder@startup.com'

# Custom query: labeled emails
python main.py --gmail 'has:attachment filename:pdf label:pitch-decks'
```

**First time Gmail setup:**
1. Create OAuth credentials at [Google Cloud Console](https://console.cloud.google.com/)
2. Enable Gmail API
3. Download `credentials.json` to project root
4. Run `python main.py --gmail` and authenticate in browser
5. `token.json` will be saved for future use

## 📊 Output Files

Each analysis generates two files in `sample_outputs/`:

1. **`{deck_name}_analysis.json`** - Structured data with all claims, verifications, questions
2. **`{deck_name}_report.txt`** - Human-readable report with verification details

## 🔧 Key Features

- **OCR Support**: Automatically detects and processes image-based PDFs using Tesseract
- **Retry Logic**: Automatically retries claim extraction if first attempt fails
- **Web Verification**: Uses Tavily API to verify claims via web search
- **All Claims Verified**: Verifies every extracted claim (not just top 5)
- **Local LLM**: 100% local processing with Mistral 7B (no cloud API costs)
- **Comprehensive Logging**: Detailed logs in `logs/` directory for debugging and monitoring

## 🏗️ System Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed system design.

**High-level flow:**
```
PDF Input → OCR (if needed) → Claim Extraction (Mistral 7B)
→ Web Search (Tavily) → Verification (Mistral 7B)
→ Question Generation (Mistral 7B) → Report Output
```

## 🚨 Troubleshooting

**Check logs first:** All runs generate detailed logs in `logs/pitch_deck_analyzer_TIMESTAMP.log`

**Ollama not running:**
```bash
curl http://localhost:11434/api/tags  # Check if running
ollama serve  # Start server
```

**OCR not working:**
```bash
# Check Tesseract installation
tesseract --version

# Check Poppler installation
pdftoppm -v
```

**Gmail authentication issues:**
```bash
rm token.json  # Delete old token
python main.py --gmail  # Re-authenticate
```

**Zero claims extracted:** Check logs for LLM errors, timeouts, or parsing issues

## 👤 Author

Sushmit Vaish - Sago Technical Assignment
