"""
Deed Validator - Paranoid Engineering for Financial Documents

This module demonstrates the separation of concerns between AI-assisted parsing
and rigorous code-based validation for financial/legal documents.
"""

import json
import re
from datetime import datetime
from typing import Dict, Tuple, List
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


class ValidationError(Exception):
    """Base exception for validation errors"""
    pass


class DateLogicError(ValidationError):
    """Raised when date logic is impossible (e.g., recorded before signed)"""
    pass


class MoneyDiscrepancyError(ValidationError):
    """Raised when numeric and written amounts don't match"""
    pass


class MoneyParseError(ValidationError):
    """Raised when written amount cannot be parsed"""
    pass


class CountyNotFoundError(ValidationError):
    """Raised when county cannot be matched to reference data"""
    pass


class ParseError(ValidationError):
    """Raised when required fields cannot be parsed from input"""
    pass


@dataclass
class DeedData:
    """Structured deed data after LLM parsing"""
    doc_number: str
    county: str
    state: str
    date_signed: str
    date_recorded: str
    grantor: str
    grantee: str
    amount_numeric: Decimal
    amount_words: str
    apn: str
    status: str


class DeedValidator:
    """
    Validates deed data with paranoid engineering principles.
    
    Key principle: NEVER trust AI output. Always validate with explicit code.
    """
    
    # Default county data (fallback if file doesn't exist)
    DEFAULT_COUNTIES = [
        {"name": "Santa Clara", "tax_rate": 0.012},
        {"name": "San Mateo", "tax_rate": 0.011},
        {"name": "Santa Cruz", "tax_rate": 0.010}
    ]
    
    # County aliases for deterministic matching (all normalized - no periods)
    COUNTY_ALIASES = {
        "s clara": "Santa Clara",
        "santa clara": "Santa Clara",
        "s mateo": "San Mateo",
        "san mateo": "San Mateo",
        "s cruz": "Santa Cruz",
        "santa cruz": "Santa Cruz",
    }
    
    def __init__(self, counties_file: str = "counties.json"):
        self.counties = self._load_counties(counties_file)
        
    def _load_counties(self, filepath: str) -> Dict[str, Decimal]:
        """Load county tax rates from reference file with fallback"""
        path = Path(filepath)
        
        # If file doesn't exist, create it with defaults
        if not path.exists():
            print(f"⚠️  {filepath} not found, creating with default data...")
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, 'w') as f:
                json.dump(self.DEFAULT_COUNTIES, f, indent=2)
            data = self.DEFAULT_COUNTIES
        else:
            with open(filepath, 'r') as f:
                data = json.load(f)
        
        # Use Decimal for financial calculations
        return {county['name']: Decimal(str(county['tax_rate'])) for county in data}
    
    def validate_dates(self, date_signed: str, date_recorded: str) -> None:
        """
        CRITICAL: Validate date logic with explicit code.
        
        A document cannot be recorded before it's signed - that's physically impossible
        and could indicate fraud or data corruption.
        
        Args:
            date_signed: Date in YYYY-MM-DD format
            date_recorded: Date in YYYY-MM-DD format
            
        Raises:
            DateLogicError: If recorded date is before signed date
        """
        signed = datetime.strptime(date_signed, "%Y-%m-%d")
        recorded = datetime.strptime(date_recorded, "%Y-%m-%d")
        
        if recorded < signed:
            raise DateLogicError(
                f"CRITICAL: Document recorded ({date_recorded}) before it was signed ({date_signed}). "
                f"This is logically impossible and indicates data corruption or fraud."
            )
    
    def validate_amount(self, numeric: Decimal, words: str) -> None:
        """
        CRITICAL: Validate that numeric and written amounts match.
        
        Financial documents often include both for verification. Any discrepancy
        could indicate fraud, OCR error, or tampering.
        
        Args:
            numeric: The numeric amount (e.g., Decimal('1250000.00'))
            words: The written amount (e.g., "One Million Two Hundred Fifty Thousand")
            
        Raises:
            MoneyDiscrepancyError: If amounts don't match
        """
        words_as_number = self._words_to_number(words)
        
        # Use Decimal comparison (no floating point issues)
        if abs(numeric - words_as_number) > Decimal('0.01'):
            raise MoneyDiscrepancyError(
                f"CRITICAL: Amount discrepancy detected. "
                f"Numeric: ${numeric:,.2f}, Written: ${words_as_number:,.2f} "
                f"(Difference: ${abs(numeric - words_as_number):,.2f}). "
                f"This could indicate fraud or data corruption."
            )
    
    def _words_to_number(self, words: str) -> Decimal:
        """
        Convert written number to numeric value.
        
        This is explicit code logic, not AI inference.
        Uses Decimal for financial precision.
        
        Raises:
            MoneyParseError: If unknown tokens are encountered
        """
        original_words = words
        words = words.lower().strip()
        
        # Remove "dollars" and "and" (common in written amounts)
        words = re.sub(r'\bdollars?\b', '', words)
        words = re.sub(r'\band\b', '', words)
        # Normalize all whitespace to single spaces
        words = re.sub(r'\s+', ' ', words).strip()
        
        # Number word mappings
        ones = {
            'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4,
            'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9,
            'ten': 10, 'eleven': 11, 'twelve': 12, 'thirteen': 13,
            'fourteen': 14, 'fifteen': 15, 'sixteen': 16, 'seventeen': 17,
            'eighteen': 18, 'nineteen': 19
        }
        
        tens = {
            'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50,
            'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90
        }
        
        scales = {
            'hundred': 100,
            'thousand': 1000,
            'million': 1000000,
            'billion': 1000000000
        }
        
        total = 0
        current = 0
        
        tokens = words.replace('-', ' ').split()
        
        for token in tokens:
            if not token:  # Skip empty tokens
                continue
                
            if token in ones:
                current += ones[token]
            elif token in tens:
                current += tens[token]
            elif token in scales:
                if token == 'hundred':
                    # Handle "hundred" safely - if current is 0, treat as 1 * 100
                    if current == 0:
                        current = 1
                    current *= scales[token]
                else:
                    # For thousand, million, billion
                    if current == 0:
                        current = 1
                    current *= scales[token]
                    total += current
                    current = 0
            else:
                # Unknown token - fail loudly with custom exception
                raise MoneyParseError(
                    f"Unknown token '{token}' in amount string: '{original_words}'. "
                    f"Cannot safely convert to number."
                )
        
        return Decimal(str(total + current))
    
    def match_county(self, fuzzy_county: str) -> Tuple[str, Decimal]:
        """
        Match fuzzy county name to canonical name and retrieve tax rate.
        
        Uses deterministic alias mapping first, then fallback to fuzzy matching.
        
        Args:
            fuzzy_county: Potentially abbreviated or misspelled county name
            
        Returns:
            Tuple of (canonical_name, tax_rate)
            
        Raises:
            CountyNotFoundError: If no match found
        """
        # Normalize input - remove periods, normalize whitespace, lowercase
        normalized = re.sub(r'\s+', ' ', fuzzy_county.lower().replace('.', '')).strip()
        
        # Try alias map first (most deterministic)
        if normalized in self.COUNTY_ALIASES:
            canonical = self.COUNTY_ALIASES[normalized]
            return canonical, self.counties[canonical]
        
        # Try exact match
        for county_name in self.counties:
            if county_name.lower() == normalized:
                return county_name, self.counties[county_name]
        
        # Fallback: partial match (handles edge cases not in alias map)
        for county_name in self.counties:
            county_lower = county_name.lower()
            
            # Check if all words in fuzzy appear in county name
            fuzzy_words = normalized.split()
            county_words = county_lower.split()
            
            # Match if fuzzy words are prefixes or full matches of county words
            matches = 0
            for fuzzy_word in fuzzy_words:
                for county_word in county_words:
                    if county_word.startswith(fuzzy_word) or fuzzy_word.startswith(county_word):
                        matches += 1
                        break
            
            if matches == len(fuzzy_words):
                return county_name, self.counties[county_name]
        
        raise CountyNotFoundError(
            f"County '{fuzzy_county}' not found in reference data. "
            f"Available counties: {', '.join(self.counties.keys())}"
        )
    
    def calculate_closing_costs(self, amount: Decimal, tax_rate: Decimal) -> Dict[str, Decimal]:
        """Calculate closing costs based on amount and county tax rate"""
        # Quantize to 2 decimal places for clean financial output
        tax = (amount * tax_rate).quantize(Decimal("0.01"))
        total = (amount + tax).quantize(Decimal("0.01"))
        return {
            'purchase_amount': amount,
            'county_tax': tax,
            'total': total
        }


