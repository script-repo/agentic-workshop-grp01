"""Mock LLM classifier for testing and development."""
import re
from typing import Dict, Any


def mock_classify_complaint(complaint_text: str) -> Dict[str, Any]:
    """
    Mock classifier that categorizes complaints based on keywords.
    Used when MOCK_LLM=1 is set.
    """
    # Convert to lowercase for matching
    text = complaint_text.lower()
    
    # Determine product based on keywords
    if any(keyword in text for keyword in ['chequing', 'checking', 'savings', 'debit', 'etransfer', 'e-transfer']):
        product = 'chequing_savings'
    elif any(keyword in text for keyword in ['credit card', 'creditcard', 'visa', 'mastercard']):
        product = 'credit_card'
    elif any(keyword in text for keyword in ['mortgage', 'heloc']):
        product = 'mortgage'
    elif any(keyword in text for keyword in ['loan', 'line of credit']):
        product = 'loan'
    elif any(keyword in text for keyword in ['investment', 'invest', 'portfolio', 'advisor']):
        product = 'investments'
    elif any(keyword in text for keyword in ['online', 'mobile', 'app', 'website', 'login']):
        product = 'digital_banking'
    else:
        product = 'other'
    
    # Determine issue type based on keywords
    if any(keyword in text for keyword in ['fee', 'charge', 'overdraft', 'interest']):
        issue_type = 'fees_charges'
    elif any(keyword in text for keyword in ['rude', 'slow', 'helpful', 'service']):
        issue_type = 'service_quality'
    elif any(keyword in text for keyword in ['transaction', 'missing', 'duplicate']):
        issue_type = 'transaction_error'
    elif any(keyword in text for keyword in ['fraud', 'unauthorized', 'did not make']):
        issue_type = 'fraud_unauthorized'
    elif any(keyword in text for keyword in ['access', 'login', 'down', 'outage']):
        issue_type = 'access_outage'
    elif any(keyword in text for keyword in ['terms', 'advice', 'unsuitable']):
        issue_type = 'disclosure_advice'
    else:
        issue_type = 'other'
    
    # Determine urgency based on keywords
    if any(keyword in text for keyword in ['missing money', 'fraud', 'vulnerable', 'regulator', 'lawyer', 'media']):
        urgency = 'high'
    elif any(keyword in text for keyword in ['dispute', 'money']):
        urgency = 'medium'
    else:
        urgency = 'low'
    
    # Determine flags based on keywords
    vulnerability = any(keyword in text for keyword in [
        'bereavement', 'illness', 'financial hardship', 'confusion', 'elderly', 'senior'])
    regulatory_risk = any(keyword in text for keyword in [
        'fcac', 'regulator', 'lawyer', 'media', 'complaints body'])
    systemic = any(keyword in text for keyword in [
        'everyone', 'again', 'third time', 'pattern'])
    
    # Simple reasons based on what we found
    reasons = f"Classified as {product}/{issue_type}/{urgency} based on keyword matching"
    
    # Key facts extraction (simplified)
    key_facts = []
    if 'overdraft' in text:
        key_facts.append('Overdraft fee mentioned')
    if 'credit card' in text:
        key_facts.append('Credit card issue')
    if 'mortgage' in text:
        key_facts.append('Mortgage related')
    
    return {
        "product": product,
        "issue_type": issue_type,
        "urgency": urgency,
        "flags": {
            "vulnerability": vulnerability,
            "regulatory_risk": regulatory_risk,
            "systemic": systemic
        },
        "reasons": reasons,
        "key_facts": key_facts
    }