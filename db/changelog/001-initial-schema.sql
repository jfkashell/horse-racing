--liquibase formatted sql

--changeset mpankov:001-owners
--comment: владельцы лошадей
CREATE TABLE IF NOT EXISTS owners (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    address TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT ''
);
--rollback DROP TABLE owners;

--changeset mpankov:001-horses
--comment: лошади, кличка уникальна
CREATE TABLE IF NOT EXISTS horses (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    sex TEXT NOT NULL,
    age INTEGER NOT NULL,
    owner_id INTEGER NOT NULL REFERENCES owners(id)
);
--rollback DROP TABLE horses;

--changeset mpankov:001-jockeys
--comment: жокеи, имя уникально, рейтинг 0-100
CREATE TABLE IF NOT EXISTS jockeys (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    age INTEGER NOT NULL,
    rating DOUBLE PRECISION NOT NULL DEFAULT 0,
    address TEXT NOT NULL DEFAULT ''
);
--rollback DROP TABLE jockeys;

--changeset mpankov:001-races
--comment: состязания
CREATE TABLE IF NOT EXISTS races (
    id SERIAL PRIMARY KEY,
    race_date DATE NOT NULL,
    start_time TIME NOT NULL,
    hippodrome TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT ''
);
--rollback DROP TABLE races;

--changeset mpankov:001-results
--comment: результаты заездов; лошадь, жокей и место уникальны в пределах состязания
CREATE TABLE IF NOT EXISTS results (
    race_id INTEGER NOT NULL REFERENCES races(id) ON DELETE CASCADE,
    horse_id INTEGER NOT NULL REFERENCES horses(id),
    jockey_id INTEGER NOT NULL REFERENCES jockeys(id),
    place INTEGER NOT NULL CHECK (place >= 1),
    run_time DOUBLE PRECISION NOT NULL CHECK (run_time > 0),
    PRIMARY KEY (race_id, horse_id),
    UNIQUE (race_id, jockey_id),
    UNIQUE (race_id, place)
);
--rollback DROP TABLE results;
