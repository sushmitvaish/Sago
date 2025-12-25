# Sago Pitch Deck Verification Agent - System Architecture

## Executive Summary

The Sago Pitch Deck Verification Agent is an autonomous AI system that helps investors perform due diligence on startup pitch decks. It seamlessly integrates with Gmail, uses a local LLM for privacy and cost-efficiency, and takes autonomous actions to verify claims and generate investor questions.

---

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         INVESTOR WORKFLOW                            │
│                                                                      │
│  1. Receives pitch deck via Gmail                                   │
│  2. Sago agent auto-detects and processes                          │
│  3. Receives analysis + questions via email                         │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      GMAIL INTEGRATION LAYER                         │
│  Component: GmailPitchDeckMonitor                                   │
│                                                                      │
│  • Monitors inbox for pitch deck PDFs                               │
│  • Downloads attachments automatically                               │
│  • Sends analysis results via email (True Agency)                   │
│                                                                      │
│  Technology: Google Gmail API, OAuth 2.0                            │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      PDF EXTRACTION LAYER                            │
│  Component: PitchDeckExtractor                                      │
│                                                                      │
│  • Extracts text from PDF pages (PyPDF2)                           │
│  • Detects image-based PDFs (low word count/quality)               │
│  • Automatic OCR fallback for scanned documents                     │
│  • Prepares content for LLM analysis                                │
│                                                                      │
│  Technology: PyPDF2, pdf2image, pytesseract, Poppler               │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   CLAIM EXTRACTION & ANALYSIS                        │
│  Component: ClaimVerifier                                           │
│                                                                      │
│  Input: Raw pitch deck text (max 15000 chars)                      │
│  Process:                                                           │
│    1. LLM analyzes deck for verifiable claims                       │
│    2. Flexible parsing (handles varied LLM output formats)         │
│    3. Retry logic (max 2 attempts for reliability)                 │
│    4. Categorizes claims (market_size, traction, team, etc.)       │
│    5. Prioritizes by importance (high, medium, low)                │
│                                                                      │
│  Output: Structured list of claims                                  │
│  Technology: Local Mistral 7B via Ollama (300s timeout)            │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      VERIFICATION ENGINE                             │
│  Component: ClaimVerifier.verify_claim()                            │
│                                                                      │
│  Verifies ALL claims (sorted by importance: high → medium → low)   │
│                                                                      │
│  For each claim:                                                    │
│    ┌────────────────┐          ┌─────────────────┐                │
│    │ Generate       │          │ Web Search      │                │
│    │ Search Query   │  ─────>  │ (Tavily API)    │                │
│    │ (LLM)          │          │ max_results=3   │                │
│    └────────────────┘          └─────────────────┘                │
│             │                           │                           │
│             └───────────┬───────────────┘                           │
│                         ▼                                            │
│              ┌─────────────────────┐                                │
│              │ Verification        │                                │
│              │ Analysis (LLM)      │                                │
│              │                     │                                │
│              │ • Verdict           │                                │
│              │ • Confidence        │                                │
│              │ • Evidence          │                                │
│              │ • Red Flags         │                                │
│              └─────────────────────┘                                │
│                                                                      │
│  Technology: Mistral 7B + Tavily Search API                         │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  PERSONALIZATION & INTELLIGENCE                      │
│  Component: QuestionGenerator                                       │
│                                                                      │
│  Inputs:                                                            │
│    • Verification results                                           │
│    • Investor profile (focus areas, stage, risk tolerance)         │
│                                                                      │
│  Generates:                                                         │
│    1. CRITICAL questions (unverified/contradicted claims)          │
│    2. HIGH PRIORITY questions (gaps, inconsistencies)              │
│    3. MEDIUM PRIORITY questions (deeper understanding)             │
│    4. STRATEGIC questions (long-term vision)                        │
│    5. Follow-up email draft                                         │
│                                                                      │
│  Technology: Mistral 7B with custom prompts                         │
└─────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      OUTPUT & ACTION LAYER                           │
│  Component: PitchDeckAnalyzer                                       │
│                                                                      │
│  Deliverables:                                                      │
│    • JSON analysis (structured data)                                │
│    • Human-readable report                                          │
│    • Draft follow-up email                                          │
│                                                                      │
│  Actions (True Agency):                                             │
│    • Auto-save analysis to output folder                            │
│    • (Optional) Auto-send email to investor                         │
│    • (Optional) Auto-respond to founder                             │
│                                                                      │
│  Technology: Python, JSON, Email templating                         │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Design Principles Implementation

