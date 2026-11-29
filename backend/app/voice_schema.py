"""Short-lived structured voice context and timestamps for approved aliases."""

VOICE_SCHEMA = """
CREATE TABLE IF NOT EXISTS voice_conversations (
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    session_hash TEXT NOT NULL,
    conversation_id TEXT NOT NULL,
    expires_at INTEGER NOT NULL,
    state_json TEXT NOT NULL,
    PRIMARY KEY (shop_id, session_hash, conversation_id)
) STRICT;
CREATE INDEX IF NOT EXISTS voice_expiration_idx ON voice_conversations(expires_at);
CREATE TABLE IF NOT EXISTS voice_alias_details (
    alias_id INTEGER PRIMARY KEY REFERENCES product_aliases(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL
) STRICT;
"""