def parse_deed_with_llm(raw_text: str) -> DeedData:
    """
    Parse messy OCR text using LLM.
    
    In production, this would call OpenAI/Anthropic API with structured output.
    For this demo, we use a simple regex fallback parser to show it works end-to-end.
    
    IMPORTANT: This function is NOT trusted. All output must be validated.
    
    Raises:
        ParseError: If required fields cannot be extracted
    """
    # Simple regex-based parser (fallback for demo)
    # In production, replace with actual LLM API call
    
    doc_match = re.search(r'Doc:\s*([^\n]+)', raw_text)
    county_match = re.search(r'County:\s*([^\|]+)', raw_text)
    state_match = re.search(r'State:\s*(\w+)', raw_text)
    date_signed_match = re.search(r'Date Signed:\s*(\d{4}-\d{2}-\d{2})', raw_text)
    date_recorded_match = re.search(r'Date Recorded:\s*(\d{4}-\d{2}-\d{2})', raw_text)
    grantor_match = re.search(r'Grantor:\s*([^\n]+)', raw_text)
    grantee_match = re.search(r'Grantee:\s*([^\n]+)', raw_text)
    amount_match = re.search(r'Amount:\s*\$?([\d,]+\.?\d*)\s*\(([^)]+)\)', raw_text)
    apn_match = re.search(r'APN:\s*([^\n]+)', raw_text)
    status_match = re.search(r'Status:\s*([^\n]+)', raw_text)
    
    # Paranoid validation: fail loudly if critical fields are missing
    missing_fields = []
    if not doc_match:
        missing_fields.append("Doc number")
    if not date_signed_match:
        missing_fields.append("Date Signed")
    if not date_recorded_match:
        missing_fields.append("Date Recorded")
    if not amount_match:
        missing_fields.append("Amount")
    if not county_match:
        missing_fields.append("County")
    
    if missing_fields:
        raise ParseError(
            f"Parser failed to extract required fields: {', '.join(missing_fields)}. "
            f"Cannot proceed with validation."
        )
    
    return DeedData(
        doc_number=doc_match.group(1).strip(),
        county=county_match.group(1).strip(),
        state=state_match.group(1).strip() if state_match else "UNKNOWN",
        date_signed=date_signed_match.group(1).strip(),
        date_recorded=date_recorded_match.group(1).strip(),
        grantor=grantor_match.group(1).strip() if grantor_match else "UNKNOWN",
        grantee=grantee_match.group(1).strip() if grantee_match else "UNKNOWN",
        amount_numeric=Decimal(amount_match.group(1).replace(',', '')),
        amount_words=amount_match.group(2).strip(),
        apn=apn_match.group(1).strip() if apn_match else "UNKNOWN",
        status=status_match.group(1).strip() if status_match else "UNKNOWN"
    )