### 1. Seamless Integration ✅

**Challenge**: Investors shouldn't need to adopt new tools or interfaces.

**Solution**:
- **Gmail API Integration**: Agent monitors the investor's existing Gmail inbox
- **No New App Required**: Everything happens via email
- **Automatic Processing**: PDFs are detected and processed without manual intervention
- **Email Response**: Results delivered directly to inbox

**Technical Implementation**:
```python
# Gmail monitoring loop
gmail.search_pitch_decks(query="has:attachment filename:pdf pitch deck")
# Auto-download and process
# Send results back via email
gmail.send_analysis_email(to=investor, body=analysis)
```

### 2. Hyper-Personalization ✅

**Challenge**: Every investor has different priorities and investment theses.

**Solution**:
- **Investor Profile System**: Customizable preferences for focus areas, stage, risk tolerance
- **Tailored Question Generation**: Questions prioritized based on investor profile
- **Context-Aware Analysis**: Historical interactions and preferences inform future analyses

**Technical Implementation**:
```python
investor_profile = {
    'focus_areas': ['market_size', 'traction', 'team'],
    'investment_stage': 'seed',
    'risk_tolerance': 'medium',
    'sectors_of_interest': ['marketplace', 'saas']
}
# Questions generated based on profile
questions = generator.generate_questions(verification_results, investor_profile)
```

**Personalization Example**:
- Seed investor → Focus on team, initial traction, market opportunity
- Growth investor → Focus on unit economics, retention, scalability
- Risk-averse investor → Higher scrutiny on unverified claims

### 3. True Agency ✅

**Challenge**: System should take actions, not just provide information.

**Solution**:

**Autonomous Actions**:
1. **Auto-Detection**: Monitors Gmail and detects pitch decks without prompting
2. **Auto-Extraction**: Identifies and extracts verifiable claims from decks
3. **Auto-Verification**: Searches web and verifies claims independently
4. **Auto-Generation**: Creates investor questions without templates
5. **Auto-Composition**: Drafts professional follow-up emails
6. **Auto-Response**: (Optional) Sends analysis back to investor

**Examples of Agency**:
```python
# Action 1: Autonomous claim identification
claims = verifier.extract_claims(pitch_deck_text)

# Action 2: Autonomous verification
for claim in claims:
    verification = verifier.verify_claim(claim)  # Searches web, analyzes

# Action 3: Autonomous question generation
questions = generator.generate_questions(verifications)

# Action 4: Autonomous email drafting
email = generator.generate_followup_email(company, verifications)

# Action 5: Autonomous sending (optional)
gmail.send_analysis_email(investor, email)
```

---

## Technology Stack

### Core Components

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **LLM** | Mistral 7B (Ollama) | Local, private, cost-free AI inference |
| **PDF Processing** | PyPDF2 | Extract text from pitch decks |
| **OCR Engine** | Tesseract + pdf2image | Handle image-based/scanned PDFs |
| **Email Integration** | Gmail API | Seamless inbox monitoring |
| **Web Verification** | Tavily API | Real-time claim verification |
| **Logging** | Python logging | Comprehensive debugging and monitoring |
| **Language** | Python 3.8+ | System implementation |

### Why Local LLM (Mistral 7B)?

