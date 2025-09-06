-- ClickHouse initialization script for SOCs Agent platform

-- Create database if not exists
CREATE DATABASE IF NOT EXISTS socs_analytics;

-- Use the database
USE socs_analytics;

-- Create security_events table
CREATE TABLE IF NOT EXISTS security_events (
    id String,
    timestamp DateTime,
    source String,
    event_type String,
    severity String,
    title String,
    description String,
    hostname String,
    ip_address String,
    user_id String,
    tags String,  -- JSON string
    raw_data String,  -- JSON string
    tenant_id String,
    processed_at DateTime DEFAULT now()
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (tenant_id, timestamp, id)
SETTINGS index_granularity = 8192;

-- Create events_by_severity materialized view
CREATE MATERIALIZED VIEW IF NOT EXISTS events_by_severity
ENGINE = SummingMergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (tenant_id, severity, toDate(timestamp))
AS SELECT
    tenant_id,
    severity,
    toDate(timestamp) as date,
    count() as event_count
FROM security_events
GROUP BY tenant_id, severity, toDate(timestamp);

-- Create events_by_type materialized view
CREATE MATERIALIZED VIEW IF NOT EXISTS events_by_type
ENGINE = SummingMergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (tenant_id, event_type, toDate(timestamp))
AS SELECT
    tenant_id,
    event_type,
    toDate(timestamp) as date,
    count() as event_count
FROM security_events
GROUP BY tenant_id, event_type, toDate(timestamp);

-- Create hourly_events materialized view
CREATE MATERIALIZED VIEW IF NOT EXISTS hourly_events
ENGINE = SummingMergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (tenant_id, toStartOfHour(timestamp))
AS SELECT
    tenant_id,
    toStartOfHour(timestamp) as hour,
    count() as event_count
FROM security_events
GROUP BY tenant_id, toStartOfHour(timestamp);

-- Create cases table
CREATE TABLE IF NOT EXISTS cases (
    id String,
    title String,
    description String,
    status String,
    severity String,
    assigned_to String,
    created_at DateTime,
    updated_at DateTime,
    resolved_at Nullable(DateTime),
    notes String,  -- JSON string
    actions_taken String,  -- JSON string
    tenant_id String
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(created_at)
ORDER BY (tenant_id, created_at, id)
SETTINGS index_granularity = 8192;

-- Create actions table
CREATE TABLE IF NOT EXISTS actions (
    id String,
    case_id String,
    action_type String,
    parameters String,  -- JSON string
    status String,
    created_at DateTime,
    executed_at Nullable(DateTime),
    result String,  -- JSON string
    error_message Nullable(String),
    approved_by Nullable(String)
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(created_at)
ORDER BY (case_id, created_at, id)
SETTINGS index_granularity = 8192;

-- Create audit_logs table
CREATE TABLE IF NOT EXISTS audit_logs (
    id String,
    user_id Nullable(String),
    action String,
    resource_type String,
    resource_id String,
    details String,  -- JSON string
    ip_address Nullable(String),
    user_agent Nullable(String),
    timestamp DateTime,
    tenant_id String
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (tenant_id, timestamp, id)
SETTINGS index_granularity = 8192;

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_events_hostname ON security_events (hostname) TYPE bloom_filter GRANULARITY 1;
CREATE INDEX IF NOT EXISTS idx_events_ip ON security_events (ip_address) TYPE bloom_filter GRANULARITY 1;
CREATE INDEX IF NOT EXISTS idx_events_user ON security_events (user_id) TYPE bloom_filter GRANULARITY 1;

-- Insert some sample data for testing
INSERT INTO security_events VALUES
('event-001', now() - INTERVAL 1 HOUR, 'crowdstrike', 'malware', 'high', 'Malware Detected', 'Suspicious executable detected on workstation', 'workstation-01', '192.168.1.100', 'user1', '["malware", "workstation"]', '{"file_path": "/tmp/suspicious.exe", "hash": "abc123"}', 'default-tenant', now()),
('event-002', now() - INTERVAL 30 MINUTE, 'siem', 'intrusion', 'critical', 'Unauthorized Access Attempt', 'Multiple failed login attempts detected', 'server-01', '10.0.0.50', 'admin', '["intrusion", "brute-force"]', '{"attempts": 15, "source_ip": "203.0.113.1"}', 'default-tenant', now()),
('event-003', now() - INTERVAL 15 MINUTE, 'edr', 'suspicious_activity', 'medium', 'Unusual Network Activity', 'Large data transfer detected', 'laptop-02', '192.168.1.200', 'user2', '["data-exfiltration", "network"]', '{"bytes_transferred": 1048576, "destination": "external.com"}', 'default-tenant', now());
