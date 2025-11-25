import uuid
from typing import Dict, Any, Optional
from datetime import datetime

# In-memory storage for MVP (replace with DB later)
SHARED_BETS = {}

def create_share_id() -> str:
    """Generate a unique share ID for a bet."""
    return str(uuid.uuid4())[:8]  # Short UUID for easy sharing

def save_shared_bet(intent: Dict[str, Any], market: Dict[str, Any], user_id: int) -> str:
    """
    Save a bet to the shared bets store and return a share ID.
    """
    share_id = create_share_id()
    
    SHARED_BETS[share_id] = {
        "intent": intent,
        "market": market,
        "user_id": user_id,
        "created_at": datetime.now().isoformat(),
    }
    
    return share_id

def get_shared_bet(share_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve a shared bet by its share ID.
    """
    return SHARED_BETS.get(share_id)

def get_user_bets(user_id: int) -> list:
    """
    Get all bets shared by a specific user.
    """
    return [
        {"share_id": sid, **data}
        for sid, data in SHARED_BETS.items()
        if data["user_id"] == user_id
    ]

def get_leaderboard(limit: int = 10) -> list:
    """
    Get top traders by number of bets (stub for MVP).
    In production, this would rank by PnL, volume, accuracy, etc.
    """
    # Count bets per user
    user_bet_counts = {}
    for data in SHARED_BETS.values():
        user_id = data["user_id"]
        user_bet_counts[user_id] = user_bet_counts.get(user_id, 0) + 1
    
    # Sort by bet count
    leaderboard = sorted(
        user_bet_counts.items(),
        key=lambda x: x[1],
        reverse=True
    )[:limit]
    
    return [
        {"user_id": user_id, "bet_count": count}
        for user_id, count in leaderboard
    ]
