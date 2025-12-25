"""Main orchestrator for pitch deck analysis."""
import json
from pathlib import Path
from typing import Dict, List
from .pdf_extractor import PitchDeckExtractor
from .claim_verifier import ClaimVerifier
from .question_generator import QuestionGenerator


class PitchDeckAnalyzer:
    """Complete pitch deck analysis system."""

    def __init__(
        self,
        use_local_llm: bool = True,
        tavily_api_key: str = None,
        investor_profile: Dict = None
    ):
        self.claim_verifier = ClaimVerifier(
            use_local_llm=use_local_llm,
            tavily_key=tavily_api_key
        )
        self.question_generator = QuestionGenerator(use_local_llm=use_local_llm)

        self.investor_profile = investor_profile or {
            'name': 'Investor',
            'focus_areas': ['market_size', 'traction', 'team'],
            'investment_stage': 'seed',
            'risk_tolerance': 'medium',
            'sectors_of_interest': ['fintech', 'saas', 'marketplace']
        }

    def analyze_pitch_deck(
        self,
        pdf_path: str,
        output_dir: str = 'sample_outputs'
    ) -> Dict:
        """Complete analysis pipeline for a pitch deck."""

        print(f"\n{'='*60}")
        print(f"Analyzing Pitch Deck: {Path(pdf_path).name}")
        print(f"{'='*60}\n")

        # Step 1: Extract PDF content
        print("Step 1: Extracting PDF content...")
        extractor = PitchDeckExtractor(pdf_path)
        text_content = extractor.extract_text()
        metadata = extractor.get_metadata()
        print(f"  ✓ Extracted {metadata['num_pages']} pages")

        # Step 2: Extract claims
        print("\nStep 2: Extracting verifiable claims...")
        claims = self.claim_verifier.extract_claims(text_content)
        print(f"  ✓ Identified {len(claims)} verifiable claims")

        # Step 3: Verify all claims
        print("\nStep 3: Verifying claims...")
        verification_results = []

        # Sort claims by importance (high > medium > low)
        sorted_claims = sorted(
            claims,
            key=lambda x: {'high': 3, 'medium': 2, 'low': 1}.get(x.get('importance', 'low'), 0),
            reverse=True
        )

        for i, claim in enumerate(sorted_claims, 1):
            print(f"  [{i}/{len(sorted_claims)}] Verifying: {claim['claim_text'][:60]}...")
            result = self.claim_verifier.verify_claim(claim)
            verification_results.append(result)

        # Step 4: Generate questions
        print("\nStep 4: Generating personalized questions...")
        questions_result = self.question_generator.generate_questions(
            verification_results,
            self.investor_profile
        )
        print("  ✓ Questions generated")

        # Step 5: Generate follow-up email (True Agency)
        print("\nStep 5: Drafting follow-up email...")
        company_name = Path(pdf_path).stem
        followup_email = self.question_generator.generate_followup_email(
            company_name,
            verification_results
        )
        print("  ✓ Follow-up email drafted")

        # Compile results
        analysis_result = {
            'metadata': metadata,
            'all_claims': claims,
            'verified_claims': verification_results,
            'questions': questions_result['questions'],
            'followup_email': followup_email,
            'investor_profile': self.investor_profile
        }

        # Save results
        output_path = self._save_results(analysis_result, pdf_path, output_dir)
        print(f"\n{'='*60}")
        print(f"Analysis complete! Results saved to: {output_path}")
        print(f"{'='*60}\n")

        return analysis_result

    def _save_results(
        self,
        analysis_result: Dict,
        pdf_path: str,
        output_dir: str
    ) -> str:
        """Save analysis results to files."""
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)

        base_name = Path(pdf_path).stem

        # Save JSON results
        json_path = output_dir / f"{base_name}_analysis.json"
        with open(json_path, 'w') as f:
            json.dump(analysis_result, f, indent=2)

        # Save human-readable report
        report_path = output_dir / f"{base_name}_report.txt"
        with open(report_path, 'w') as f:
            f.write(self._format_report(analysis_result))

        return str(report_path)

    def _format_report(self, analysis: Dict) -> str:
        """Format analysis results into a readable report."""
        report = []
        report.append("=" * 80)
        report.append("PITCH DECK ANALYSIS REPORT")
        report.append("=" * 80)
        report.append(f"\nFile: {analysis['metadata']['file_name']}")
        report.append(f"Pages: {analysis['metadata']['num_pages']}")
        report.append(f"Total Claims Identified: {len(analysis['all_claims'])}")
        report.append(f"Claims Verified: {len(analysis['verified_claims'])}")

        report.append("\n" + "=" * 80)
        report.append("VERIFICATION RESULTS")
        report.append("=" * 80)

        for i, result in enumerate(analysis['verified_claims'], 1):
            report.append(f"\n[{i}] {result['claim']['claim_text']}")
            report.append(f"    Category: {result['claim'].get('category', 'N/A')}")
            report.append(f"    Importance: {result['claim'].get('importance', 'N/A')}")
            report.append(f"\n    Verification:")
            report.append(f"    {result['verification']}")
            report.append("")

        report.append("\n" + "=" * 80)
        report.append("RECOMMENDED QUESTIONS FOR FOUNDER")
        report.append("=" * 80)
        report.append(f"\n{analysis['questions']}")

        report.append("\n" + "=" * 80)
        report.append("DRAFT FOLLOW-UP EMAIL")
        report.append("=" * 80)
        report.append(f"\n{analysis['followup_email']}")

        report.append("\n" + "=" * 80)
        report.append("END OF REPORT")
        report.append("=" * 80)

        return "\n".join(report)
