import csv
import io
import uuid
from datetime import datetime

from flask import (
    Response, flash, redirect, render_template, request, session, url_for,
)

from app import db
from app.ai_feedback import (
    AIFeedbackUnavailable, get_requirement_feedback, get_testcase_feedback,
)
from app.data import (
    GAME_NAME, GAME_TAGLINE, MODULES, MODULES_BY_ID, PRIORITIES,
    REQ_MOSCOW, REQ_MOSCOW_CLASS, REQ_TYPES, STATUSES, TEST_TYPES,
)
from app.models import ProjectOverview, Requirement, Student, TestCase
from app.studio import studio_bp


def _get_or_create_student():
    key = session.get("skey")
    student = Student.query.filter_by(session_key=key).first() if key else None
    if student is None:
        key = uuid.uuid4().hex
        student = Student(session_key=key, name="")
        db.session.add(student)
        db.session.commit()
        session["skey"] = key
        session.permanent = True
    return student


def _get_or_create_overview(student):
    if student.overview is None:
        ov = ProjectOverview(student_id=student.id)
        db.session.add(ov)
        db.session.commit()
        return ov
    return student.overview


# --------------------------------------------------------------- brief ----

@studio_bp.route("/", methods=["GET", "POST"])
def index():
    student = _get_or_create_student()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        if not name:
            flash("Please enter your name to start.", "warning")
        else:
            student.name = name
            student.roll_no = roll_no
            db.session.commit()
            flash("Saved — head to the Test Ledger or Requirements tab to start working.", "success")
            return redirect(url_for("studio.index"))

    return render_template(
        "index.html", student=student, modules=MODULES,
        game_name=GAME_NAME, game_tagline=GAME_TAGLINE,
    )


# ---------------------------------------------------------- test ledger ----

@studio_bp.route("/ledger", methods=["GET"])
def ledger():
    student = _get_or_create_student()
    module_filter = request.args.get("module", "")
    status_filter = request.args.get("status", "")

    query = TestCase.query.filter_by(student_id=student.id)
    if module_filter:
        query = query.filter_by(module_id=module_filter)
    if status_filter:
        query = query.filter_by(status=status_filter)
    test_cases = query.order_by(TestCase.id.desc()).all()

    covered = student.modules_covered_by_tests()

    return render_template(
        "ledger.html",
        student=student, modules=MODULES, modules_by_id=MODULES_BY_ID,
        test_types=TEST_TYPES, priorities=PRIORITIES, statuses=STATUSES,
        test_cases=test_cases, module_filter=module_filter, status_filter=status_filter,
        covered_count=len(covered), total_modules=len(MODULES),
    )


@studio_bp.route("/ledger/new", methods=["POST"])
def ledger_new():
    student = _get_or_create_student()
    if not student.name:
        flash("Enter your name on the Brief tab before adding test cases.", "warning")
        return redirect(url_for("studio.index"))

    title = request.form.get("title", "").strip()
    module_id = request.form.get("module_id", "")
    steps = [s.strip() for s in request.form.getlist("steps[]") if s.strip()]
    expected = request.form.get("expected", "").strip()

    if not title or not steps or not expected or module_id not in MODULES_BY_ID:
        flash("A test case needs a module, a title, at least one step, and an expected result.", "warning")
        return redirect(url_for("studio.ledger"))

    tc = TestCase(
        student_id=student.id,
        module_id=module_id,
        title=title,
        test_type=request.form.get("test_type", "Positive"),
        priority=request.form.get("priority", "Medium"),
        preconditions=request.form.get("preconditions", "").strip(),
        test_data=request.form.get("test_data", "").strip(),
        expected=expected,
        status="Not Run",
    )
    tc.steps = steps
    db.session.add(tc)
    db.session.commit()
    flash(f"{tc.code} added to your ledger.", "success")
    return redirect(url_for("studio.ledger"))


@studio_bp.route("/ledger/<int:tc_id>/status", methods=["POST"])
def ledger_status(tc_id):
    student = _get_or_create_student()
    tc = TestCase.query.filter_by(id=tc_id, student_id=student.id).first_or_404()
    new_status = request.form.get("status", "Not Run")
    if new_status in STATUSES:
        tc.status = new_status
        db.session.commit()
    return redirect(url_for("studio.ledger", **_current_filters()))


