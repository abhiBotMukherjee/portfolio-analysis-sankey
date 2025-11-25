# Portfolio Analysis Sankey - AI Copilot Instructions

## Project Overview
This is a portfolio analysis tool that reads financial holdings from CSV and integrates with external APIs using JWT authentication. The main deliverable appears to be Sankey diagram visualization of portfolio composition.

## Architecture & Data Flow

### Core Components
- **`portfolio_analysis.py`**: Single-file entry point containing:
  - CSV data loading (`read_portfolio`)
  - JWT-authenticated API calls (`make_api_call`)
  - Placeholder main execution flow
  
- **`portfolio.csv`**: Input data file with columns: `symbol` (ticker), `amount` (holdings quantity)

### Key Patterns
1. **CSV → DataFrame → Analysis**: Portfolio data flows through pandas DataFrames
2. **JWT Authentication**: API calls use symmetric key signing with configurable expiry (default 1 hour)
3. **Stateless API Design**: Each `make_api_call` creates fresh token; no session management

## Developer Workflows

### Running Analysis
```bash
python portfolio_analysis.py
```

### Testing New Features
- Add test cases by expanding `main()` function initially
- Use `portfolio.csv` as test data fixture (currently has NOBL: 13400 shares)
- Verify pandas and JWT operations against sample data before API integration

### Dependencies
- `pandas`: DataFrame operations and CSV I/O
- `requests`: HTTP client for API calls
- `jwt` (PyJWT): Token generation with HS256 algorithm

## Code Conventions

### API Integration Pattern
When extending `make_api_call`:
- Preserve `payload` parameter structure (defaults to empty dict)
- Always set `exp` and `iat` timestamps; respect caller overrides via `setdefault`
- Use `Bearer {token}` header format
- Handle `response.raise_for_status()` for error cases

### CSV Data Assumptions
- Symbols are ticker strings (e.g., "NOBL" for dividend ETF)
- Amounts are numeric holdings quantities
- No type conversions currently applied; assume clean input

## Common Tasks

### Adding a New Portfolio Analysis Function
1. Accept `df: pd.DataFrame` parameter (output from `read_portfolio`)
2. Return pandas Series or aggregated dict for composition data
3. Example: `def calculate_allocation(df) -> dict: return df.groupby('symbol')['amount'].sum().to_dict()`

### Extending API Functionality
- Add optional parameters to `make_api_call` (e.g., `api_method='GET'`)
- Maintain JWT token generation logic unchanged
- Update caller sites (currently none; `make_api_call` is unused in main)

### Integrating Visualization
Sankey diagram generation likely needs:
- Source/target node mapping from portfolio allocation
- Flow values (share amounts or percentages)
- See `plotly` or `pyvis` for common Sankey libraries (not yet in dependencies)

## Current Limitations & TODOs
- `main()` is empty stub; no execution flow defined
- No error handling for missing/malformed CSV
- No logging; errors only surface via exceptions
- Sankey integration not yet implemented
- API integration unused (plumbing in place for future use)

## References
- Primary file: `portfolio_analysis.py` (complete implementation baseline)
- Data fixture: `portfolio.csv` (test data)
