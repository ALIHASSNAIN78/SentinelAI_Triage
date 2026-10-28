-- Append-only audit enforcement helpers
CREATE SCHEMA IF NOT EXISTS audit;

-- Prevent UPDATE/DELETE on audit_logs via trigger (created after table by app; reinforced here as policy note)
-- The application also uses a separate append-only table with revoked UPDATE/DELETE grants.
