"""Claim extraction and verification using LLM and web search."""
import os
import requests
from typing import List, Dict

try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False
    print("Warning: Tavily not available. Web search will be limited.")


class ClaimVerifier:
    """Extract claims from pitch decks and verify them using web search."""

    def __init__(self, use_local_llm: bool = True, ollama_url: str = "http://localhost:11434", tavily_key: str = None):
        self.use_local_llm = use_local_llm
        self.ollama_url = ollama_url
        self.model_name = "mistral:7b"
        if TAVILY_AVAILABLE and tavily_key:
            self.tavily = TavilyClient(api_key=tavily_key)
        else:
            self.tavily = None

    def extract_claims(self, pitch_deck_text: str) -> List[Dict]:
        """Extract verifiable claims from pitch deck using LLM."""
        # For very long documents, limit text to avoid timeouts
        # Keep first 15000 chars which is ~3000 words, enough for most pitch decks
        if len(pitch_deck_text) > 15000:
            print(f"  ⓘ  Document is very long ({len(pitch_deck_text)} chars). Analyzing first 15000 characters.")
            pitch_deck_text = pitch_deck_text[:15000]

        prompt = f"""You are analyzing a startup pitch deck. Extract all factual claims that can be verified.

Focus on:
1. Market size claims (TAM, SAM, market statistics)
2. Company traction (users, revenue, growth metrics)
3. Team backgrounds and credentials
4. Competitor information
5. Partnership claims
6. Financial projections or historical data

For each claim, provide:
- claim_text: The exact claim from the deck
- category: market_size, traction, team, competitors, partnerships, or financial
- importance: high, medium, or low
- specificity: The specific numbers or facts mentioned

Pitch Deck Content:
{pitch_deck_text}

Return the response as a structured list. Format each claim as:
CLAIM: [claim text]
CATEGORY: [category]
IMPORTANCE: [importance]
SPECIFICS: [specific facts/numbers]
---
"""

        # Retry logic: attempt up to 2 times if no claims are extracted
        max_attempts = 2
        for attempt in range(max_attempts):
            response = self._call_local_llm(
                system="You are an expert at analyzing startup pitch decks and identifying verifiable claims.",
                prompt=prompt,
                temperature=0.3
            )

            # Check if response contains an error
            if "Error:" in response:
                if attempt < max_attempts - 1:
                    print(f"  ⚠️  LLM error on attempt {attempt + 1}, retrying...")
                    continue
                else:
                    print(f"  ❌ LLM Error: {response}")
                    return []

            # Parse the response
            claims = self._parse_claims_response(response)

            # If we got claims, return them
            if len(claims) > 0:
                if attempt > 0:
                    print(f"  ✓ Successfully extracted claims on attempt {attempt + 2}")
                return claims

            # If no claims and we have retries left, try again
            if attempt < max_attempts - 1:
                print(f"  ⚠️  No claims extracted on attempt {attempt + 1}, retrying...")

        # If we exhausted all attempts and still have no claims
        return claims

    def _parse_claims_response(self, response_text: str) -> List[Dict]:
        """Parse the LLM response into structured claims."""
        claims = []

        # Remove markdown code blocks if present
        import re
        response_text = re.sub(r'```[a-z]*\n?', '', response_text)

        # Try splitting by "CLAIM:" markers first (handles both numbered and unnumbered)
        claim_blocks = re.split(r'\n(?=CLAIM:)', response_text, flags=re.IGNORECASE)

        # If no CLAIM: markers found, try numbered list format
        if len(claim_blocks) <= 1:
            claim_blocks = re.split(r'\n\d+\.\s+', response_text)

        for block in claim_blocks:
            if not block.strip():
                continue

            # Skip preamble text that doesn't contain claim markers
            if not re.search(r'claim:', block, re.IGNORECASE):
                continue

            claim = {}
            lines = block.strip().split("\n")

            for line in lines:
                line = line.strip()
                # Handle both "CLAIM:" and "Claim:" formats
                if re.match(r'^claim:', line, re.IGNORECASE):
                    # Extract text, removing quotes if present
                    claim_text = re.sub(r'^claim:\s*["\']?', '', line, flags=re.IGNORECASE)
                    claim_text = claim_text.rstrip('"\'"')
                    claim['claim_text'] = claim_text
                elif re.match(r'^category:', line, re.IGNORECASE):
                    category = re.sub(r'^category:\s*', '', line, flags=re.IGNORECASE)
                    # Remove parenthetical notes like "(implied)"
                    category = re.sub(r'\s*\(.*?\)\s*', '', category).strip()
                    claim['category'] = category
                elif re.match(r'^importance:', line, re.IGNORECASE):
                    importance = re.sub(r'^importance:\s*', '', line, flags=re.IGNORECASE)
                    claim['importance'] = importance.strip()
                elif re.match(r'^specifics:', line, re.IGNORECASE):
                    specifics = re.sub(r'^specifics:\s*', '', line, flags=re.IGNORECASE)
                    # Remove "None" entries or parenthetical explanations
                    if not specifics.lower().startswith('none'):
                        claim['specifics'] = specifics.strip()
                    else:
                        claim['specifics'] = ''

            # Only add claim if it has claim_text
            if claim.get('claim_text'):
                claims.append(claim)

        return claims

    def verify_claim(self, claim: Dict) -> Dict:
        """Verify a single claim using web search and LLM analysis."""
        claim_text = claim['claim_text']
        search_query = self._generate_search_query(claim_text)

        # Perform web search if Tavily is available
        search_results = ""
        if self.tavily:
            try:
                results = self.tavily.search(query=search_query, max_results=3)
                search_results = "\n\n".join([
                    f"Source: {r.get('url', 'N/A')}\n{r.get('content', '')}"
                    for r in results.get('results', [])
                ])
            except Exception as e:
                search_results = f"Search failed: {str(e)}"
        else:
            search_results = "Web search not available (Tavily API not configured)"

        # Analyze verification
        verification_prompt = f"""Analyze this claim from a startup pitch deck and determine if it can be verified:

Claim: {claim_text}

Web Search Results:
{search_results}

Provide a verification analysis with:
1. VERDICT: verified, partially_verified, unverified, or contradicted
2. CONFIDENCE: high, medium, or low
3. EVIDENCE: What evidence supports or contradicts the claim
4. CONCERNS: Any red flags or inconsistencies found
5. ADDITIONAL_CONTEXT: Relevant context from your knowledge

Be objective and thorough."""

        verification_result = self._call_local_llm(
            system="You are an expert fact-checker for startup claims.",
            prompt=verification_prompt,
            temperature=0.2
        )

        return {
            'claim': claim,
            'search_query': search_query,
            'search_results': search_results[:500] if search_results else "",
            'verification': verification_result
        }

    def _generate_search_query(self, claim_text: str) -> str:
        """Generate an effective search query for a claim."""
        response = self._call_local_llm(
            system="Convert this claim into a concise search query (max 10 words).",
            prompt=claim_text,
            temperature=0.1
        )
        return response.strip()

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
            # Increased timeout to 5 minutes for long documents
            response = requests.post(url, json=payload, timeout=300)
            response.raise_for_status()
            return response.json()['response']
        except Exception as e:
            print(f"Error calling local LLM: {e}")
            return f"Error: {str(e)}"