@studio_bp.route("/ledger/<int:tc_id>/delete", methods=["POST"])
def ledger_delete(tc_id):
    student = _get_or_create_student()
    tc = TestCase.query.filter_by(id=tc_id, student_id=student.id).first_or_404()
    db.session.delete(tc)
    db.session.commit()
    flash("Test case deleted.", "info")
    return redirect(url_for("studio.ledger", **_current_filters()))


@studio_bp.route("/ledger/<int:tc_id>/feedback", methods=["POST"])
def ledger_feedback(tc_id):
    student = _get_or_create_student()
    tc = TestCase.query.filter_by(id=tc_id, student_id=student.id).first_or_404()
    module = MODULES_BY_ID.get(tc.module_id)
    try:
        feedback = get_testcase_feedback(module, tc)
        tc.feedback = feedback
        db.session.commit()
    except AIFeedbackUnavailable as exc:
        flash(str(exc), "warning")
    return redirect(url_for("studio.ledger", **_current_filters()))


def _current_filters():
    params = {}
    if request.form.get("module"):
        params["module"] = request.form.get("module")
    if request.form.get("status"):
        params["status"] = request.form.get("status")
    return params


# ------------------------------------------------------ requirements doc ----

@studio_bp.route("/requirements", methods=["GET"])
def requirements():
    student = _get_or_create_student()
    overview = _get_or_create_overview(student)
    module_filter = request.args.get("module", "")
    type_filter = request.args.get("type", "")

    query = Requirement.query.filter_by(student_id=student.id)
    if module_filter:
        query = query.filter_by(module_id=module_filter)
    if type_filter:
        query = query.filter_by(req_type=type_filter)
    reqs = query.order_by(Requirement.id.desc()).all()

    covered = student.modules_covered_by_reqs()

    return render_template(
        "requirements.html",
        student=student, overview=overview, modules=MODULES, modules_by_id=MODULES_BY_ID,
        req_types=REQ_TYPES, req_moscow=REQ_MOSCOW, moscow_class=REQ_MOSCOW_CLASS,
        requirements=reqs, module_filter=module_filter, type_filter=type_filter,
        covered_count=len(covered), total_modules=len(MODULES),
        game_name=GAME_NAME,
    )


@studio_bp.route("/requirements/overview", methods=["POST"])
def requirements_overview():
    student = _get_or_create_student()
    if not student.name:
        flash("Enter your name on the Brief tab before writing the overview.", "warning")
        return redirect(url_for("studio.index"))

    overview = _get_or_create_overview(student)
    overview.purpose = request.form.get("purpose", "").strip()
    overview.target_audience = request.form.get("target_audience", "").strip()
    overview.scope_in = request.form.get("scope_in", "").strip()
    overview.scope_out = request.form.get("scope_out", "").strip()
    overview.dev_environment = request.form.get("dev_environment", "").strip() or "Scratch 3.0 (.sb3)"
    overview.assumptions = request.form.get("assumptions", "").strip()
    db.session.commit()
    flash("Project overview saved.", "success")
    return redirect(url_for("studio.requirements"))


@studio_bp.route("/requirements/new", methods=["POST"])
def requirements_new():
    student = _get_or_create_student()
    if not student.name:
        flash("Enter your name on the Brief tab before adding requirements.", "warning")
        return redirect(url_for("studio.index"))

    module_id = request.form.get("module_id", "")
    statement = request.form.get("statement", "").strip()

    if not statement or module_id not in MODULES_BY_ID:
        flash("A requirement needs a module and a statement.", "warning")
        return redirect(url_for("studio.requirements"))

    req = Requirement(
        student_id=student.id,
        module_id=module_id,
        req_type=request.form.get("req_type", "Functional"),
        priority=request.form.get("priority", "Must have"),
        statement=statement,
        acceptance_criteria=request.form.get("acceptance_criteria", "").strip(),
        notes=request.form.get("notes", "").strip(),
    )
    db.session.add(req)
    db.session.commit()
    flash(f"{req.code} added to your requirements.", "success")
    return redirect(url_for("studio.requirements"))


@studio_bp.route("/requirements/<int:req_id>/delete", methods=["POST"])
def requirements_delete(req_id):
    student = _get_or_create_student()
    req = Requirement.query.filter_by(id=req_id, student_id=student.id).first_or_404()
    db.session.delete(req)
    db.session.commit()
    flash("Requirement deleted.", "info")
    return redirect(url_for("studio.requirements", **_current_req_filters()))


