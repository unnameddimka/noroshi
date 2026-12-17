-- The bot's own success messages in the panel channel. A row exists until the message is gone.
CREATE TABLE feedback_cleanup (
    message_id INTEGER PRIMARY KEY,
    guild_id INTEGER NOT NULL REFERENCES guild_settings (guild_id),
    channel_id INTEGER NOT NULL,
    delete_at INTEGER NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    next_attempt_at INTEGER NOT NULL,
    last_error TEXT
) STRICT;

INSERT INTO feedback_cleanup (message_id, guild_id, channel_id, delete_at, next_attempt_at)
SELECT m.message_id,
    (SELECT g.guild_id FROM guild_settings g
     ORDER BY g.dashboard_channel_id IS m.channel_id DESC, g.updated_at DESC LIMIT 1),
    m.channel_id, m.delete_at, m.delete_at
FROM message_cleanup m;

DROP TABLE message_cleanup;

CREATE INDEX feedback_cleanup_next ON feedback_cleanup (next_attempt_at);
