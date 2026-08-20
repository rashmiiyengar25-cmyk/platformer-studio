import json
from datetime import datetime

from app import db


class Student(db.Model):
    """One row per browser session that has entered a name.

    No password/login — this is a classroom activity tool, identified by
    a random session key stored in a signed cookie.
    """

    id = db.Column(db.Integer, primary_key=True)
    session_key = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    roll_no = db.Column(db.String(60), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    test_cases = db.relationship(
        "TestCase", back_populates="student", cascade="all, delete-orphan",
        order_by="TestCase.id.desc()",
    )
    requirements = db.relationship(
        "Requirement", back_populates="student", cascade="all, delete-orphan",
        order_by="Requirement.id.desc()",
    )
    overview = db.relationship(
        "ProjectOverview", back_populates="student", uselist=False,
        cascade="all, delete-orphan",
    )

    def modules_covered_by_tests(self):
        return {tc.module_id for tc in self.test_cases}

    def modules_covered_by_reqs(self):
        return {r.module_id for r in self.requirements}

    def __repr__(self):
        return f"<Student {self.name}>"


class TestCase(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    student = db.relationship("Student", back_populates="test_cases")

    module_id = db.Column(db.String(40), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    test_type = db.Column(db.String(20), nullable=False, default="Positive")
    priority = db.Column(db.String(20), nullable=False, default="Medium")
    preconditions = db.Column(db.Text, nullable=True)
    steps_json = db.Column(db.Text, nullable=False, default="[]")
    test_data = db.Column(db.Text, nullable=True)
    expected = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Not Run")
    feedback_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def code(self):
        return f"TC-{self.id:03d}"

    @property
    def steps(self):
        try:
            return json.loads(self.steps_json)
        except (TypeError, ValueError):
            return []

    @steps.setter
    def steps(self, value):
        self.steps_json = json.dumps(list(value))

    @property
    def feedback(self):
        if not self.feedback_json:
            return None
        try:
            return json.loads(self.feedback_json)
        except (TypeError, ValueError):
            return None

    @feedback.setter
    def feedback(self, value):
        self.feedback_json = json.dumps(value) if value is not None else None

    def __repr__(self):
        return f"<TestCase {self.code} {self.title!r}>"


class Requirement(db.Model):
    """One requirement statement in a student's requirements document,
    tied to a module of the game (same ledger UX as TestCase)."""

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    student = db.relationship("Student", back_populates="requirements")

    module_id = db.Column(db.String(40), nullable=False)
    req_type = db.Column(db.String(20), nullable=False, default="Functional")
    priority = db.Column(db.String(30), nullable=False, default="Must have")
    statement = db.Column(db.Text, nullable=False)
    acceptance_criteria = db.Column(db.Text, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    feedback_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def code(self):
        return f"REQ-{self.id:03d}"

    @property
    def feedback(self):
        if not self.feedback_json:
            return None
        try:
            return json.loads(self.feedback_json)
        except (TypeError, ValueError):
            return None

    @feedback.setter
    def feedback(self, value):
        self.feedback_json = json.dumps(value) if value is not None else None

    def __repr__(self):
        return f"<Requirement {self.code} {self.statement[:40]!r}>"


class ProjectOverview(db.Model):
    """The front matter of the requirements document — filled in once per
    student, separate from the repeatable Requirement ledger entries."""

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), unique=True, nullable=False)
    student = db.relationship("Student", back_populates="overview")

    purpose = db.Column(db.Text, nullable=True)
    target_audience = db.Column(db.String(255), nullable=True)
    scope_in = db.Column(db.Text, nullable=True)
    scope_out = db.Column(db.Text, nullable=True)
    dev_environment = db.Column(db.String(150), nullable=True, default="Scratch 3.0 (.sb3)")
    assumptions = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def is_started(self):
        return bool(self.purpose or self.target_audience or self.scope_in)
