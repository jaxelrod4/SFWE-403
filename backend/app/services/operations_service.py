# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of result receipt and machine reporting.

from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from statistics import mean

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import LabTestRun, MachineMaintenance, OperationalRunResult, Sample


def as_utc(timestamp: datetime) -> datetime:
    # SQLite drops timezone info. All timestamps written by this feature are UTC.
    if timestamp.tzinfo is None:
        return timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(timezone.utc)


def record_result(db: Session, run_id: int, machine_id: str, received_at: datetime):
    run = db.scalar(select(LabTestRun).where(LabTestRun.id == run_id).with_for_update())
    if run is None:
        raise HTTPException(404, "Test run not found")
    if run.status != "started" or run.started_at is None:
        raise HTTPException(409, "Start the test run before recording its result")
    received_at = as_utc(received_at)
    if received_at < as_utc(run.started_at) or received_at > datetime.now(timezone.utc):
        raise HTTPException(422, "Result receipt must be between run start and the current time")

    recorded = db.get(OperationalRunResult, run_id)
    if recorded is not None:
        if recorded.machine_id == machine_id and as_utc(recorded.received_at) == received_at:
            return recorded
        raise HTTPException(409, "A result receipt is already recorded for this run")

    recorded = OperationalRunResult(run_id=run_id, machine_id=machine_id, received_at=received_at)
    db.add(recorded)
    db.commit()
    db.refresh(recorded)
    return recorded


def record_maintenance(db: Session, machine_id: str, kind: str, performed_at: datetime, downtime_minutes: int):
    performed_at = as_utc(performed_at)
    if performed_at > datetime.now(timezone.utc):
        raise HTTPException(422, "Maintenance time cannot be in the future")
    entry = MachineMaintenance(
        machine_id=machine_id, kind=kind, performed_at=performed_at, downtime_minutes=downtime_minutes
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def minutes_between(start: datetime, end: datetime) -> float:
    return (as_utc(end) - as_utc(start)).total_seconds() / 60


def average(values: list[float]) -> float | None:
    return round(mean(values), 2) if values else None


def generate_report(db: Session, start: date, end: date):
    if start > end or end == date.max:
        raise HTTPException(422, "Enter a valid date range with start on or before end")
    since = datetime.combine(start, time.min, timezone.utc)
    until = datetime.combine(end + timedelta(days=1), time.min, timezone.utc)

    runs = db.execute(
        select(OperationalRunResult, LabTestRun.started_at, Sample.collected_at)
        .join(LabTestRun, LabTestRun.id == OperationalRunResult.run_id)
        .outerjoin(Sample, Sample.test_run_id == LabTestRun.id)
        .where(OperationalRunResult.received_at >= since, OperationalRunResult.received_at < until)
    )
    run_times = defaultdict(list)
    turnaround_times = []
    completed_runs = 0
    for result, started_at, collected_at in runs:
        completed_runs += 1
        run_times[result.machine_id].append(minutes_between(started_at, result.received_at))
        if collected_at is not None and as_utc(collected_at) <= as_utc(result.received_at):
            turnaround_times.append(minutes_between(collected_at, result.received_at))

    maintenance = db.scalars(
        select(MachineMaintenance)
        .where(MachineMaintenance.performed_at >= since, MachineMaintenance.performed_at < until)
        .order_by(MachineMaintenance.performed_at.desc(), MachineMaintenance.id.desc())
    ).all()
    downtime = defaultdict(int)
    for entry in maintenance:
        downtime[entry.machine_id] += entry.downtime_minutes

    return {
        "completed_runs": completed_runs,
        "measured_turnarounds": len(turnaround_times),
        "average_turnaround_minutes": average(turnaround_times),
        "machines": [
            {
                "machine_id": machine_id,
                "completed_runs": len(run_times[machine_id]),
                "average_run_minutes": average(run_times[machine_id]),
                "maintenance_downtime_minutes": downtime[machine_id],
            }
            for machine_id in sorted(run_times.keys() | downtime.keys())
        ],
        "maintenance": maintenance,
    }
