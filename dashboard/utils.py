"""
utils.py — Generic utility functions for MHEALTH Dashboard
"""

# Placeholder per future utility functions
# Esempio: conversioni unità, formattazioni custom, validators, ecc.

def format_timestamp(ts):
    """Format timestamp for display."""
    return ts.strftime("%H:%M:%S") if hasattr(ts, 'strftime') else str(ts)


def safe_get(d, key, default=0):
    """Safely get value from dict/Series with default."""
    val = d.get(key, default)
    return val if val is not None else default
