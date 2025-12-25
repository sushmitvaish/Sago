"""Generate personalized questions based on verification results."""
import os
import requests
from typing import List, Dict


class QuestionGenerator:
    """Generate intelligent questions for investors to ask founders."""

    def __init__(self, use_local_llm: bool = True, ollama_url: str = "http://localhost:11434"):
        self.use_local_llm = use_local_llm
        self.ollama_url = ollama_url
        self.model_name = "mistral:7b"

    def generate_questions(
        self,
        verification_results: List[Dict],
        investor_preferences: Dict = None
    ) -> Dict:
        """Generate personalized questions based on verification and investor profile."""

        # Default investor preferences
        if not investor_preferences:
            investor_preferences = {
                'focus_areas': ['market_size', 'traction', 'team'],
                'investment_stage': 'seed',
                'risk_tolerance': 'medium'
            }

        # Prepare verification summary
        verification_summary = self._create_verification_summary(verification_results)

        prompt = f"""You are advising an investor who is evaluating a startup pitch deck.

Investor Profile:
- Focus Areas: {', '.join(investor_preferences.get('focus_areas', []))}
- Investment Stage: {investor_preferences.get('investment_stage', 'seed')}
- Risk Tolerance: {investor_preferences.get('risk_tolerance', 'medium')}

Verification Results Summary:
{verification_summary}

Generate a comprehensive list of questions for the investor to ask the founder, organized by priority and category.

Format your response as follows:

CRITICAL QUESTIONS (Must Ask):
1. [Question based on unverified or contradicted claims]
2. [Question about major red flags]
...

HIGH PRIORITY QUESTIONS:
1. [Question about partially verified claims]
2. [Question about missing information]
...

MEDIUM PRIORITY QUESTIONS:
1. [Question for deeper understanding]
2. [Question about competitive positioning]
...

STRATEGIC QUESTIONS:
1. [Question about long-term vision]
2. [Question about execution capability]
...

Each question should be:
- Specific and actionable
- Tied to evidence from verification
- Relevant to the investor's profile
- Designed to uncover truth, not to be confrontational
"""

        questions_text = self._call_local_llm(
            system="You are an expert investment advisor helping investors conduct thorough due diligence.",
            prompt=prompt,
            temperature=0.4
        )

        return {
            'questions': questions_text,
            'verification_summary': verification_summary,
            'investor_profile': investor_preferences
        }

    def _create_verification_summary(self, verification_results: List[Dict]) -> str:
        """Create a summary of verification results for context."""
        summary_parts = []

        for i, result in enumerate(verification_results, 1):
            claim = result['claim']['claim_text']
            verification = result['verification']

            summary_parts.append(f"{i}. {claim}\n   Verification: {verification[:200]}...\n")

        return "\n".join(summary_parts)

    def generate_followup_email(
        self,
        company_name: str,
        verification_results: List[Dict],
        meeting_context: str = ""
    ) -> str:
        """Generate a personalized follow-up email draft (demonstrates True Agency)."""

        prompt = f"""Draft a professional follow-up email to {company_name} after reviewing their pitch deck.

Meeting Context: {meeting_context if meeting_context else "Initial pitch deck review"}

Based on the verification analysis, create a warm but thorough email that:
1. Thanks them for sharing the deck
2. Expresses genuine interest in specific aspects
3. Politely requests clarification on 2-3 key points
4. Suggests next steps

Keep it concise (under 200 words), professional, and relationship-focused.
"""

        return self._call_local_llm(
            system="You are an experienced investor writing a follow-up email.",
            prompt=prompt,
            temperature=0.6
        )

    def _call_local_llm(self, system: str, prompt: str, temperature: float = 0.3) -> str:
        """Call local Ollama LLM."""
        url = f"{self.ollama_url}/api/generate"

        full_prompt = f"{system}\n\n{prompt}"

        payload = {
            "model": self.model_name,
            "prompt": full_prompt,
            "temperature": temperature,
            "stream": False
        }

        try:
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            return response.json()['response']
        except Exception as e:
            print(f"Error calling local LLM: {e}")
            return f"Error: {str(e)}"
