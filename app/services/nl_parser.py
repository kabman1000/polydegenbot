import re
TOKEN_ALIASES = {
    'WETH': ['weth', 'eth'],
    'WMATIC': ['matic', 'wmatic', 'matic'],
    'WPEPE': ['pepe', 'wpepe'],
    'WDOGE': ['doge', 'wdoge'],
    'USDC': ['usdc', 'usd']
}
AMOUNT_RE = re.compile(r'(?P<amt>\d+(\.\d+)?)\s*(?P<token>[a-zA-Z]+)')

def normalize_token(tok):
    tok = tok.lower()
    for k, aliases in TOKEN_ALIASES.items():
        if tok == k.lower() or tok in aliases:
            return k
    return None

def parse_intent(text: str):
    text = text.strip()
    
    # Check for Parlay
    is_parlay = text.lower().startswith("parlay")
    
    m = AMOUNT_RE.search(text)
    if not m:
        return None
    amount = float(m.group('amt'))
    token = normalize_token(m.group('token'))
    
    # If Parlay, split by '+'
    if is_parlay:
        # Remove "Parlay 10 MATIC on " prefix roughly
        # Find where the market query starts
        try:
            query_part = text.split(' on ', 1)[1]
        except IndexError:
            return None
            
        legs = query_part.split('+')
        intents = []
        amount_per_leg = amount / len(legs)
        
        for leg in legs:
            leg = leg.strip()
            side = 'YES' if ' yes' in leg.lower() else 'NO' if ' no' in leg.lower() else 'YES' # Default to YES
            # Clean up leg text (remove yes/no for query)
            market_query = leg.replace(' Yes', '').replace(' No', '').replace(' yes', '').replace(' no', '').strip()
            
            intents.append({
                'amount': amount_per_leg,
                'token': token,
                'side': side,
                'market_query': market_query,
                'is_parlay': True
            })
        return intents
        
    # Standard Single Bet
    side = 'YES' if ' yes' in text.lower() or ' yes' in text.lower() else 'NO'
    market_query = text.split(' on ', 1)[1] if ' on ' in text.lower() else text
    return {'amount': amount, 'token': token, 'side': side, 'market_query': market_query, 'is_parlay': False}
