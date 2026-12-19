-- The game's ordinary respawn probability (amendment 013), a whole percentage that administrators
-- may enter from a source. NULL means unknown; existing bosses stay unknown and nothing else of
-- them changes. It is shown only and never takes part in scheduling or warnings.
ALTER TABLE bosses ADD COLUMN appearance_probability_percent INTEGER
    CHECK (appearance_probability_percent IS NULL
        OR appearance_probability_percent BETWEEN 0 AND 100);
