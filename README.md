# Deed Validator - Paranoid Engineering for Financial Documents

## Overview

This project demonstrates the critical principle of **paranoid engineering** in financial/legal systems: **Never trust AI output alone**. While LLMs are excellent at parsing messy data, they cannot be relied upon for validation in high-stakes scenarios like blockchain-recorded property deeds.

## The Problem

At Propy, a hallucinated number or missed validation could result in:
- Fraudulent transactions recorded on the blockchain
- Legal liability
- Financial losses
- Irreversible mistakes

## The Solution

A clear separation of concerns:
1. **AI-Assisted Parsing**: Use LLMs to extract structured data from messy OCR text
2. **Code-Based Validation**: Use explicit, testable logic to catch errors the AI might miss

## Architecture

```
┌─────────────────┐
│   Messy OCR     │
│   Input Text    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  LLM Parsing    │  ← AI helps here (not trusted)
│  (Simulated)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Structured Data │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Data Enrichment│  ← Fuzzy matching with code
│  (County Match) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   VALIDATION    │  ← Paranoid code validation
│   - Date Logic  │     (NEVER trust AI here)
│   - Money Check │
└────────┬────────┘
         │
         ▼
    Accept/Reject
```

## Key Engineering Decisions

### 1. Date Validation (Code-Based)

**Why not trust AI?** An LLM might not catch that a document was "recorded before signed" because it focuses on extraction, not logical validation.

**Our approach:**
```python
def validate_dates(self, date_signed: str, date_recorded: str) -> None:
    signed = datetime.strptime(date_signed, "%Y-%m-%d")
    recorded = datetime.strptime(date_recorded, "%Y-%m-%d")
    
    if recorded < signed:
        raise DateLogicError("Document recorded before signed - impossible!")
```

This is **explicit code logic** that will catch the error 100% of the time.

### 2. Money Verification (Code-Based)

**Why not trust AI?** The LLM might extract both values but not notice the $50k discrepancy between numeric and written amounts.

**Our approach:**
```python
def validate_amount(self, numeric: float, words: str) -> None:
    words_as_number = self._words_to_number(words)  # Explicit conversion
    
    if abs(numeric - words_as_number) > 0.01:
        raise MoneyDiscrepancyError(f"Discrepancy: ${abs(numeric - words_as_number):,.2f}")
```

We implement `_words_to_number()` with explicit parsing logic, not AI inference.

### 3. County Matching (Hybrid Approach)

**The challenge:** OCR gives us "S. Clara" but our database has "Santa Clara".

**Our approach:**
```python
def match_county(self, fuzzy_county: str) -> Tuple[str, float]:
    # 1. Try exact match
    # 2. Try substring match (handles abbreviations)
    # 3. Try word-by-word match
    # 4. Raise error if no match
```

This uses **deterministic fuzzy matching** with fallback logic, not AI guessing.

## Running the Demo

### Prerequisites
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install openai
```

### Option 1: Demo with Regex Parser (No API Key Needed)
```bash
python deed_validator.py
```

### Option 2: Real LLM Integration (Requires OpenAI API Key)
```bash
export OPENAI_API_KEY='your-key-here'
python deed_validator_llm.py
```

**✅ TESTED WITH REAL GPT-4**: This project has been tested with actual OpenAI GPT-4 API calls. The LLM successfully extracts the data, but our code validation catches both critical errors.

### Expected Output

The script will:
1. Show the raw OCR input
2. Parse it with LLM (regex fallback or real GPT-4)
3. Match "S. Clara" → "Santa Clara"
4. **FAIL on date validation** (recorded before signed) ← CODE catches this
5. **FAIL on money validation** ($1.25M vs $1.2M) ← CODE catches this

Both failures are caught by **code**, not AI.

## Testing the Validations

### Test 1: Fix the Date Error

Edit line 234 in `deed_validator.py`:
```python
date_recorded="2024-01-16",  # After signed date
```

Run again - date validation will pass, but money validation will still fail.

### Test 2: Fix the Money Error

Edit line 237:
```python
amount_words="One Million Two Hundred Fifty Thousand Dollars",  # Matches $1.25M
```

Run again - both validations will pass!

## Real LLM Integration

This project includes **two implementations**:

1. **deed_validator.py** - Uses regex parser (no API key needed, good for demo)
2. **deed_validator_llm.py** - Uses real OpenAI GPT-4 API (production-ready)

Both implementations use the **same validation logic** - proving that regardless of how data is extracted, code validation is essential.

### Tested with Real GPT-4

The `deed_validator_llm.py` file has been tested with actual OpenAI API calls:
- GPT-4 successfully extracts all fields from messy OCR text
- GPT-4 does NOT catch the date logic error
- GPT-4 does NOT catch the money discrepancy
- Our code validation catches both errors

This proves the core principle: **AI for parsing, code for validation**.

## Production Considerations

### 1. Additional Validations

In production, add:
- APN format validation
- State code verification
- Grantor/Grantee name validation
- Status field validation
- Digital signature verification

### 2. Audit Trail

Log all validations:
```python
{
    "timestamp": "2024-01-15T10:30:00Z",
    "deed_id": "DEED-TRUST-0042",
    "validation_results": {
        "date_logic": "PASS",
        "money_verification": "FAIL",
        "reason": "Discrepancy of $50,000"
    },
    "action": "REJECTED"
}
```

### 3. Multi-Stage Validation

```python
# Stage 1: Automated validation (this script)
# Stage 2: Human review (if automated fails)
# Stage 3: Blockchain recording (only after both pass)
```

## Why This Approach Works

| Aspect | AI Role | Code Role |
|--------|---------|-----------|
| **Parsing messy text** | ✓ Excellent | ✗ Brittle |
| **Fuzzy matching** | ✓ Good | ✓ Deterministic |
| **Date logic** | ✗ Unreliable | ✓ Perfect |
| **Math verification** | ✗ Can hallucinate | ✓ Perfect |
| **Audit trail** | ✗ Not transparent | ✓ Traceable |

## File Structure

```
.
├── deed_validator.py    # Main script with validation logic
├── counties.json        # Reference data for tax rates
└── README.md           # This file
```

## Key Takeaways

1. **AI is a tool, not a solution**: Use it for what it's good at (parsing), not for what it's bad at (validation)
2. **Explicit is better than implicit**: Date and money checks are explicit code, not AI inference
3. **Fail loudly**: Raise specific exceptions (`DateLogicError`, `MoneyDiscrepancyError`) rather than silently picking one value
4. **Testable logic**: Every validation can be unit tested with known inputs/outputs
5. **Separation of concerns**: Parsing ≠ Validation ≠ Enrichment

## Setting Up GitHub Repository

To push this to GitHub:

```bash
# Initialize git repository
git init

# Add all files
git add .

# Commit
git commit -m "Initial commit: Deed validator with paranoid engineering"

# Create a new repository on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/deed-validator.git
git branch -M main
git push -u origin main
```

## Running Tests

```bash
# Run unit tests
python3 test_unit.py

# Run scenario tests
python3 test_validator.py

# Run main demo
python3 deed_validator.py
```

## License

MIT