**Advantages**:
1. **Privacy**: Investor data never leaves local machine
2. **Cost**: Zero API costs for LLM calls
3. **Speed**: No network latency for inference
4. **Control**: Full control over model and parameters
5. **Reliability**: No dependency on external API uptime

**Trade-offs**:
- Requires local setup (Ollama)
- Slightly lower quality vs. GPT-4 (but sufficient for task)
- Requires local compute resources
- Output format inconsistency (mitigated with retry logic)

---

## Data Flow

### 1. Ingestion Flow
```
Gmail Inbox → Email Detection → PDF Download → Text Extraction
```

### 2. Analysis Flow
```
Text → Claim Extraction → Verification → Question Generation
```

### 3. Output Flow
```
Analysis Results → JSON + Report → Email Delivery → Investor Action
```

---

## Key Design Decisions

### 1. Local LLM vs Cloud API

**Decision**: Use local Mistral 7B via Ollama

**Rationale**:
- Privacy: Pitch decks contain sensitive information
- Cost: Assignment is a prototype; zero API costs
- Demonstration: Shows technical capability to integrate different LLM backends
- Flexibility: Easy to swap for OpenAI/Claude if needed

### 2. Gmail vs Slack vs Web App

**Decision**: Gmail integration for MVP

**Rationale**:
- Email is universal—every investor uses it
- No new app to learn
- Async workflow fits investor behavior
- Easy to expand to Slack/WhatsApp later

**Future**: Multi-channel support (Slack, Teams, WhatsApp)

### 3. Real-time vs Batch Processing

**Decision**: Batch processing with manual trigger

**Rationale**:
- Simpler implementation for MVP
- Gives investor control
- Avoids constant polling

**Future**: Webhook-based real-time processing

### 4. Automated Email Sending

**Decision**: Generate draft, don't auto-send by default

**Rationale**:
- Investor maintains control
- Avoids accidentally sending incorrect analysis
- Easy to enable for power users

**Configuration**: Simple flag to enable auto-send

---

## Scalability Considerations

### Current Architecture
- Single-threaded processing
- Local file storage
- Manual triggering
- File-based logging in `logs/` directory

### Production Enhancements
1. **Distributed Processing**: Queue system (Celery/RabbitMQ)
2. **Database**: PostgreSQL for historical tracking
3. **Caching**: Redis for frequently accessed data
4. **Multi-user**: User management and authentication
5. **Cloud Deployment**: AWS Lambda + S3 for serverless
6. **Monitoring**: Centralized logging (ELK stack), metrics (Prometheus), error tracking (Sentry)

---

## Security & Privacy

### Data Handling
- Pitch decks processed locally (never sent to external APIs except search)
- OAuth 2.0 for Gmail access
- Token storage in local encrypted file
- No permanent storage of sensitive data (configurable)

### API Key Management
- Environment variables for API keys
- `.env` file excluded from version control
- Principle of least privilege for Gmail scopes

---

## Future Roadmap

### Phase 1: MVP (Current)
- Gmail integration
- Local LLM processing
- Claim verification
- Question generation

### Phase 2: Multi-Channel
- Slack integration
- WhatsApp/Telegram support
- Web interface

### Phase 3: Intelligence
- Historical tracking of startups
- Automated news monitoring
- Portfolio company updates
- Competitive intelligence

### Phase 4: Enterprise
- Multi-user support
- Team collaboration
- CRM integration (Salesforce, HubSpot)
- Custom LLM fine-tuning

---

## Conclusion

This architecture demonstrates all three Sago design principles:

1. **Seamless Integration**: Gmail API, no new tools
2. **Hyper-Personalization**: Investor profiles, tailored questions
3. **True Agency**: Autonomous verification and action

The system uses modern AI (local LLM) to solve a real investor pain point: verifying pitch deck claims efficiently and generating intelligent questions for founder conversations.

---

**Document Version**: 1.0
**Date**: December 2024
**Author**: Sushmit Vaish
**Purpose**: Sago Technical Assignment
