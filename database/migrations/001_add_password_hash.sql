-- Feature 2 (accounts): store a hashed password for each user.
-- Nullable so users created before accounts existed stay valid; they just
-- can't log in.
-- Run once, after schema.sql and views.sql.
USE select_from_meals;

ALTER TABLE users ADD COLUMN password_hash VARCHAR(255) NULL;
