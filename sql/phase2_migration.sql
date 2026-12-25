-- Back up the existing database before running this migration.
IF COL_LENGTH('test_suites','module_name') IS NULL ALTER TABLE test_suites ADD module_name NVARCHAR(200) NOT NULL CONSTRAINT DF_test_suites_module DEFAULT 'General';
IF COL_LENGTH('test_cases','source_type') IS NULL ALTER TABLE test_cases ADD source_type NVARCHAR(20) NOT NULL CONSTRAINT DF_test_cases_source DEFAULT 'VISUAL';
IF COL_LENGTH('test_cases','python_code') IS NULL ALTER TABLE test_cases ADD python_code NVARCHAR(MAX) NULL;
IF COL_LENGTH('test_results','module_name') IS NULL ALTER TABLE test_results ADD module_name NVARCHAR(200) NULL;
IF COL_LENGTH('test_results','test_case_id') IS NULL ALTER TABLE test_results ADD test_case_id INT NULL;
IF OBJECT_ID('test_steps','U') IS NULL CREATE TABLE test_steps (id INT IDENTITY(1,1) PRIMARY KEY,test_case_id INT NOT NULL,step_order INT NOT NULL,action NVARCHAR(50) NOT NULL,configuration NVARCHAR(MAX) NOT NULL,CONSTRAINT FK_test_steps_cases FOREIGN KEY(test_case_id) REFERENCES test_cases(id));
IF NOT EXISTS(SELECT 1 FROM sys.foreign_keys WHERE name='FK_test_results_cases') ALTER TABLE test_results ADD CONSTRAINT FK_test_results_cases FOREIGN KEY(test_case_id) REFERENCES test_cases(id);
