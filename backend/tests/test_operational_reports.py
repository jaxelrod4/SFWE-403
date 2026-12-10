# AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the operational reporting tests.

from datetime import datetime, timedelta, timezone

from app.db.models import LabTestDefinition, LabTestRun, Patient, Sample, UserAccount
from app.db.enums import SampleType, UserRole


def test_operational_report_uses_recorded_events_and_checks_roles(client, db, sign_in):
    base = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=2)
    collector = db.query(UserAccount).filter_by(role=UserRole.collector).one()
    definition = LabTestDefinition(name="Demo assay")
    patient = Patient(name="Example Patient", date_of_birth=base.date())
    db.add_all([definition, patient])
    db.flush()
    without_sample = LabTestRun(test_definition_id=definition.id, status="started", started_at=base)
    with_sample = LabTestRun(
        test_definition_id=definition.id, status="started", started_at=base + timedelta(minutes=10)
    )
    pending = LabTestRun(test_definition_id=definition.id)
    db.add_all([with_sample, without_sample, pending])
    db.flush()
    db.add(Sample(
        patient_id=patient.id, test_run_id=with_sample.id, collected_by_user_id=collector.id,
        collected_at=base, amount=1, units="mL", sample_type=SampleType.blood,
    ))
    db.commit()

    report_url = f"/api/operations/report?start={base.date()}&end={base.date()}"
    assert client.get(report_url).status_code == 401
    collector_headers = sign_in("collector")
    assert client.get(report_url, headers=collector_headers).status_code == 403
    technician = sign_in("technician")
    payload = {"machine_id": " analyzer-01 ", "received_at": (base + timedelta(minutes=40)).isoformat()}
    path = f"/api/operations/runs/{with_sample.id}/result"
    assert client.put(path, json=payload, headers=collector_headers).status_code == 403
    assert client.put(path, json=payload, headers=technician).status_code == 204
    assert client.put(path, json=payload, headers=technician).status_code == 204
    assert client.put(path, json={**payload, "machine_id": "different"}, headers=technician).status_code == 409
    assert client.put(f"/api/operations/runs/{pending.id}/result", json=payload, headers=technician).status_code == 409
    assert client.put(
        f"/api/operations/runs/{without_sample.id}/result",
        json={**payload, "received_at": (base + timedelta(minutes=20)).isoformat()},
        headers=technician,
    ).status_code == 204

    maintenance = {"machine_id": "Analyzer-01", "kind": "calibration", "downtime_minutes": 15}
    for offset in (0, 1):
        response = client.post("/api/operations/maintenance", headers=technician, json={
            **maintenance, "performed_at": (base + timedelta(days=offset)).isoformat(),
        })
        assert response.status_code == 201, response.text
        assert response.json()["machine_id"] == "ANALYZER-01"

    response = client.get(report_url, headers=sign_in("manager"))
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["completed_runs"] == 2
    assert report["measured_turnarounds"] == 1
    assert report["average_turnaround_minutes"] == 40
    assert report["machines"] == [{
        "machine_id": "ANALYZER-01", "completed_runs": 2,
        "average_run_minutes": 25, "maintenance_downtime_minutes": 15,
    }]
    assert len(report["maintenance"]) == 1
    assert report["maintenance"][0]["kind"] == "calibration"


def test_operational_report_validates_timestamps_and_date_order(client, sign_in):
    headers = sign_in("technician")
    payload = {"machine_id": "Analyzer", "kind": "repair", "downtime_minutes": 0}
    assert client.post("/api/operations/maintenance", headers=headers, json={
        **payload, "performed_at": "2026-01-01T12:00:00",
    }).status_code == 422
    assert client.get(
        "/api/operations/report?start=2026-01-02&end=2026-01-01", headers=headers,
    ).status_code == 422
    response = client.get(
        "/api/operations/report?start=2026-01-01&end=2026-01-02", headers=headers,
    )
    assert response.json() == {
        "completed_runs": 0, "measured_turnarounds": 0, "average_turnaround_minutes": None,
        "machines": [], "maintenance": [],
    }
