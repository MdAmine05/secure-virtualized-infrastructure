-- Run this inside PostgreSQL container:
-- docker exec -it postgres_db psql -U appuser -d appdb

CREATE TABLE IF NOT EXISTS events (
    id SERIAL PRIMARY KEY,
    event_type VARCHAR(50),
    source_ip VARCHAR(50),
    target_ip VARCHAR(50),
    message TEXT,
    severity VARCHAR(20),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id SERIAL PRIMARY KEY,
    event_type VARCHAR(50),
    count INTEGER,
    risk_level VARCHAR(20),
    last_seen TIMESTAMP,
    analyzed_at TIMESTAMP DEFAULT NOW()
);
