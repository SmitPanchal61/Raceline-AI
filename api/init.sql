-- Create tables
CREATE TABLE IF NOT EXISTS drivers (
    id SERIAL PRIMARY KEY,
    driver_code VARCHAR(3) UNIQUE NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    nationality VARCHAR(50),
    date_of_birth DATE
);

CREATE TABLE IF NOT EXISTS teams (
    id SERIAL PRIMARY KEY,
    team_name VARCHAR(100) UNIQUE NOT NULL,
    constructor VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS races (
    id SERIAL PRIMARY KEY,
    grand_prix VARCHAR(100) NOT NULL,
    race_date DATE NOT NULL,
    circuit VARCHAR(100),
    season INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS results (
    id SERIAL PRIMARY KEY,
    driver_id INTEGER REFERENCES drivers(id) ON DELETE CASCADE,
    team_id INTEGER REFERENCES teams(id) ON DELETE CASCADE,
    race_id INTEGER REFERENCES races(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    points DECIMAL(5,2) NOT NULL DEFAULT 0,
    fastest_lap BOOLEAN DEFAULT FALSE,
    status VARCHAR(50) DEFAULT 'Finished'
);

-- Create indexes for performance
CREATE INDEX idx_results_driver ON results(driver_id);
CREATE INDEX idx_results_team ON results(team_id);
CREATE INDEX idx_results_race ON results(race_id);
CREATE INDEX idx_races_date ON races(race_date);

-- Seed Drivers
INSERT INTO drivers (driver_code, first_name, last_name, nationality, date_of_birth) VALUES
('VER', 'Max', 'Verstappen', 'Dutch', '1997-09-30'),
('HAM', 'Lewis', 'Hamilton', 'British', '1985-01-07'),
('LEC', 'Charles', 'Leclerc', 'Monégasque', '1997-10-16'),
('SAI', 'Carlos', 'Sainz', 'Spanish', '1994-09-01'),
('PER', 'Sergio', 'Pérez', 'Mexican', '1990-01-26'),
('RUS', 'George', 'Russell', 'British', '1998-02-15'),
('NOR', 'Lando', 'Norris', 'British', '1999-11-13'),
('ALO', 'Fernando', 'Alonso', 'Spanish', '1981-07-29'),
('PIA', 'Oscar', 'Piastri', 'Australian', '2001-04-06'),
('STR', 'Lance', 'Stroll', 'Canadian', '1998-10-29');

-- Seed Teams
INSERT INTO teams (team_name, constructor) VALUES
('Red Bull Racing', 'Red Bull'),
('Mercedes', 'Mercedes'),
('Ferrari', 'Ferrari'),
('McLaren', 'McLaren'),
('Aston Martin', 'Aston Martin');

-- Seed Races
INSERT INTO races (grand_prix, race_date, circuit, season) VALUES
('Bahrain Grand Prix', '2024-03-02', 'Bahrain International Circuit', 2024),
('Saudi Arabian Grand Prix', '2024-03-09', 'Jeddah Corniche Circuit', 2024),
('Australian Grand Prix', '2024-03-24', 'Albert Park Circuit', 2024),
('Japanese Grand Prix', '2024-04-07', 'Suzuka Circuit', 2024),
('Chinese Grand Prix', '2024-04-21', 'Shanghai International Circuit', 2024),
('Miami Grand Prix', '2024-05-05', 'Miami International Autodrome', 2024);

-- Seed Results (Bahrain GP)
INSERT INTO results (driver_id, team_id, race_id, position, points, fastest_lap) VALUES
(1, 1, 1, 1, 25, TRUE),  -- Verstappen P1
(5, 1, 1, 2, 18, FALSE), -- Perez P2
(3, 3, 1, 3, 15, FALSE), -- Leclerc P3
(4, 3, 1, 4, 12, FALSE), -- Sainz P4
(2, 2, 1, 5, 10, FALSE), -- Hamilton P5
(6, 2, 1, 6, 8, FALSE),  -- Russell P6
(7, 4, 1, 7, 6, FALSE),  -- Norris P7
(9, 4, 1, 8, 4, FALSE),  -- Piastri P8
(8, 5, 1, 9, 2, FALSE),  -- Alonso P9
(10, 5, 1, 10, 1, FALSE); -- Stroll P10

-- Seed Results (Saudi Arabian GP)
INSERT INTO results (driver_id, team_id, race_id, position, points, fastest_lap) VALUES
(1, 1, 2, 1, 26, TRUE),  -- Verstappen P1
(5, 1, 2, 2, 18, FALSE), -- Perez P2
(3, 3, 2, 3, 15, FALSE), -- Leclerc P3
(7, 4, 2, 4, 12, FALSE), -- Norris P4
(8, 5, 2, 5, 10, FALSE), -- Alonso P5
(6, 2, 2, 6, 8, FALSE),  -- Russell P6
(4, 3, 2, 7, 6, FALSE),  -- Sainz P7
(9, 4, 2, 8, 4, FALSE),  -- Piastri P8
(2, 2, 2, 9, 2, FALSE),  -- Hamilton P9
(10, 5, 2, 10, 1, FALSE); -- Stroll P10

-- Seed Results (Australian GP)
INSERT INTO results (driver_id, team_id, race_id, position, points, fastest_lap) VALUES
(4, 3, 3, 1, 25, FALSE), -- Sainz P1
(3, 3, 3, 2, 19, TRUE),  -- Leclerc P2
(7, 4, 3, 3, 15, FALSE), -- Norris P3
(9, 4, 3, 4, 12, FALSE), -- Piastri P4
(5, 1, 3, 5, 10, FALSE), -- Perez P5
(1, 1, 3, 6, 0, FALSE),  -- Verstappen DNF
(2, 2, 3, 11, 0, FALSE), -- Hamilton P11
(6, 2, 3, 7, 6, FALSE),  -- Russell P7
(8, 5, 3, 8, 4, FALSE),  -- Alonso P8
(10, 5, 3, 9, 2, FALSE); -- Stroll P9

-- Seed Results (Japanese GP)
INSERT INTO results (driver_id, team_id, race_id, position, points, fastest_lap) VALUES
(1, 1, 4, 1, 26, TRUE),  -- Verstappen P1
(5, 1, 4, 2, 18, FALSE), -- Perez P2
(4, 3, 4, 3, 15, FALSE), -- Sainz P3
(3, 3, 4, 4, 12, FALSE), -- Leclerc P4
(7, 4, 4, 5, 10, FALSE), -- Norris P5
(9, 4, 4, 6, 8, FALSE),  -- Piastri P6
(6, 2, 4, 7, 6, FALSE),  -- Russell P7
(2, 2, 4, 8, 4, FALSE),  -- Hamilton P8
(8, 5, 4, 9, 2, FALSE),  -- Alonso P9
(10, 5, 4, 10, 1, FALSE); -- Stroll P10

-- Seed Results (Chinese GP)
INSERT INTO results (driver_id, team_id, race_id, position, points, fastest_lap) VALUES
(1, 1, 5, 1, 25, FALSE), -- Verstappen P1
(7, 4, 5, 2, 19, TRUE),  -- Norris P2
(5, 1, 5, 3, 15, FALSE), -- Perez P3
(4, 3, 5, 4, 12, FALSE), -- Sainz P4
(2, 2, 5, 5, 10, FALSE), -- Hamilton P5
(8, 5, 5, 6, 8, FALSE),  -- Alonso P6
(6, 2, 5, 7, 6, FALSE),  -- Russell P7
(3, 3, 5, 8, 4, FALSE),  -- Leclerc P8
(9, 4, 5, 9, 2, FALSE),  -- Piastri P9
(10, 5, 5, 10, 1, FALSE); -- Stroll P10

-- Seed Results (Miami GP)
INSERT INTO results (driver_id, team_id, race_id, position, points, fastest_lap) VALUES
(7, 4, 6, 1, 26, TRUE),  -- Norris P1
(1, 1, 6, 2, 18, FALSE), -- Verstappen P2
(3, 3, 6, 3, 15, FALSE), -- Leclerc P3
(4, 3, 6, 4, 12, FALSE), -- Sainz P4
(5, 1, 6, 5, 10, FALSE), -- Perez P5
(8, 5, 6, 6, 8, FALSE),  -- Alonso P6
(2, 2, 6, 7, 6, FALSE),  -- Hamilton P7
(6, 2, 6, 8, 4, FALSE),  -- Russell P8
(9, 4, 6, 9, 2, FALSE),  -- Piastri P9
(10, 5, 6, 10, 1, FALSE); -- Stroll P10