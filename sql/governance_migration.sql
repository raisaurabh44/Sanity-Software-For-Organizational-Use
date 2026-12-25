-- SQL Server migration for the governance workflow module.
-- Back up the database before applying. Existing Phase 2/3 tables are unchanged.
CREATE TABLE governance_cases (
 id INT IDENTITY(1,1) PRIMARY KEY,
 reference NVARCHAR(100) NOT NULL UNIQUE,
 subject NVARCHAR(300) NOT NULL,
 customer_name NVARCHAR(200) NOT NULL,
 originating_system NVARCHAR(200) NOT NULL,
 application_id INT NULL FOREIGN KEY REFERENCES applications(id),
 description NVARCHAR(MAX) NULL,
 overall_status NVARCHAR(40) NOT NULL DEFAULT 'IN_PROGRESS',
 current_stage NVARCHAR(60) NOT NULL DEFAULT 'USER_CUSTOMER',
 created_by NVARCHAR(200) NOT NULL,
 created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
 updated_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE TABLE governance_stages (
 id INT IDENTITY(1,1) PRIMARY KEY,
 case_id INT NOT NULL FOREIGN KEY REFERENCES governance_cases(id),
 stage_name NVARCHAR(60) NOT NULL,
 sequence_no INT NOT NULL,
 status NVARCHAR(30) NOT NULL DEFAULT 'PENDING',
 owner_role NVARCHAR(150) NOT NULL,
 assigned_to NVARCHAR(200) NULL,
 decision NVARCHAR(50) NULL,
 notes NVARCHAR(MAX) NULL,
 evidence_reference NVARCHAR(1000) NULL,
 evidence_metadata NVARCHAR(MAX) NOT NULL DEFAULT '{}',
 completed_at DATETIME2 NULL
);
CREATE TABLE legal_obligations (
 id INT IDENTITY(1,1) PRIMARY KEY,
 case_id INT NOT NULL FOREIGN KEY REFERENCES governance_cases(id),
 stage_name NVARCHAR(60) NOT NULL,
 obligation_code NVARCHAR(100) NOT NULL,
 description NVARCHAR(MAX) NOT NULL,
 jurisdiction NVARCHAR(150) NULL,
 mandatory BIT NOT NULL DEFAULT 1,
 status NVARCHAR(30) NOT NULL DEFAULT 'OPEN',
 due_date DATETIME2 NULL,
 evidence_reference NVARCHAR(1000) NULL,
 verified_by NVARCHAR(200) NULL,
 verified_at DATETIME2 NULL
);
CREATE TABLE governance_audit_events (
 id INT IDENTITY(1,1) PRIMARY KEY,
 case_id INT NOT NULL FOREIGN KEY REFERENCES governance_cases(id),
 stage_name NVARCHAR(60) NULL,
 actor NVARCHAR(200) NOT NULL,
 action NVARCHAR(100) NOT NULL,
 from_status NVARCHAR(40) NULL,
 to_status NVARCHAR(40) NULL,
 details NVARCHAR(MAX) NULL,
 evidence_reference NVARCHAR(1000) NULL,
 created_at DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
CREATE INDEX IX_governance_stages_case ON governance_stages(case_id, sequence_no);
CREATE INDEX IX_legal_obligations_case ON legal_obligations(case_id, stage_name, status);
CREATE INDEX IX_governance_audit_case ON governance_audit_events(case_id, created_at);
