-- All instants are UTC epoch seconds. Discord IDs are 64-bit integers.

CREATE TABLE guild_settings (
    guild_id INTEGER PRIMARY KEY,
    server_label TEXT NOT NULL,
    notification_channel_id INTEGER,
    notification_role_id INTEGER,
    dashboard_channel_id INTEGER,
    dashboard_message_id INTEGER,
    dashboard_generation INTEGER NOT NULL DEFAULT 0,
    updated_at INTEGER NOT NULL
) STRICT;

CREATE TABLE bosses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL REFERENCES guild_settings (guild_id),
    name TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    respawn_seconds INTEGER NOT NULL CHECK (respawn_seconds > 0),
    delay_override_seconds INTEGER CHECK (delay_override_seconds > 0),
    current_cycle_id INTEGER REFERENCES cycles (id),
    last_defeat_at INTEGER,
    suspended INTEGER NOT NULL DEFAULT 0 CHECK (suspended IN (0, 1)),
    -- Incremented by every change, including automatic advancement.
    revision INTEGER NOT NULL DEFAULT 1,
    -- Incremented only by human changes, so that automatic-only advancement is distinguishable.
    human_revision INTEGER NOT NULL DEFAULT 1,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    deleted_at INTEGER
) STRICT;

-- The name of a removed boss can be used again.
CREATE UNIQUE INDEX bosses_active_name ON bosses (guild_id, normalized_name) WHERE deleted_at IS NULL;
CREATE INDEX bosses_current_cycle ON bosses (current_cycle_id);

-- One row per occurrence that was current, plus the latest occurrence skipped by a catch-up.
-- The row ID is the stable reference to that occurrence.
CREATE TABLE cycles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    boss_id INTEGER NOT NULL REFERENCES bosses (id),
    expected_at INTEGER NOT NULL,
    source TEXT NOT NULL
        CHECK (source IN ('initial', 'reported_defeat', 'manual_estimate', 'assumed_defeat')),
    probable INTEGER NOT NULL CHECK (probable IN (0, 1)),
    delay_seconds INTEGER NOT NULL CHECK (delay_seconds > 0),
    reported_defeat_at INTEGER,
    assumed_defeat_at INTEGER,
    -- The automatically advanced occurrence that this provisional estimate is based on.
    basis_cycle_id INTEGER REFERENCES cycles (id) ON DELETE SET NULL,
    basis_expected_at INTEGER,
    non_appearance_at INTEGER,
    non_appearance_actor_id INTEGER,
    created_at INTEGER NOT NULL,
    superseded_at INTEGER,
    superseded_reason TEXT,
    superseded_by INTEGER REFERENCES cycles (id) ON DELETE SET NULL,
    CHECK (probable = (source = 'assumed_defeat')),
    CHECK ((reported_defeat_at IS NOT NULL) = (source = 'reported_defeat')),
    CHECK ((assumed_defeat_at IS NOT NULL) = (source = 'assumed_defeat'))
) STRICT;

CREATE INDEX cycles_boss ON cycles (boss_id);
CREATE INDEX cycles_superseded ON cycles (superseded_at) WHERE superseded_at IS NOT NULL;
CREATE INDEX cycles_basis ON cycles (basis_cycle_id) WHERE basis_cycle_id IS NOT NULL;
CREATE INDEX cycles_superseded_by ON cycles (superseded_by) WHERE superseded_by IS NOT NULL;

CREATE TABLE notification_delivery (
    cycle_id INTEGER PRIMARY KEY REFERENCES cycles (id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK (status IN ('pending', 'sent', 'expired', 'superseded')),
    attempts INTEGER NOT NULL DEFAULT 0,
    next_retry_at INTEGER,
    last_error TEXT,
    message_id INTEGER,
    sent_at INTEGER,
    updated_at INTEGER NOT NULL
) STRICT;

CREATE TABLE action_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    -- NULL for the system actor (automatic advancement, configuration).
    actor_id INTEGER,
    operation TEXT NOT NULL,
    boss_id INTEGER,
    cycle_id INTEGER,
    before_json TEXT,
    after_json TEXT,
    interaction_id INTEGER,
    created_at INTEGER NOT NULL
) STRICT;

CREATE INDEX action_audit_created ON action_audit (created_at);

CREATE TABLE processed_interactions (
    interaction_id INTEGER PRIMARY KEY,
    outcome TEXT NOT NULL,
    created_at INTEGER NOT NULL
) STRICT;

CREATE INDEX processed_interactions_created ON processed_interactions (created_at);

-- The bot's own success messages in the panel channel, removed after a short time.
CREATE TABLE message_cleanup (
    message_id INTEGER PRIMARY KEY,
    channel_id INTEGER NOT NULL,
    delete_at INTEGER NOT NULL
) STRICT;
