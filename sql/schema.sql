-- Application registry schema. SQLAlchemy creates the same tables on first API startup.
CREATE TABLE applications (
    id INT IDENTITY(1,1) PRIMARY KEY,
    name NVARCHAR(200) NOT NULL,
    base_url NVARCHAR(1000) NOT NULL,
    environment NVARCHAR(50) NOT NULL DEFAULT 'QA',
    api_health_urls NVARCHAR(MAX) NOT NULL,
    enabled BIT NOT NULL DEFAULT 1,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);

CREATE TABLE builds (
    id INT IDENTITY(1,1) PRIMARY KEY,
    application_id INT NOT NULL FOREIGN KEY REFERENCES applications(id),
    version NVARCHAR(100) NOT NULL,
    deployed_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    trigger_type NVARCHAR(30) NOT NULL
);

CREATE TABLE test_runs (
    id INT IDENTITY(1,1) PRIMARY KEY,
    application_id INT NOT NULL FOREIGN KEY REFERENCES applications(id),
    build_version NVARCHAR(100) NOT NULL,
    trigger_type NVARCHAR(30) NOT NULL,
    status NVARCHAR(30) NOT NULL,
    go_nogo NVARCHAR(30) NOT NULL,
    total_checks INT NOT NULL DEFAULT 0,
    passed_checks INT NOT NULL DEFAULT 0,
    failed_checks INT NOT NULL DEFAULT 0,
    started_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
    finished_at DATETIME2 NULL
);

CREATE TABLE test_results (
    id INT IDENTITY(1,1) PRIMARY KEY,
    run_id INT NOT NULL FOREIGN KEY REFERENCES test_runs(id),
    check_name NVARCHAR(250) NOT NULL,
    check_type NVARCHAR(50) NOT NULL,
    status NVARCHAR(30) NOT NULL,
    critical BIT NOT NULL,
    duration_ms INT NOT NULL DEFAULT 0,
    message NVARCHAR(MAX) NULL,
    evidence_path NVARCHAR(1000) NULL,
    created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);

-- Planned Phase 2+ tables:
-- test_suites: reusable groups of functional test cases
-- test_cases: configured browser/API/business workflow steps
-- execution_logs: detailed timestamped execution logs
