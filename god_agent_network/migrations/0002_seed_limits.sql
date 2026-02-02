BEGIN;
INSERT INTO agent_limits(rank, active_cap, max_active_claims) VALUES
  ('R0', 0, 2),
  ('R1', 3, 2),
  ('R2', 9, 2),
  ('R3', 33, 2),
  ('R4', 99, 2),
  ('R5', 999999, 2)
ON CONFLICT (rank) DO UPDATE SET
  active_cap = EXCLUDED.active_cap,
  max_active_claims = EXCLUDED.max_active_claims;
COMMIT;
