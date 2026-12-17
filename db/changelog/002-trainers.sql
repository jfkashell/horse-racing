--liquibase formatted sql

--changeset mpankov:002-trainers
--comment: тренеры лошадей (изменение схемы для ЛР8)
CREATE TABLE IF NOT EXISTS trainers (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    experience_years INTEGER NOT NULL DEFAULT 0 CHECK (experience_years >= 0),
    phone TEXT NOT NULL DEFAULT ''
);
--rollback DROP TABLE trainers;
