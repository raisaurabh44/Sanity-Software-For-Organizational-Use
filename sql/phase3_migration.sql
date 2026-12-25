/* Back up the Phase 2 database before applying this SQL Server migration. */
IF OBJECT_ID('test_generations', 'U') IS NULL
BEGIN
 CREATE TABLE test_generations (
  id INT IDENTITY(1,1) PRIMARY KEY,
  application_id INT NOT NULL,
  suite_id INT NULL,
  source_format NVARCHAR(40) NOT NULL DEFAULT 'OPENAPI',
  source_name NVARCHAR(250) NULL,
  generated_count INT NOT NULL DEFAULT 0,
  created_at DATETIMEOFFSET NULL DEFAULT SYSDATETIMEOFFSET(),
  CONSTRAINT FK_test_generations_app FOREIGN KEY (application_id) REFERENCES applications(id),
  CONSTRAINT FK_test_generations_suite FOREIGN KEY (suite_id) REFERENCES test_suites(id)
 );
END;
IF OBJECT_ID('build_comparisons', 'U') IS NULL
BEGIN
 CREATE TABLE build_comparisons (
  id INT IDENTITY(1,1) PRIMARY KEY,
  application_id INT NOT NULL,
  baseline_run_id INT NOT NULL,
  candidate_run_id INT NOT NULL,
  summary NVARCHAR(MAX) NOT NULL,
  created_at DATETIMEOFFSET NULL DEFAULT SYSDATETIMEOFFSET(),
  CONSTRAINT FK_build_comparisons_app FOREIGN KEY (application_id) REFERENCES applications(id),
  CONSTRAINT FK_build_comparisons_baseline FOREIGN KEY (baseline_run_id) REFERENCES test_runs(id),
  CONSTRAINT FK_build_comparisons_candidate FOREIGN KEY (candidate_run_id) REFERENCES test_runs(id)
 );
END;
