-- noroshi: foreign_keys=off
-- Maintenance reset (amendment 008). The cycles table is rebuilt because an unresolved timer has
-- no estimate and a new source. Foreign key enforcement is off for this migration only, so that
-- dropping the old table neither cascades into warning records nor trips the references from
-- bosses; the runner checks every foreign key before it commits. IDs are copied unchanged.

-- Applied resets. The latest anchor of a guild is the largest one: older anchors are refused.
CREATE TABLE maintenance_resets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL REFERENCES guild_settings (guild_id),
    maintenance_end INTEGER NOT NULL,
    actor_id INTEGER NOT NULL,
    interaction_id INTEGER NOT NULL,
    applied_at INTEGER NOT NULL,
    -- Affected and skipped boss IDs by category; kept when audit history is pruned.
    summary_json TEXT NOT NULL,
    UNIQUE (guild_id, maintenance_end)
) STRICT;

-- NULL initial delay means unknown; zero is a known delay. Existing bosses are included.
ALTER TABLE bosses ADD COLUMN initial_delay_seconds INTEGER
    CHECK (initial_delay_seconds IS NULL OR initial_delay_seconds >= 0);
ALTER TABLE bosses ADD COLUMN maintenance_included INTEGER NOT NULL DEFAULT 1
    CHECK (maintenance_included IN (0, 1));
-- The maintenance end of the latest reset applied to this boss; earlier defeats are refused.
ALTER TABLE bosses ADD COLUMN maintenance_anchor INTEGER;

CREATE TABLE cycles_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    boss_id INTEGER NOT NULL REFERENCES bosses (id),
    -- NULL only for a maintenance initialization without a known initial delay (UNRESOLVED).
    expected_at INTEGER,
    source TEXT NOT NULL CHECK (source IN
        ('initial', 'reported_defeat', 'manual_estimate', 'assumed_defeat', 'maintenance_reset')),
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
    reset_id INTEGER REFERENCES maintenance_resets (id),
    CHECK (probable = (source = 'assumed_defeat')),
    CHECK ((reported_defeat_at IS NOT NULL) = (source = 'reported_defeat')),
    CHECK ((assumed_defeat_at IS NOT NULL) = (source = 'assumed_defeat')),
    CHECK (expected_at IS NOT NULL OR source = 'maintenance_reset'),
    CHECK ((reset_id IS NOT NULL) = (source = 'maintenance_reset'))
) STRICT;

INSERT INTO cycles_new (id, boss_id, expected_at, source, probable, delay_seconds,
    reported_defeat_at, assumed_defeat_at, basis_cycle_id, basis_expected_at, non_appearance_at,
    non_appearance_actor_id, created_at, superseded_at, superseded_reason, superseded_by)
SELECT id, boss_id, expected_at, source, probable, delay_seconds, reported_defeat_at,
    assumed_defeat_at, basis_cycle_id, basis_expected_at, non_appearance_at,
    non_appearance_actor_id, created_at, superseded_at, superseded_reason, superseded_by
FROM cycles;

-- Keep the ID sequence, so that an ID of a pruned cycle is never handed out again.
DELETE FROM sqlite_sequence WHERE name = 'cycles_new';
INSERT INTO sqlite_sequence (name, seq) SELECT 'cycles_new', seq FROM sqlite_sequence
WHERE name = 'cycles';

DROP TABLE cycles;
ALTER TABLE cycles_new RENAME TO cycles;

CREATE INDEX cycles_boss ON cycles (boss_id);
CREATE INDEX cycles_superseded ON cycles (superseded_at) WHERE superseded_at IS NOT NULL;
CREATE INDEX cycles_basis ON cycles (basis_cycle_id) WHERE basis_cycle_id IS NOT NULL;
CREATE INDEX cycles_superseded_by ON cycles (superseded_by) WHERE superseded_by IS NOT NULL;
CREATE INDEX cycles_reset ON cycles (reset_id) WHERE reset_id IS NOT NULL;
