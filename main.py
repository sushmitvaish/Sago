#!/usr/bin/env python3
"""
Sago Pitch Deck Verification Agent
Main entry point for analyzing pitch decks
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from src.pitch_deck_analyzer import PitchDeckAnalyzer
from src.gmail_integration import GmailPitchDeckMonitor, GmailMonitoringAgent

# Load environment variables
load_dotenv()


def analyze_local_pitch_deck(pdf_path: str):
    """Analyze a pitch deck from local file."""
    if not Path(pdf_path).exists():
        print(f"Error: File not found: {pdf_path}")
        return

    # Initialize analyzer with local LLM (Mistral 7B via Ollama)
    analyzer = PitchDeckAnalyzer(
        use_local_llm=True,  # Using local Mistral 7B
        tavily_api_key=os.getenv('TAVILY_API_KEY'),
        investor_profile={
            'name': 'Investor',
            'focus_areas': ['market_size', 'traction', 'team', 'competition'],
            'investment_stage': 'seed',
            'risk_tolerance': 'medium',
            'sectors_of_interest': ['marketplace', 'saas', 'consumer']
        }
    )

    # Run analysis
    results = analyzer.analyze_pitch_deck(pdf_path)

    print("\n✓ Analysis complete!")
    print(f"✓ Report saved to: sample_outputs/{Path(pdf_path).stem}_report.txt")


def monitor_gmail(custom_query: str = None):
    """Monitor Gmail for pitch deck PDFs and analyze them automatically."""
    print("Starting Gmail monitoring...")

    # Initialize Gmail monitor
    gmail = GmailPitchDeckMonitor()

    # Initialize analyzer with local LLM
    analyzer = PitchDeckAnalyzer(
        use_local_llm=True,
        tavily_api_key=os.getenv('TAVILY_API_KEY')
    )

    # Use custom query if provided
    if custom_query:
        print(f"Using custom Gmail query: {custom_query}")
        search_query = custom_query
    else:
        search_query = 'has:attachment filename:pdf subject:("pitch deck" OR "investor deck" OR "fundraising deck")'
        print(f"Using default query: {search_query}")

    def process_pitch_deck(pdf_path: str, email_data: dict):
        """Callback to process downloaded pitch decks."""
        print(f"\nAnalyzing: {pdf_path}")
        results = analyzer.analyze_pitch_deck(pdf_path)

        # Send results back via email (True Agency!)
        sender_email = email_data['from']
        subject = f"Re: Pitch Deck Analysis - {Path(pdf_path).stem}"
        body = results['followup_email']

        # Uncomment to enable auto-response
        # gmail.send_analysis_email(sender_email, subject, body)
        print(f"\n✓ Analysis complete. Draft email ready.")

    # Create monitoring agent
    agent = GmailMonitoringAgent(gmail)

    # Search with custom query
    print(f"Checking for pitch decks...")
    pitch_deck_emails = gmail.search_pitch_decks(query=search_query)

    if not pitch_deck_emails:
        print("No pitch decks found.")
        return

    print(f"Found {len(pitch_deck_emails)} emails with potential pitch decks.")

    for email_data in pitch_deck_emails:
        print(f"\nProcessing: {email_data['subject']}")
        print(f"From: {email_data['from']}")

        for attachment in email_data['attachments']:
            print(f"  - Downloading: {attachment['filename']}")

            pdf_path = gmail.download_attachment(
                email_data['id'],
                attachment['attachment_id'],
                attachment['filename']
            )

            if pdf_path:
                process_pitch_deck(pdf_path, email_data)


def main():
    """Main entry point."""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║         Sago Pitch Deck Verification Agent               ║
    ║   Hyper-Personalized Investment Due Diligence            ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python main.py <path_to_pitch_deck.pdf>   # Analyze local PDF")
        print("  python main.py --gmail [query]             # Monitor Gmail (optional custom query)")
        print("\nExamples:")
        print("  python main.py decks/airbnb-original-deck-2008-160901110708.pdf")
        print("  python main.py --gmail")
        print('  python main.py --gmail "has:attachment filename:pdf from:founder@startup.com"')
        print('  python main.py --gmail "has:attachment filename:pdf label:pitch-decks"')
        sys.exit(1)

    if sys.argv[1] == '--gmail':
        # Check if custom query provided
        custom_query = ' '.join(sys.argv[2:]) if len(sys.argv) > 2 else None
        monitor_gmail(custom_query)
    else:
        pdf_path = sys.argv[1]
        analyze_local_pitch_deck(pdf_path)


if __name__ == '__main__':
    main()
