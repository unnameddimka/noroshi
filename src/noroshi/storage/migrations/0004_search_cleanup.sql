-- Direct search (amendment 010). A cleanup record can now also be the bot's own search reply or
-- the requester's query, which is checked again right before it is deleted. Nothing references
-- this table, so it is rebuilt with enforcement on; existing records become 'feedback'.
CREATE TABLE feedback_cleanup_new (
    message_id INTEGER PRIMARY KEY,
    guild_id INTEGER NOT NULL REFERENCES guild_settings (guild_id),
    channel_id INTEGER NOT NULL,
    delete_at INTEGER NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    next_attempt_at INTEGER NOT NULL,
    last_error TEXT,
    kind TEXT NOT NULL DEFAULT 'feedback'
        CHECK (kind IN ('feedback', 'search_reply', 'search_query')),
    -- Only for a query: its author, its edit time in milliseconds when it was selected (NULL if
    -- never edited) and the panel generation it was posted under.
    author_id INTEGER,
    edited_at INTEGER,
    generation INTEGER,
    CHECK ((author_id IS NOT NULL) = (kind = 'search_query')),
    CHECK ((generation IS NOT NULL) = (kind = 'search_query')),
    CHECK (edited_at IS NULL OR kind = 'search_query')
) STRICT;

INSERT INTO feedback_cleanup_new (message_id, guild_id, channel_id, delete_at, attempts,
    next_attempt_at, last_error)
SELECT message_id, guild_id, channel_id, delete_at, attempts, next_attempt_at, last_error
FROM feedback_cleanup;

DROP TABLE feedback_cleanup;
ALTER TABLE feedback_cleanup_new RENAME TO feedback_cleanup;

CREATE INDEX feedback_cleanup_next ON feedback_cleanup (next_attempt_at);