def main():
    """Main workflow demonstrating paranoid engineering"""
    
    # The messy input (EXACT string from requirements - verbatim)
    RAW_OCR_TEXT = """*** RECORDING REQ ***
Doc: DEED-TRUST-0042
County: S. Clara | State: CA
Date Signed: 2024-01-15
Date Recorded: 2024-01-10
Grantor:  T.E.S.L.A. Holdings LLC
Grantee:  John  &  Sarah  Connor
Amount: $1,250,000.00 (One Million Two Hundred Thousand Dollars)
APN: 992-001-XA
Status: PRELIMINARY
*** END ***"""
    
    print("=" * 70)
    print("DEED VALIDATOR - Paranoid Engineering Demo")
    print("=" * 70)
    print("\n1. RAW OCR INPUT:")
    print(RAW_OCR_TEXT)
    
    # Step 1: Parse with LLM (AI-assisted, not trusted)
    print("\n2. PARSING WITH LLM...")
    try:
        deed_data = parse_deed_with_llm(RAW_OCR_TEXT)
        print("✓ LLM extracted structured data")
    except ParseError as e:
        print(f"✗ PARSING FAILED: {e}")
        return
    
    # Step 2: Initialize validator with reference data
    print("\n3. INITIALIZING VALIDATOR...")
    validator = DeedValidator("counties.json")
    print("✓ Loaded county reference data")
    
    # Step 3: Enrich data (fuzzy county matching)
    print("\n4. ENRICHING DATA...")
    try:
        canonical_county, tax_rate = validator.match_county(deed_data.county)
        print(f"✓ Matched '{deed_data.county}' → '{canonical_county}' (tax rate: {tax_rate})")
    except CountyNotFoundError as e:
        print(f"✗ ENRICHMENT FAILED: {e}")
        return
    
    # Step 4: CRITICAL VALIDATIONS (Code-based, not AI)
    # Collect ALL errors before rejecting (paranoid validation shows everything wrong)
    print("\n5. RUNNING CRITICAL VALIDATIONS...")
    print("-" * 70)
    
    validation_errors: List[str] = []
    
    # Validation 1: Date Logic
    print("\n[VALIDATION 1: Date Logic]")
    try:
        validator.validate_dates(deed_data.date_signed, deed_data.date_recorded)
        print("✓ Date logic is valid")
    except DateLogicError as e:
        print(f"✗ DATE LOGIC ERROR: {e}")
        validation_errors.append(f"Date Logic: {e}")
    
    # Validation 2: Money Verification
    print("\n[VALIDATION 2: Money Verification]")
    try:
        validator.validate_amount(deed_data.amount_numeric, deed_data.amount_words)
        print("✓ Amount verification passed")
    except MoneyDiscrepancyError as e:
        print(f"✗ MONEY DISCREPANCY: {e}")
        validation_errors.append(f"Money Verification: {e}")
    except MoneyParseError as e:
        print(f"✗ MONEY PARSING ERROR: {e}")
        validation_errors.append(f"Money Parsing: {e}")
    
    # If any validation failed, reject with all errors
    if validation_errors:
        print("\n" + "=" * 70)
        print("⚠️  VALIDATION FAILED - Document REJECTED")
        print("=" * 70)
        print(f"\nTotal errors found: {len(validation_errors)}")
        for i, error in enumerate(validation_errors, 1):
            # Print full error (don't truncate - important for review)
            print(f"{i}. {error}")
        return
    
    # Step 5: Calculate closing costs
    print("\n6. CALCULATING CLOSING COSTS...")
    costs = validator.calculate_closing_costs(deed_data.amount_numeric, tax_rate)
    print(f"Purchase Amount: ${costs['purchase_amount']:,.2f}")
    print(f"County Tax ({tax_rate*100}%): ${costs['county_tax']:,.2f}")
    print(f"Total: ${costs['total']:,.2f}")
    
    print("\n" + "=" * 70)
    print("✓ DEED VALIDATED AND ACCEPTED")
    print("=" * 70)


if __name__ == "__main__":
    main()
