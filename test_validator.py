"""
Test script to demonstrate validation behavior with different scenarios
"""

from deed_validator import DeedValidator, DeedData, DateLogicError, MoneyDiscrepancyError


def test_scenario_1_both_errors():
    """Original data - both date and money errors"""
    print("\n" + "="*70)
    print("SCENARIO 1: Original Data (Both Errors)")
    print("="*70)
    
    validator = DeedValidator("counties.json")
    
    deed = DeedData(
        doc_number="DEED-TRUST-0042",
        county="S. Clara",
        state="CA",
        date_signed="2024-01-15",
        date_recorded="2024-01-10",  # ERROR: Before signed
        grantor="T.E.S.L.A. Holdings LLC",
        grantee="John & Sarah Connor",
        amount_numeric=1250000.00,
        amount_words="One Million Two Hundred Thousand Dollars",  # ERROR: $50k less
        apn="992-001-XA",
        status="PRELIMINARY"
    )
    
    # Test county matching
    county, tax_rate = validator.match_county(deed.county)
    print(f"✓ County matched: '{deed.county}' → '{county}'")
    
    # Test date validation
    try:
        validator.validate_dates(deed.date_signed, deed.date_recorded)
        print("✓ Date validation passed")
    except DateLogicError as e:
        print(f"✗ Date validation FAILED: {str(e)[:80]}...")
    
    # Test money validation
    try:
        validator.validate_amount(deed.amount_numeric, deed.amount_words)
        print("✓ Money validation passed")
    except MoneyDiscrepancyError as e:
        print(f"✗ Money validation FAILED: {str(e)[:80]}...")


def test_scenario_2_date_fixed():
    """Date fixed, money error remains"""
    print("\n" + "="*70)
    print("SCENARIO 2: Date Fixed (Money Error Remains)")
    print("="*70)
    
    validator = DeedValidator("counties.json")
    
    deed = DeedData(
        doc_number="DEED-TRUST-0042",
        county="S. Clara",
        state="CA",
        date_signed="2024-01-15",
        date_recorded="2024-01-16",  # FIXED: After signed
        grantor="T.E.S.L.A. Holdings LLC",
        grantee="John & Sarah Connor",
        amount_numeric=1250000.00,
        amount_words="One Million Two Hundred Thousand Dollars",  # ERROR: Still $50k less
        apn="992-001-XA",
        status="PRELIMINARY"
    )
    
    # Test date validation
    try:
        validator.validate_dates(deed.date_signed, deed.date_recorded)
        print("✓ Date validation passed")
    except DateLogicError as e:
        print(f"✗ Date validation FAILED: {str(e)[:80]}...")
    
    # Test money validation
    try:
        validator.validate_amount(deed.amount_numeric, deed.amount_words)
        print("✓ Money validation passed")
    except MoneyDiscrepancyError as e:
        print(f"✗ Money validation FAILED: {str(e)[:80]}...")


def test_scenario_3_both_fixed():
    """Both errors fixed - validation passes"""
    print("\n" + "="*70)
    print("SCENARIO 3: Both Fixed (Validation Passes)")
    print("="*70)
    
    validator = DeedValidator("counties.json")
    
    deed = DeedData(
        doc_number="DEED-TRUST-0042",
        county="S. Clara",
        state="CA",
        date_signed="2024-01-15",
        date_recorded="2024-01-16",  # FIXED: After signed
        grantor="T.E.S.L.A. Holdings LLC",
        grantee="John & Sarah Connor",
        amount_numeric=1250000.00,
        amount_words="One Million Two Hundred Fifty Thousand Dollars",  # FIXED: Matches $1.25M
        apn="992-001-XA",
        status="PRELIMINARY"
    )
    
    county, tax_rate = validator.match_county(deed.county)
    print(f"✓ County matched: '{deed.county}' → '{county}'")
    
    # Test date validation
    try:
        validator.validate_dates(deed.date_signed, deed.date_recorded)
        print("✓ Date validation passed")
    except DateLogicError as e:
        print(f"✗ Date validation FAILED: {str(e)[:80]}...")
    
    # Test money validation
    try:
        validator.validate_amount(deed.amount_numeric, deed.amount_words)
        print("✓ Money validation passed")
    except MoneyDiscrepancyError as e:
        print(f"✗ Money validation FAILED: {str(e)[:80]}...")
    
    # Calculate closing costs
    costs = validator.calculate_closing_costs(deed.amount_numeric, tax_rate)
    print(f"\n✓ Closing costs calculated:")
    print(f"  Purchase: ${costs['purchase_amount']:,.2f}")
    print(f"  Tax ({tax_rate*100}%): ${costs['county_tax']:,.2f}")
    print(f"  Total: ${costs['total']:,.2f}")


def test_county_matching():
    """Test various county name formats"""
    print("\n" + "="*70)
    print("COUNTY MATCHING TESTS")
    print("="*70)
    
    validator = DeedValidator("counties.json")
    
    test_cases = [
        "S. Clara",
        "s clara",
        "Santa Clara",
        "SANTA CLARA",
        "S Clara",
        "San Mateo",
        "s mateo",
    ]
    
    for test_input in test_cases:
        try:
            county, tax_rate = validator.match_county(test_input)
            print(f"✓ '{test_input}' → '{county}' (tax: {tax_rate})")
        except Exception as e:
            print(f"✗ '{test_input}' → FAILED: {e}")


if __name__ == "__main__":
    test_scenario_1_both_errors()
    test_scenario_2_date_fixed()
    test_scenario_3_both_fixed()
    test_county_matching()
    
    print("\n" + "="*70)
    print("KEY TAKEAWAY: Validation is CODE-BASED, not AI-based")
    print("="*70)
