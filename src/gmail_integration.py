"""Gmail integration for seamless pitch deck reception and processing."""
import os
import base64
from typing import List, Dict
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
          'https://www.googleapis.com/auth/gmail.send']


class GmailPitchDeckMonitor:
    """Monitor Gmail for pitch deck PDFs and trigger analysis."""

    def __init__(self, credentials_path: str = 'credentials.json'):
        self.credentials_path = credentials_path
        self.service = None
        self.authenticate()

    def authenticate(self):
        """Authenticate with Gmail API."""
        creds = None
        token_path = 'token.json'

        # Load existing credentials
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)

        # Refresh or get new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_path):
                    print(f"Error: {self.credentials_path} not found.")
                    print("Please download OAuth credentials from Google Cloud Console.")
                    return

                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)

            # Save credentials
            with open(token_path, 'w') as token:
                token.write(creds.to_json())

        self.service = build('gmail', 'v1', credentials=creds)

    def search_pitch_decks(
        self,
        query: str = 'has:attachment filename:pdf subject:("pitch deck" OR "investor deck" OR "fundraising deck")',
        max_results: int = 10
    ) -> List[Dict]:
        """Search for emails containing pitch deck PDFs.

        Default query searches for PDFs with specific pitch deck keywords in subject.
        Customize the query parameter for more control:

        Examples:
        - 'has:attachment filename:pdf from:founder@startup.com'
        - 'has:attachment filename:pdf subject:"pitch deck" after:2024/12/01'
        - 'has:attachment filename:pdf label:pitch-decks'
        """
        if not self.service:
            return []

        try:
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = results.get('messages', [])
            pitch_deck_emails = []

            for message in messages:
                msg_data = self._get_message_details(message['id'])
                if msg_data:
                    pitch_deck_emails.append(msg_data)

            return pitch_deck_emails

        except HttpError as error:
            print(f'An error occurred: {error}')
            return []

    def _get_message_details(self, msg_id: str) -> Dict:
        """Get detailed information about a specific message."""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=msg_id,
                format='full'
            ).execute()

            headers = message['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), '')
            date = next((h['value'] for h in headers if h['name'] == 'Date'), '')

            # Extract PDF attachments
            attachments = self._extract_attachments(message)

            return {
                'id': msg_id,
                'subject': subject,
                'from': sender,
                'date': date,
                'attachments': attachments
            }

        except HttpError as error:
            print(f'Error getting message details: {error}')
            return None

    def _extract_attachments(self, message: Dict) -> List[Dict]:
        """Extract PDF attachments from a message."""
        attachments = []

        def process_parts(parts):
            for part in parts:
                if part.get('filename') and part['filename'].endswith('.pdf'):
                    attachment = {
                        'filename': part['filename'],
                        'mime_type': part.get('mimeType', ''),
                        'attachment_id': part['body'].get('attachmentId', '')
                    }
                    attachments.append(attachment)

                if 'parts' in part:
                    process_parts(part['parts'])

        if 'parts' in message['payload']:
            process_parts(message['payload']['parts'])

        return attachments

    def download_attachment(
        self,
        msg_id: str,
        attachment_id: str,
        filename: str,
        output_dir: str = 'sample_inputs'
    ) -> str:
        """Download a PDF attachment."""
        try:
            Path(output_dir).mkdir(exist_ok=True)

            attachment = self.service.users().messages().attachments().get(
                userId='me',
                messageId=msg_id,
                id=attachment_id
            ).execute()

            file_data = base64.urlsafe_b64decode(attachment['data'])
            output_path = Path(output_dir) / filename

            with open(output_path, 'wb') as f:
                f.write(file_data)

            return str(output_path)

        except HttpError as error:
            print(f'Error downloading attachment: {error}')
            return None

    def send_analysis_email(
        self,
        to: str,
        subject: str,
        body: str
    ) -> bool:
        """Send analysis results back to the investor (True Agency)."""
        try:
            message = self._create_message(to, subject, body)
            sent_message = self.service.users().messages().send(
                userId='me',
                body=message
            ).execute()

            print(f"Email sent successfully. Message ID: {sent_message['id']}")
            return True

        except HttpError as error:
            print(f'Error sending email: {error}')
            return False

    def _create_message(self, to: str, subject: str, body: str) -> Dict:
        """Create an email message."""
        from email.mime.text import MIMEText
        import base64

        message = MIMEText(body)
        message['to'] = to
        message['subject'] = subject

        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        return {'raw': raw_message}


class GmailMonitoringAgent:
    """Autonomous agent that monitors Gmail and processes pitch decks."""

    def __init__(self, gmail_monitor: GmailPitchDeckMonitor):
        self.gmail = gmail_monitor

    def run_monitoring_cycle(self, processor_callback=None):
        """Run a single monitoring cycle."""
        print("Checking for new pitch decks in Gmail...")

        pitch_deck_emails = self.gmail.search_pitch_decks()

        if not pitch_deck_emails:
            print("No pitch decks found.")
            return

        print(f"Found {len(pitch_deck_emails)} emails with potential pitch decks.")

        for email_data in pitch_deck_emails:
            print(f"\nProcessing: {email_data['subject']}")
            print(f"From: {email_data['from']}")

            for attachment in email_data['attachments']:
                print(f"  - Downloading: {attachment['filename']}")

                pdf_path = self.gmail.download_attachment(
                    email_data['id'],
                    attachment['attachment_id'],
                    attachment['filename']
                )

                if pdf_path and processor_callback:
                    # Process the pitch deck
                    processor_callback(pdf_path, email_data)
