from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

class Application(Base):
    __tablename__ = "applications"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    base_url = Column(String(1000), nullable=False)
    environment = Column(String(50), nullable=False, default="QA")
    api_health_urls = Column(JSON, nullable=False, default=list)
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    builds = relationship("Build", back_populates="application", cascade="all, delete-orphan")
    runs = relationship("TestRun", back_populates="application", cascade="all, delete-orphan")
    suites = relationship("TestSuite", back_populates="application", cascade="all, delete-orphan")

class Build(Base):
    __tablename__ = "builds"
    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    version = Column(String(100), nullable=False)
    deployed_at = Column(DateTime(timezone=True), server_default=func.now())
    trigger_type = Column(String(30), nullable=False, default="manual")
    application = relationship("Application", back_populates="builds")

class TestRun(Base):
    __tablename__ = "test_runs"
    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    build_version = Column(String(100), nullable=False)
    trigger_type = Column(String(30), nullable=False, default="manual")
    status = Column(String(30), nullable=False, default="RUNNING")
    go_nogo = Column(String(30), nullable=False, default="PENDING")
    total_checks = Column(Integer, default=0)
    passed_checks = Column(Integer, default=0)
    failed_checks = Column(Integer, default=0)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    finished_at = Column(DateTime(timezone=True), nullable=True)
    application = relationship("Application", back_populates="runs")
    results = relationship("TestResult", back_populates="run", cascade="all, delete-orphan")

class TestResult(Base):
    __tablename__ = "test_results"
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("test_runs.id"), nullable=False)
    check_name = Column(String(250), nullable=False)
    check_type = Column(String(50), nullable=False)
    status = Column(String(30), nullable=False)
    critical = Column(Boolean, nullable=False, default=True)
    duration_ms = Column(Integer, default=0)
    message = Column(Text, nullable=True)
    evidence_path = Column(String(1000), nullable=True)
    module_name = Column(String(200), nullable=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    run = relationship("TestRun", back_populates="results")

class TestSuite(Base):
    __tablename__ = "test_suites"
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    name = Column(String(200), nullable=False)
    module_name = Column(String(200), nullable=False, default="General")
    suite_type = Column(String(50), nullable=False, default="SANITY")
    enabled = Column(Boolean, nullable=False, default=True)
    application = relationship("Application", back_populates="suites")
    cases = relationship("TestCase", back_populates="suite", cascade="all, delete-orphan")

class TestCase(Base):
    __tablename__ = "test_cases"
    id = Column(Integer, primary_key=True)
    suite_id = Column(Integer, ForeignKey("test_suites.id"), nullable=False)
    name = Column(String(250), nullable=False)
    check_type = Column(String(50), nullable=False)
    configuration = Column(JSON, nullable=False, default=dict)
    source_type = Column(String(20), nullable=False, default="VISUAL")
    python_code = Column(Text, nullable=True)
    critical = Column(Boolean, nullable=False, default=True)
    enabled = Column(Boolean, nullable=False, default=True)
    suite = relationship("TestSuite", back_populates="cases")
    steps = relationship("TestStep", back_populates="test_case", cascade="all, delete-orphan", order_by="TestStep.step_order")

class ExecutionLog(Base):
    __tablename__ = "execution_logs"
    id = Column(Integer, primary_key=True)
    run_id = Column(Integer, ForeignKey("test_runs.id"), nullable=False)
    level = Column(String(20), nullable=False, default="INFO")
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class TestStep(Base):
    __tablename__ = "test_steps"
    id = Column(Integer, primary_key=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), nullable=False)
    step_order = Column(Integer, nullable=False)
    action = Column(String(50), nullable=False)
    configuration = Column(JSON, nullable=False, default=dict)
    test_case = relationship("TestCase", back_populates="steps")

class TestGeneration(Base):
    __tablename__ = "test_generations"
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    suite_id = Column(Integer, ForeignKey("test_suites.id"), nullable=True)
    source_format = Column(String(40), nullable=False, default="OPENAPI")
    source_name = Column(String(250), nullable=True)
    generated_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class BuildComparison(Base):
    __tablename__ = "build_comparisons"
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    baseline_run_id = Column(Integer, ForeignKey("test_runs.id"), nullable=False)
    candidate_run_id = Column(Integer, ForeignKey("test_runs.id"), nullable=False)
    summary = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class GovernanceCase(Base):
    __tablename__ = "governance_cases"
    id = Column(Integer, primary_key=True, index=True)
    reference = Column(String(100), nullable=False, unique=True, index=True)
    subject = Column(String(300), nullable=False)
    customer_name = Column(String(200), nullable=False)
    originating_system = Column(String(200), nullable=False)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=True)
    description = Column(Text, nullable=True)
    overall_status = Column(String(40), nullable=False, default="IN_PROGRESS")
    current_stage = Column(String(60), nullable=False, default="USER_CUSTOMER")
    created_by = Column(String(200), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    stages = relationship("GovernanceStage", back_populates="case", cascade="all, delete-orphan", order_by="GovernanceStage.id")
    obligations = relationship("LegalObligation", back_populates="case", cascade="all, delete-orphan")
    audit_events = relationship("GovernanceAuditEvent", back_populates="case", cascade="all, delete-orphan")

class GovernanceStage(Base):
    __tablename__ = "governance_stages"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("governance_cases.id"), nullable=False, index=True)
    stage_name = Column(String(60), nullable=False)
    sequence_no = Column(Integer, nullable=False)
    status = Column(String(30), nullable=False, default="PENDING")
    owner_role = Column(String(150), nullable=False)
    assigned_to = Column(String(200), nullable=True)
    decision = Column(String(50), nullable=True)
    notes = Column(Text, nullable=True)
    evidence_reference = Column(String(1000), nullable=True)
    evidence_metadata = Column(JSON, nullable=False, default=dict)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    case = relationship("GovernanceCase", back_populates="stages")

class LegalObligation(Base):
    __tablename__ = "legal_obligations"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("governance_cases.id"), nullable=False, index=True)
    stage_name = Column(String(60), nullable=False)
    obligation_code = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    jurisdiction = Column(String(150), nullable=True)
    mandatory = Column(Boolean, nullable=False, default=True)
    status = Column(String(30), nullable=False, default="OPEN")
    due_date = Column(DateTime(timezone=True), nullable=True)
    evidence_reference = Column(String(1000), nullable=True)
    verified_by = Column(String(200), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    case = relationship("GovernanceCase", back_populates="obligations")

class GovernanceAuditEvent(Base):
    __tablename__ = "governance_audit_events"
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("governance_cases.id"), nullable=False, index=True)
    stage_name = Column(String(60), nullable=True)
    actor = Column(String(200), nullable=False)
    action = Column(String(100), nullable=False)
    from_status = Column(String(40), nullable=True)
    to_status = Column(String(40), nullable=True)
    details = Column(Text, nullable=True)
    evidence_reference = Column(String(1000), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    case = relationship("GovernanceCase", back_populates="audit_events")


class GovernanceUser(Base):
    __tablename__ = "governance_users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(120), nullable=False, unique=True, index=True)
    password_hash = Column(String(300), nullable=False)
    totp_secret = Column(String(64), nullable=False)
    role = Column(String(80), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login_at = Column(DateTime(timezone=True), nullable=True)