@studio_bp.route("/requirements/<int:req_id>/feedback", methods=["POST"])
def requirements_feedback(req_id):
    student = _get_or_create_student()
    req = Requirement.query.filter_by(id=req_id, student_id=student.id).first_or_404()
    module = MODULES_BY_ID.get(req.module_id)
    try:
        feedback = get_requirement_feedback(module, req)
        req.feedback = feedback
        db.session.commit()
    except AIFeedbackUnavailable as exc:
        flash(str(exc), "warning")
    return redirect(url_for("studio.requirements", **_current_req_filters()))


def _current_req_filters():
    params = {}
    if request.form.get("module"):
        params["module"] = request.form.get("module")
    if request.form.get("type"):
        params["type"] = request.form.get("type")
    return params


# --------------------------------------------------------------- guide ----

@studio_bp.route("/guide")
def guide():
    return render_template("guide.html", modules=MODULES, game_name=GAME_NAME)


# ------------------------------------------------------------- exports ----

@studio_bp.route("/export/tests.md")
def export_tests_md():
    student = _get_or_create_student()
    test_cases = TestCase.query.filter_by(student_id=student.id).order_by(TestCase.id).all()

    lines = [f"# Test Case Ledger — {GAME_NAME}\n"]
    if student.name:
        who = student.name + (f" ({student.roll_no})" if student.roll_no else "")
        lines.append(f"Author: {who}\n")
    lines.append(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}\n\n---\n")

    for tc in test_cases:
        module = MODULES_BY_ID.get(tc.module_id, {"name": "—"})
        lines.append(f"\n## {tc.code} — {tc.title}\n")
        lines.append(f"- **Module:** {module['name']}")
        lines.append(f"- **Type:** {tc.test_type}  ")
        lines.append(f"- **Priority:** {tc.priority}  ")
        lines.append(f"- **Status:** {tc.status}")
        if tc.preconditions:
            lines.append(f"- **Preconditions:** {tc.preconditions}")
        lines.append("- **Steps:**")
        for i, s in enumerate(tc.steps, 1):
            lines.append(f"  {i}. {s}")
        if tc.test_data:
            lines.append(f"- **Test data:** {tc.test_data}")
        lines.append(f"- **Expected result:** {tc.expected}")
        if tc.feedback:
            lines.append(f"- **Mentor score:** {tc.feedback.get('score', '?')}/5")
        lines.append("\n---\n")

    body = "\n".join(lines)
    return Response(
        body, mimetype="text/markdown",
        headers={"Content-Disposition": "attachment; filename=test-case-ledger.md"},
    )


@studio_bp.route("/export/requirements.md")
def export_requirements_md():
    student = _get_or_create_student()
    overview = student.overview
    reqs = Requirement.query.filter_by(student_id=student.id).order_by(Requirement.id).all()

    lines = [f"# Requirements Document — {GAME_NAME}\n"]
    if student.name:
        who = student.name + (f" ({student.roll_no})" if student.roll_no else "")
        lines.append(f"Author: {who}\n")
    lines.append(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}\n")

    lines.append("\n## 1. Overview\n")
    if overview and overview.is_started():
        lines.append(f"**Purpose:** {overview.purpose or '_not written_'}\n")
        lines.append(f"**Target audience:** {overview.target_audience or '_not written_'}\n")
        lines.append(f"**Development environment:** {overview.dev_environment or '_not written_'}\n")
        lines.append(f"**In scope:** {overview.scope_in or '_not written_'}\n")
        lines.append(f"**Out of scope:** {overview.scope_out or '_not written_'}\n")
        if overview.assumptions:
            lines.append(f"**Assumptions:** {overview.assumptions}\n")
    else:
        lines.append("_Not filled in yet — see the Requirements tab._\n")

    lines.append("\n## 2. Requirements\n")
    for module in MODULES:
        mod_reqs = [r for r in reqs if r.module_id == module["id"]]
        if not mod_reqs:
            continue
        lines.append(f"\n### {module['name']}\n")
        lines.append(f"_{module['description']}_\n")
        for r in mod_reqs:
            lines.append(f"\n**{r.code}** [{r.req_type} · {r.priority}]  ")
            lines.append(f"{r.statement}\n")
            if r.acceptance_criteria:
                lines.append(f"- **Acceptance criteria:** {r.acceptance_criteria}")
            if r.notes:
                lines.append(f"- **Notes:** {r.notes}")
            if r.feedback:
                lines.append(f"- **Mentor score:** {r.feedback.get('score', '?')}/5")

    if not reqs:
        lines.append("\n_No requirements written yet — see the Requirements tab._\n")

    body = "\n".join(lines)
    return Response(
        body, mimetype="text/markdown",
        headers={"Content-Disposition": "attachment; filename=requirements-document.md"},
    )


