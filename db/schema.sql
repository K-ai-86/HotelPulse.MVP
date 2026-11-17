-- =========================================================
-- HOTELPULSE MVP — SCHEMA
-- Compatível com PostgreSQL. Para SQLite (dev/testes),
-- database.py já adapta os tipos automaticamente via SQLAlchemy.
-- =========================================================

CREATE TABLE IF NOT EXISTS hotels (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(255) NOT NULL,
    city            VARCHAR(255) NOT NULL,
    total_rooms     INTEGER NOT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Dados diários do próprio hotel (vindos de PMS, planilha ou input manual)
CREATE TABLE IF NOT EXISTS hotel_daily_data (
    id                      SERIAL PRIMARY KEY,
    hotel_id                INTEGER NOT NULL REFERENCES hotels(id),
    date                    DATE NOT NULL,
    rooms_sold              INTEGER NOT NULL,       -- quantidade de apartamentos vendidos
    beds_sold               INTEGER,                -- quantidade de leitos (opcional, nem todo hotel usa)
    adr                     NUMERIC(10,2) NOT NULL,
    total_revenue           NUMERIC(10,2),           -- valor total do dia, direto do PMS
    rooms_available         INTEGER NOT NULL,
    UNIQUE(hotel_id, date)
);

-- Concorrentes cadastrados para cada hotel
CREATE TABLE IF NOT EXISTS competitors (
    id              SERIAL PRIMARY KEY,
    hotel_id        INTEGER NOT NULL REFERENCES hotels(id),
    name            VARCHAR(255) NOT NULL
);

-- Tarifas coletadas dos concorrentes (scraping, importação manual, etc.)
CREATE TABLE IF NOT EXISTS competitor_rates (
    id              SERIAL PRIMARY KEY,
    competitor_id   INTEGER NOT NULL REFERENCES competitors(id),
    date            DATE NOT NULL,
    rate            NUMERIC(10,2) NOT NULL,
    UNIQUE(competitor_id, date)
);

-- Eventos/feriados que impactam demanda (cadastro manual no MVP)
CREATE TABLE IF NOT EXISTS demand_events (
    id              SERIAL PRIMARY KEY,
    city            VARCHAR(255) NOT NULL,
    date            DATE NOT NULL,
    name            VARCHAR(255) NOT NULL,
    demand_impact   VARCHAR(20) NOT NULL  -- 'baixo' | 'medio' | 'alto'
);

-- Saída do motor de revenue: recomendações geradas
CREATE TABLE IF NOT EXISTS recommendations (
    id                      SERIAL PRIMARY KEY,
    hotel_id                INTEGER NOT NULL REFERENCES hotels(id),
    date                    DATE NOT NULL,
    current_rate            NUMERIC(10,2) NOT NULL,
    market_min              NUMERIC(10,2),
    market_max              NUMERIC(10,2),
    occupancy_pct           NUMERIC(5,2) NOT NULL,
    demand_level            VARCHAR(20) NOT NULL,   -- 'baixa' | 'media' | 'alta'
    action                  VARCHAR(20) NOT NULL,   -- 'aumentar' | 'manter' | 'promover'
    suggested_rate_min      NUMERIC(10,2),
    suggested_rate_max      NUMERIC(10,2),
    message                 TEXT NOT NULL,
    status                  VARCHAR(20) DEFAULT 'pendente', -- 'pendente' | 'aceita' | 'ignorada'
    created_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(hotel_id, date)
);

-- Reservas de grupo (bloqueio de quartos para eventos/congressos)
CREATE TABLE IF NOT EXISTS group_bookings (
    id                  SERIAL PRIMARY KEY,
    hotel_id            INTEGER NOT NULL REFERENCES hotels(id),
    group_name          VARCHAR(255) NOT NULL,
    start_date          DATE NOT NULL,
    end_date            DATE NOT NULL,
    rooms_blocked       INTEGER NOT NULL,
    negotiated_rate     NUMERIC(10,2),
    status              VARCHAR(20) DEFAULT 'confirmado', -- 'confirmado' | 'tentativo' | 'cancelado'
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Usuarios do sistema (admin e usuarios de hotel)
CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    username        VARCHAR(255) NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    salt            TEXT NOT NULL,
    role            VARCHAR(20) NOT NULL DEFAULT 'hotel',
    hotel_id        INTEGER REFERENCES hotels(id),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS system_logs (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    level VARCHAR(20) NOT NULL,      -- 'ERROR', 'CRITICAL', 'WARNING'
    module VARCHAR(100) NOT NULL,     -- ex: 'dashboard.cadastro', 'revenue_engine'
    message TEXT NOT NULL,           -- Mensagem resumida do erro
    traceback TEXT,                  -- Stack trace completo do Python
    user_id INT REFERENCES users(id) -- Opcional: ID do usuário logado no momento
);