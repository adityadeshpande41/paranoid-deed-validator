"""
Unit tests for deed validator

Run with: python -m pytest test_unit.py -v
Or simply: python test_unit.py
"""

import unittest
from deed_validator import (
    DeedValidator, 
    DateLogicError, 
    MoneyDiscrepancyError,
    CountyNotFoundError
)


class TestDateValidation(unittest.TestCase):
    """Test date logic validation"""
    
    def setUp(self):
        self.validator = DeedValidator("counties.json")
    
    def test_valid_dates(self):
        """Should pass when recorded date is after signed date"""
        # Should not raise
        self.validator.validate_dates("2024-01-15", "2024-01-16")
        self.validator.validate_dates("2024-01-15", "2024-01-15")  # Same day OK
    
    def test_invalid_dates(self):
        """Should fail when recorded date is before signed date"""
        with self.assertRaises(DateLogicError):
            self.validator.validate_dates("2024-01-15", "2024-01-10")
    
    def test_date_format(self):
        """Should handle date parsing correctly"""
        # Valid format
        self.validator.validate_dates("2024-01-15", "2024-01-16")
        
        # Invalid format should raise ValueError
        with self.assertRaises(ValueError):
            self.validator.validate_dates("01/15/2024", "01/16/2024")


class TestMoneyValidation(unittest.TestCase):
    """Test money verification"""
    
    def setUp(self):
        self.validator = DeedValidator("counties.json")
    
    def test_matching_amounts(self):
        """Should pass when numeric and written amounts match"""
        self.validator.validate_amount(
            1250000.00,
            "One Million Two Hundred Fifty Thousand Dollars"
        )
    
    def test_mismatched_amounts(self):
        """Should fail when amounts don't match"""
        with self.assertRaises(MoneyDiscrepancyError):
            self.validator.validate_amount(
                1250000.00,
                "One Million Two Hundred Thousand Dollars"  # $50k less
            )
    
    def test_words_to_number_conversion(self):
        """Test the words-to-number conversion logic"""
        test_cases = [
            ("One Million Two Hundred Fifty Thousand", 1250000),
            ("Five Hundred Thousand", 500000),
            ("One Million", 1000000),
            ("Fifty Thousand", 50000),
            ("One Hundred", 100),
        ]
        
        for words, expected in test_cases:
            result = self.validator._words_to_number(words)
            self.assertEqual(result, expected, f"Failed for: {words}")


class TestCountyMatching(unittest.TestCase):
    """Test fuzzy county name matching"""
    
    def setUp(self):
        self.validator = DeedValidator("counties.json")
    
    def test_exact_match(self):
        """Should match exact county names"""
        county, rate = self.validator.match_county("Santa Clara")
        self.assertEqual(county, "Santa Clara")
        self.assertEqual(rate, 0.012)
    
    def test_abbreviated_match(self):
        """Should match abbreviated names like 'S. Clara'"""
        county, rate = self.validator.match_county("S. Clara")
        self.assertEqual(county, "Santa Clara")
        self.assertEqual(rate, 0.012)
    
    def test_case_insensitive(self):
        """Should be case insensitive"""
        test_cases = ["santa clara", "SANTA CLARA", "Santa Clara"]
        for test_input in test_cases:
            county, rate = self.validator.match_county(test_input)
            self.assertEqual(county, "Santa Clara")
    
    def test_no_periods(self):
        """Should handle names with or without periods"""
        county1, _ = self.validator.match_county("S. Clara")
        county2, _ = self.validator.match_county("S Clara")
        self.assertEqual(county1, county2)
    
    def test_invalid_county(self):
        """Should raise error for unknown counties"""
        with self.assertRaises(CountyNotFoundError):
            self.validator.match_county("Los Angeles")
    
    def test_all_counties(self):
        """Should match all counties in reference data"""
        test_cases = [
            ("Santa Clara", 0.012),
            ("San Mateo", 0.011),
            ("Santa Cruz", 0.010),
        ]
        
        for county_name, expected_rate in test_cases:
            county, rate = self.validator.match_county(county_name)
            self.assertEqual(county, county_name)
            self.assertEqual(rate, expected_rate)


class TestClosingCosts(unittest.TestCase):
    """Test closing cost calculations"""
    
    def setUp(self):
        self.validator = DeedValidator("counties.json")
    
    def test_calculation(self):
        """Should calculate closing costs correctly"""
        costs = self.validator.calculate_closing_costs(1000000.00, 0.012)
        
        self.assertEqual(costs['purchase_amount'], 1000000.00)
        self.assertEqual(costs['county_tax'], 12000.00)
        self.assertEqual(costs['total'], 1012000.00)
    
    def test_different_rates(self):
        """Should work with different tax rates"""
        test_cases = [
            (1000000, 0.012, 12000),
            (1000000, 0.011, 11000),
            (1000000, 0.010, 10000),
        ]
        
        for amount, rate, expected_tax in test_cases:
            costs = self.validator.calculate_closing_costs(amount, rate)
            self.assertEqual(costs['county_tax'], expected_tax)


class TestIntegration(unittest.TestCase):
    """Integration tests for full workflow"""
    
    def setUp(self):
        self.validator = DeedValidator("counties.json")
    
    def test_full_validation_pass(self):
        """Test complete validation with valid data"""
        # County matching
        county, tax_rate = self.validator.match_county("S. Clara")
        self.assertEqual(county, "Santa Clara")
        
        # Date validation
        self.validator.validate_dates("2024-01-15", "2024-01-16")
        
        # Money validation
        self.validator.validate_amount(
            1250000.00,
            "One Million Two Hundred Fifty Thousand Dollars"
        )
        
        # Closing costs
        costs = self.validator.calculate_closing_costs(1250000.00, tax_rate)
        self.assertEqual(costs['county_tax'], 15000.00)
    
    def test_full_validation_fail_dates(self):
        """Test validation failure on dates"""
        county, tax_rate = self.validator.match_county("S. Clara")
        
        with self.assertRaises(DateLogicError):
            self.validator.validate_dates("2024-01-15", "2024-01-10")
    
    def test_full_validation_fail_money(self):
        """Test validation failure on money"""
        county, tax_rate = self.validator.match_county("S. Clara")
        self.validator.validate_dates("2024-01-15", "2024-01-16")
        
        with self.assertRaises(MoneyDiscrepancyError):
            self.validator.validate_amount(
                1250000.00,
                "One Million Two Hundred Thousand Dollars"
            )


def run_tests():
    """Run all tests"""
    unittest.main(verbosity=2)


if __name__ == "__main__":
    run_tests()