# ---------------------------------------------------------------- admin ----

def _admin_ok():
    return session.get("is_admin") is True


@studio_bp.route("/admin", methods=["GET", "POST"])
def admin():
    from flask import current_app

    if request.method == "POST":
        code = request.form.get("passcode", "")
        if code and code == current_app.config.get("ADMIN_PASSCODE"):
            session["is_admin"] = True
        else:
            flash("Incorrect passcode.", "warning")
            return redirect(url_for("studio.admin"))

    if not _admin_ok():
        return render_template("admin_login.html")

    students = Student.query.filter(Student.name != "").order_by(Student.name).all()
    rows = []
    for s in students:
        rows.append({
            "student": s,
            "tc_count": len(s.test_cases),
            "tc_covered": len(s.modules_covered_by_tests()),
            "req_count": len(s.requirements),
            "req_covered": len(s.modules_covered_by_reqs()),
            "overview_done": bool(s.overview and s.overview.is_started()),
            "total_modules": len(MODULES),
        })
    return render_template("admin.html", rows=rows, total_modules=len(MODULES))


@studio_bp.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("studio.admin"))


@studio_bp.route("/admin/student/<int:student_id>")
def admin_student(student_id):
    if not _admin_ok():
        return redirect(url_for("studio.admin"))
    student = Student.query.get_or_404(student_id)
    test_cases = TestCase.query.filter_by(student_id=student.id).order_by(TestCase.id).all()
    reqs = Requirement.query.filter_by(student_id=student.id).order_by(Requirement.id).all()
    return render_template(
        "admin_student.html",
        student=student, test_cases=test_cases, requirements=reqs,
        modules_by_id=MODULES_BY_ID,
    )


@studio_bp.route("/admin/export/tests.csv")
def admin_export_tests_csv():
    if not _admin_ok():
        return redirect(url_for("studio.admin"))

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Student", "Roll No", "Test Case", "Module", "Title", "Type",
        "Priority", "Status", "Preconditions", "Steps", "Test Data",
        "Expected Result", "Mentor Score",
    ])
    test_cases = TestCase.query.join(Student).order_by(Student.name, TestCase.id).all()
    for tc in test_cases:
        module = MODULES_BY_ID.get(tc.module_id, {"name": tc.module_id})
        writer.writerow([
            tc.student.name, tc.student.roll_no or "", tc.code, module["name"],
            tc.title, tc.test_type, tc.priority, tc.status, tc.preconditions or "",
            " | ".join(f"{i+1}. {s}" for i, s in enumerate(tc.steps)),
            tc.test_data or "", tc.expected,
            (tc.feedback or {}).get("score", "") if tc.feedback else "",
        ])

    return Response(
        output.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=all-test-cases.csv"},
    )


@studio_bp.route("/admin/export/requirements.csv")
def admin_export_requirements_csv():
    if not _admin_ok():
        return redirect(url_for("studio.admin"))

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Student", "Roll No", "Requirement", "Module", "Type", "Priority",
        "Statement", "Acceptance Criteria", "Notes", "Mentor Score",
    ])
    reqs = Requirement.query.join(Student).order_by(Student.name, Requirement.id).all()
    for r in reqs:
        module = MODULES_BY_ID.get(r.module_id, {"name": r.module_id})
        writer.writerow([
            r.student.name, r.student.roll_no or "", r.code, module["name"],
            r.req_type, r.priority, r.statement, r.acceptance_criteria or "",
            r.notes or "", (r.feedback or {}).get("score", "") if r.feedback else "",
        ])

    return Response(
        output.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=all-requirements.csv"},
    )
