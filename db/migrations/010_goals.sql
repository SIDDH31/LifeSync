-- A reviewed goal owns its roadmap. Tasks retain their existing event history.
SET LOCAL ROLE ls_owner;
SET LOCAL search_path = lifesync, pg_catalog;

CREATE TABLE goals (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    title text NOT NULL CHECK (length(btrim(title)) BETWEEN 1 AND 120),
    starting_point text NOT NULL CHECK (length(starting_point) <= 300),
    deadline date NOT NULL,
    weekly_minutes integer NOT NULL CHECK (weekly_minutes BETWEEN 5 AND 10080),
    source text NOT NULL CHECK (source IN ('rules','local_ai','custom')),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (user_id,id)
);
CREATE TABLE goal_steps (
    user_id uuid NOT NULL DEFAULT subject(),
    goal_id uuid NOT NULL,
    position integer NOT NULL CHECK (position BETWEEN 1 AND 12),
    task_id uuid,
    criterion text NOT NULL CHECK (length(btrim(criterion)) BETWEEN 1 AND 240),
    PRIMARY KEY (user_id,goal_id,position),
    UNIQUE (user_id,task_id),
    FOREIGN KEY (user_id,goal_id) REFERENCES goals ON DELETE CASCADE,
    -- Deleting a task must not turn a partially finished goal into a success.
    FOREIGN KEY (user_id,task_id) REFERENCES tasks ON DELETE SET NULL (task_id)
);
ALTER TABLE goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE goals FORCE ROW LEVEL SECURITY;
CREATE POLICY own ON goals USING (user_id=subject()) WITH CHECK (user_id=subject());
ALTER TABLE goal_steps ENABLE ROW LEVEL SECURITY;
ALTER TABLE goal_steps FORCE ROW LEVEL SECURITY;
CREATE POLICY own ON goal_steps USING (user_id=subject()) WITH CHECK (user_id=subject());
GRANT SELECT, DELETE, INSERT(title,starting_point,deadline,weekly_minutes,source)
    ON goals TO ls_api;
GRANT SELECT, INSERT(goal_id,position,task_id,criterion) ON goal_steps TO ls_api;

ALTER FUNCTION export_account() RENAME TO export_before_goals;
REVOKE EXECUTE ON FUNCTION export_before_goals() FROM ls_privacy;
CREATE FUNCTION export_account() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog,lifesync,pg_temp AS $$
DECLARE result jsonb;
BEGIN
    result := export_before_goals();
    RETURN result || jsonb_build_object(
        'goals',coalesce((SELECT jsonb_agg(g) FROM goals g WHERE user_id=subject()),'[]'),
        'goal_steps',coalesce((SELECT jsonb_agg(s ORDER BY goal_id,position)
            FROM goal_steps s WHERE user_id=subject()),'[]'));
END $$;
REVOKE EXECUTE ON FUNCTION export_account() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION export_account() TO ls_privacy;
