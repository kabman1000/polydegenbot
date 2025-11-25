from sqlalchemy import Table, Column, Integer, String, Numeric, DateTime, Boolean, MetaData
metadata = MetaData()

users = Table(
    'users', metadata,
    Column('id', Integer, primary_key=True),
    Column('telegram_id', Integer, unique=True),
    Column('wallet_address', String(42)),
    Column('is_public', Boolean, default=True),  # For public portfolios
)

bets = Table(
    'bets', metadata,
    Column('id', Integer, primary_key=True),
    Column('user_id', Integer),
    Column('market_id', String),
    Column('market_title', String),
    Column('side', String),
    Column('amount_token', String),
    Column('amount_token_value', Numeric),
    Column('amount_usdc', Numeric),
    Column('status', String),
    Column('share_id', String(36), unique=True),  # UUID for sharing
    Column('created_at', DateTime),
)
