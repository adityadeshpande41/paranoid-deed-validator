"""
Deed Validator with REAL LLM Integration

This version uses OpenAI's API to actually parse the messy OCR text.
The key point: even with a real LLM, we still need rigorous code validation.
"""

import os
from openai import OpenAI
from deed_validator import (
    DeedValidator, 
    DeedData, 
    DateLogicError, 
    MoneyDiscrepancyError,
    MoneyParseError,
    CountyNotFoundError,
    ParseError
)
from decimal import Decimal
from typing import List
import json


def parse_deed_with_openai(raw_text: str, api_key: str) -> DeedData:
    """
    Parse messy OCR text using OpenAI GPT-4.
    
    This is the REAL implementation - it actually calls the API.
    
    CRITICAL: Even though we use GPT-4, we DO NOT trust it for validation.
    The LLM extracts data, but code validates it.
    """
    client = OpenAI(api_key=api_key)
    
    system_prompt = """You are a document parser for legal deed documents. Extract structured data EXACTLY as it appears.

CRITICAL RULES:
1. Extract data EXACTLY as written - do not correct errors
2. Do not validate dates or amounts - just extract them
3. If a field is missing, return null
4. Return ONLY valid JSON, no other text

Return JSON with these exact fields:
{
    "doc_number": "string or null",
    "county": "string or null",
    "state": "string or null",
    "date_signed": "YYYY-MM-DD or null",
    "date_recorded": "YYYY-MM-DD or null",
    "grantor": "string or null",
    "grantee": "string or null",
    "amount_numeric": "number as string (no commas) or null",
    "amount_words": "string or null",
    "apn": "string or null",
    "status": "string or null"
}"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Using mini for cost efficiency
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": raw_text}
            ],
            temperature=0,  # Deterministic output
            response_format={"type": "json_object"}
        )
        
        data = json.loads(response.choices[0].message.content)
        
        # Validate required fields are present
        missing_fields = []
        if not data.get("doc_number"):
            missing_fields.append("Doc number")
        if not data.get("date_signed"):
            missing_fields.append("Date Signed")
        if not data.get("date_recorded"):
            missing_fields.append("Date Recorded")
        if not data.get("amount_numeric"):
            missing_fields.append("Amount (numeric)")
        if not data.get("amount_words"):
            missing_fields.append("Amount (words)")
        if not data.get("county"):
            missing_fields.append("County")
        
        if missing_fields:
            raise ParseError(
                f"LLM failed to extract required fields: {', '.join(missing_fields)}"
            )
        
        return DeedData(
            doc_number=data["doc_number"],
            county=data["county"],
            state=data.get("state", "UNKNOWN"),
            date_signed=data["date_signed"],
            date_recorded=data["date_recorded"],
            grantor=data.get("grantor", "UNKNOWN"),
            grantee=data.get("grantee", "UNKNOWN"),
            amount_numeric=Decimal(str(data["amount_numeric"])),
            amount_words=data["amount_words"],
            apn=data.get("apn", "UNKNOWN"),
            status=data.get("status", "UNKNOWN")
        )
        
    except json.JSONDecodeError as e:
        raise ParseError(f"LLM returned invalid JSON: {e}")
    except Exception as e:
        raise ParseError(f"LLM parsing failed: {e}")


def main():
    """Main workflow with REAL LLM integration"""
    
    # Get API key from environment or parameter
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY environment variable not set")
        print("Set it with: export OPENAI_API_KEY='your-key-here'")
        return
    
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
    print("DEED VALIDATOR - REAL LLM Integration Demo")
    print("=" * 70)
    print("\n1. RAW OCR INPUT:")
    print(RAW_OCR_TEXT)
    
    # Step 1: Parse with REAL LLM
    print("\n2. PARSING WITH OPENAI GPT-4...")
    try:
        deed_data = parse_deed_with_openai(RAW_OCR_TEXT, api_key)
        print("✓ LLM extracted structured data")
        print(f"  Doc: {deed_data.doc_number}")
        print(f"  County: {deed_data.county}")
        print(f"  Date Signed: {deed_data.date_signed}")
        print(f"  Date Recorded: {deed_data.date_recorded}")
        print(f"  Amount: ${deed_data.amount_numeric:,.2f}")
        print(f"  Amount (words): {deed_data.amount_words}")
    except ParseError as e:
        print(f"✗ PARSING FAILED: {e}")
        return
    except Exception as e:
        print(f"✗ UNEXPECTED ERROR: {e}")
        return
    
    # Step 2: Initialize validator
    print("\n3. INITIALIZING VALIDATOR...")
    validator = DeedValidator("counties.json")
    print("✓ Loaded county reference data")
    
    # Step 3: Enrich data
    print("\n4. ENRICHING DATA...")
    try:
        canonical_county, tax_rate = validator.match_county(deed_data.county)
        print(f"✓ Matched '{deed_data.county}' → '{canonical_county}' (tax rate: {tax_rate})")
    except CountyNotFoundError as e:
        print(f"✗ ENRICHMENT FAILED: {e}")
        return
    
    # Step 4: CRITICAL VALIDATIONS
    # This is where paranoid engineering happens - we don't trust the LLM
    print("\n5. RUNNING CRITICAL VALIDATIONS...")
    print("-" * 70)
    print("⚠️  KEY POINT: Even though GPT-4 parsed the data, we validate with CODE")
    print("-" * 70)
    
    validation_errors: List[str] = []
    
    # Validation 1: Date Logic
    print("\n[VALIDATION 1: Date Logic - CODE VALIDATION]")
    try:
        validator.validate_dates(deed_data.date_signed, deed_data.date_recorded)
        print("✓ Date logic is valid")
    except DateLogicError as e:
        print(f"✗ DATE LOGIC ERROR: {e}")
        validation_errors.append(f"Date Logic: {e}")
    
    # Validation 2: Money Verification
    print("\n[VALIDATION 2: Money Verification - CODE VALIDATION]")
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
        print("\n🔍 CRITICAL INSIGHT:")
        print("   GPT-4 successfully extracted the data, but CODE caught the errors!")
        print("   This is why we can't trust AI alone for financial validation.")
        print("\nErrors:")
        for i, error in enumerate(validation_errors, 1):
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
