-- Feature 3 (goals): optional daily nutrition goals for each user.
-- NULL means "no goal set". The settings page always sets calorie_goal when
-- saving goals; the macro goals are optional.
-- Run once, after 001_add_password_hash.sql.
USE select_from_meals;

ALTER TABLE users
    ADD COLUMN calorie_goal   INT          NULL,
    ADD COLUMN protein_goal_g DECIMAL(6,1) NULL,
    ADD COLUMN carbs_goal_g   DECIMAL(6,1) NULL,
    ADD COLUMN fat_goal_g     DECIMAL(6,1) NULL,
    ADD CONSTRAINT chk_users_calorie_goal   CHECK (calorie_goal > 0),
    ADD CONSTRAINT chk_users_protein_goal_g CHECK (protein_goal_g > 0),
    ADD CONSTRAINT chk_users_carbs_goal_g   CHECK (carbs_goal_g > 0),
    ADD CONSTRAINT chk_users_fat_goal_g     CHECK (fat_goal_g > 0);
