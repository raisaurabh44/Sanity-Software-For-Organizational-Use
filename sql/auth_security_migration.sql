-- SQL Server migration: per-user stage administrator credentials
IF OBJECT_ID('dbo.governance_users','U') IS NULL
BEGIN
 CREATE TABLE dbo.governance_users (
  id INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
  username NVARCHAR(120) NOT NULL UNIQUE,
  password_hash NVARCHAR(300) NOT NULL,
  totp_secret NVARCHAR(64) NOT NULL,
  role NVARCHAR(80) NOT NULL,
  is_active BIT NOT NULL CONSTRAINT DF_governance_users_active DEFAULT 1,
  created_at DATETIMEOFFSET NULL DEFAULT SYSDATETIMEOFFSET(),
  last_login_at DATETIMEOFFSET NULL
 );
 CREATE INDEX IX_governance_users_username ON dbo.governance_users(username);
END;
