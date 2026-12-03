"""Shared SQLAlchemy database layer for predictions, actuals, model artifacts, and retraining runs."""

from __future__ import annotations

import io
import json
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    Integer,
    LargeBinary,
    String,
    Text,
    create_engine,
    desc,
    func,
    select,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SQLITE_PATH = BASE_DIR / "data" / "carboncalc.db"

_ENGINES: Dict[str, Any] = {}
_SESSION_FACTORIES: Dict[str, sessionmaker] = {}


class Base(DeclarativeBase):
    pass


class PredictionEvent(Base):
    __tablename__ = "prediction_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    endpoint: Mapped[str] = mapped_column(String(128), default="/api/forecast")
    status: Mapped[str] = mapped_column(String(32), default="SUCCESS", index=True)

    lag_1: Mapped[float] = mapped_column(Float)
    lag_7: Mapped[float] = mapped_column(Float)
    rolling_mean_7: Mapped[float] = mapped_column(Float)
    day_of_week: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)
    inputs_json: Mapped[str] = mapped_column(Text)

    prediction_kwh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    carbon_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cost_inr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    latency_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    champion_model: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    model_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    mlflow_run_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)

    actual_kwh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    actual_recorded_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    actual_source: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    abs_error_kwh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)


class ModelArtifact(Base):
    __tablename__ = "model_artifacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    champion_model: Mapped[str] = mapped_column(String(128))
    mlflow_run_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    quality_gate_status: Mapped[str] = mapped_column(String(32), default="PASSED")
    metrics_json: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[str] = mapped_column(Text)
    artifact_bytes: Mapped[bytes] = mapped_column(LargeBinary)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class RetrainingRun(Base):
    __tablename__ = "retraining_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    dry_run: Mapped[bool] = mapped_column(Boolean, default=False)
    triggered: Mapped[bool] = mapped_column(Boolean, default=False)
    forced: Mapped[bool] = mapped_column(Boolean, default=False)
    action_taken: Mapped[str] = mapped_column(String(64))
    trigger_reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    evaluation_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    model_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    new_champion: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    execution_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class DriftReport(Base):
    __tablename__ = "drift_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    sample_count: Mapped[int] = mapped_column(Integer, default=0)
    labeled_count: Mapped[int] = mapped_column(Integer, default=0)
    overall_drift_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    drift_share: Mapped[float] = mapped_column(Float, default=0.0)
    drifted_features_json: Mapped[str] = mapped_column(Text, default="[]")
    performance_metrics_json: Mapped[str] = mapped_column(Text, default="{}")
    report_json: Mapped[str] = mapped_column(Text, default="{}")


def normalize_database_url(raw_url: Optional[str] = None) -> str:
    """Normalize Render postgres:// URLs for SQLAlchemy 2 + psycopg, or fall back to local SQLite."""
    url = (raw_url or os.getenv("DATABASE_URL") or "").strip()
    if not url:
        DEFAULT_SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def get_engine(database_url: Optional[str] = None):
    url = normalize_database_url(database_url)
    if url not in _ENGINES:
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        engine = create_engine(url, pool_pre_ping=True, connect_args=connect_args)
        Base.metadata.create_all(engine)
        _ENGINES[url] = engine
        _SESSION_FACTORIES[url] = sessionmaker(bind=engine, expire_on_commit=False)
    return _ENGINES[url]


def get_session(database_url: Optional[str] = None) -> Session:
    url = normalize_database_url(database_url)
    get_engine(url)
    return _SESSION_FACTORIES[url]()


def check_db_health(database_url: Optional[str] = None) -> bool:
    try:
        engine = get_engine(database_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def _prediction_to_dict(row: PredictionEvent) -> Dict[str, Any]:
    return {
        "prediction_id": row.id,
        "created_at": _ensure_utc(row.created_at).isoformat() if row.created_at else None,
        "endpoint": row.endpoint,
        "status": row.status,
        "inputs": json.loads(row.inputs_json) if row.inputs_json else {
            "lag_1": row.lag_1,
            "lag_7": row.lag_7,
            "rolling_mean_7": row.rolling_mean_7,
            "day_of_week": row.day_of_week,
            "month": row.month,
        },
        "prediction_kwh": row.prediction_kwh,
        "carbon_kg": row.carbon_kg,
        "cost_inr": row.cost_inr,
        "latency_ms": row.latency_ms,
        "champion_model": row.champion_model,
        "model_version": row.model_version,
        "mlflow_run_id": row.mlflow_run_id,
        "actual_kwh": row.actual_kwh,
        "actual_recorded_at": (
            _ensure_utc(row.actual_recorded_at).isoformat()
            if row.actual_recorded_at
            else None
        ),
        "actual_source": row.actual_source,
        "abs_error_kwh": row.abs_error_kwh,
    }


def record_prediction(
    inputs: Dict[str, Any],
    prediction_kwh: Optional[float],
    champion_model: Optional[str] = None,
    model_version: Optional[str] = None,
    mlflow_run_id: Optional[str] = None,
    carbon_kg: Optional[float] = None,
    cost_inr: Optional[float] = None,
    latency_ms: Optional[float] = None,
    endpoint: str = "/api/forecast",
    status: str = "SUCCESS",
    prediction_id: Optional[str] = None,
    created_at: Optional[datetime] = None,
    database_url: Optional[str] = None,
) -> str:
    """Persist a prediction event with a unique ID and return that ID."""
    pid = prediction_id or str(uuid.uuid4())
    ts = _ensure_utc(created_at) or datetime.now(timezone.utc)
    event = PredictionEvent(
        id=pid,
        created_at=ts,
        endpoint=endpoint,
        status=status,
        lag_1=float(inputs.get("lag_1", 0.0)),
        lag_7=float(inputs.get("lag_7", 0.0)),
        rolling_mean_7=float(inputs.get("rolling_mean_7", 0.0)),
        day_of_week=int(inputs.get("day_of_week", 0)),
        month=int(inputs.get("month", 1)),
        inputs_json=json.dumps(inputs),
        prediction_kwh=prediction_kwh,
        carbon_kg=carbon_kg,
        cost_inr=cost_inr,
        latency_ms=latency_ms,
        champion_model=champion_model,
        model_version=str(model_version) if model_version is not None else None,
        mlflow_run_id=mlflow_run_id,
    )
    with get_session(database_url) as session:
        session.add(event)
        session.commit()
    return pid


def record_actual_consumption(
    prediction_id: str,
    actual_kwh: float,
    source: str = "ui",
    recorded_at: Optional[datetime] = None,
    database_url: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Attach an actual electricity consumption reading to an existing prediction ID."""
    ts = _ensure_utc(recorded_at) or datetime.now(timezone.utc)
    with get_session(database_url) as session:
        row = session.get(PredictionEvent, prediction_id)
        if row is None:
            return None
        row.actual_kwh = float(actual_kwh)
        row.actual_recorded_at = ts
        row.actual_source = source
        if row.prediction_kwh is not None:
            row.abs_error_kwh = round(abs(float(actual_kwh) - float(row.prediction_kwh)), 4)
        session.commit()
        session.refresh(row)
        return _prediction_to_dict(row)


def list_predictions(
    limit: int = 50,
    only_pending: bool = False,
    database_url: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return recent prediction events, optionally filtering to those awaiting actuals."""
    with get_session(database_url) as session:
        stmt = select(PredictionEvent).where(PredictionEvent.status == "SUCCESS")
        if only_pending:
            stmt = stmt.where(PredictionEvent.actual_kwh.is_(None))
        stmt = stmt.order_by(desc(PredictionEvent.created_at)).limit(limit)
        rows = session.execute(stmt).scalars().all()
        return [_prediction_to_dict(r) for r in rows]


def get_labeled_predictions(
    max_age_days: int = 30,
    min_age_hours: float = 0.0,
    limit: int = 1000,
    database_url: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return recent predictions that have recorded actuals and satisfy age bounds."""
    now = datetime.now(timezone.utc)
    cutoff_old = now - timedelta(days=max_age_days)
    cutoff_new = now - timedelta(hours=min_age_hours)

    with get_session(database_url) as session:
        stmt = (
            select(PredictionEvent)
            .where(
                PredictionEvent.status == "SUCCESS",
                PredictionEvent.actual_kwh.is_not(None),
                PredictionEvent.prediction_kwh.is_not(None),
                PredictionEvent.created_at >= cutoff_old,
                PredictionEvent.created_at <= cutoff_new,
            )
            .order_by(desc(PredictionEvent.created_at))
            .limit(limit)
        )
        rows = session.execute(stmt).scalars().all()
        return [_prediction_to_dict(r) for r in rows]


def save_promoted_model_artifact(
    champion_model_obj: Any,
    champion_name: str,
    metadata: Dict[str, Any],
    version: Optional[str] = None,
    mlflow_run_id: Optional[str] = None,
    activate: bool = False,
    database_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Serialize and store a promoted champion model in the shared database."""
    buf = io.BytesIO()
    joblib.dump(champion_model_obj, buf)
    artifact_bytes = buf.getvalue()

    with get_session(database_url) as session:
        if version is None:
            count = session.execute(select(func.count(ModelArtifact.id))).scalar_one()
            candidate_ver = str(count + 1)
            while session.execute(
                select(ModelArtifact).where(ModelArtifact.version == candidate_ver)
            ).scalar_one_or_none() is not None:
                count += 1
                candidate_ver = str(count + 1)
            version = candidate_ver
        else:
            existing = session.execute(
                select(ModelArtifact).where(ModelArtifact.version == str(version))
            ).scalar_one_or_none()
            if existing is not None:
                # Ensure unique version even if ephemeral MLflow starts at v1
                count = session.execute(select(func.count(ModelArtifact.id))).scalar_one()
                version = str(count + 1)

        # Deactivate previous active models only when activating this version
        active_rows = session.execute(
            select(ModelArtifact).where(ModelArtifact.is_active.is_(True))
        ).scalars().all()
        if activate:
            for row in active_rows:
                row.is_active = False

        meta_copy = dict(metadata)
        reg = dict(meta_copy.get("model_registry", {}))
        reg["version"] = str(version)
        reg["storage"] = "database"
        meta_copy["model_registry"] = reg

        artifact = ModelArtifact(
            version=str(version),
            champion_model=champion_name,
            mlflow_run_id=mlflow_run_id,
            quality_gate_status=meta_copy.get("quality_gate", {}).get("status", "PASSED"),
            metrics_json=json.dumps(meta_copy.get("metrics", {})),
            metadata_json=json.dumps(meta_copy),
            artifact_bytes=artifact_bytes,
            is_active=bool(activate),
            created_at=datetime.now(timezone.utc),
        )
        session.add(artifact)
        session.commit()
        return {
            "version": str(version),
            "champion_model": champion_name,
            "created_at": artifact.created_at.isoformat(),
        }


def load_active_model_artifact(
    target_version: Optional[str] = None,
    database_url: Optional[str] = None,
) -> Optional[Tuple[Any, Dict[str, Any]]]:
    """Load the active (or specifically requested) champion model and metadata from the database."""
    with get_session(database_url) as session:
        if target_version:
            stmt = select(ModelArtifact).where(ModelArtifact.version == str(target_version))
        else:
            stmt = (
                select(ModelArtifact)
                .where(ModelArtifact.is_active.is_(True))
                .order_by(desc(ModelArtifact.id))
                .limit(1)
            )
        row = session.execute(stmt).scalar_one_or_none()
        if row is None:
            return None
        model_obj = joblib.load(io.BytesIO(row.artifact_bytes))
        metadata = json.loads(row.metadata_json)
        return model_obj, metadata


def record_retraining_run(result: Dict[str, Any], database_url: Optional[str] = None) -> None:
    """Persist a retraining evaluation/execution record in the shared database."""
    ts_raw = result.get("timestamp")
    ts = (
        datetime.fromisoformat(ts_raw)
        if isinstance(ts_raw, str)
        else datetime.now(timezone.utc)
    )
    run = RetrainingRun(
        timestamp=_ensure_utc(ts) or datetime.now(timezone.utc),
        dry_run=bool(result.get("dry_run", False)),
        triggered=bool(result.get("triggered", False)),
        forced=bool(result.get("forced", False)),
        action_taken=str(result.get("action_taken", "IDLE")),
        trigger_reasons_json=json.dumps(result.get("trigger_reasons", [])),
        evaluation_summary_json=json.dumps(result.get("evaluation_summary", {})),
        model_version=(
            str(result["model_version"]) if result.get("model_version") is not None else None
        ),
        new_champion=result.get("new_champion"),
        execution_status=result.get("execution_status"),
        error=result.get("error"),
    )
    with get_session(database_url) as session:
        session.add(run)
        session.commit()


def list_retraining_runs(
    limit: int = 20, database_url: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Return recent retraining runs from the shared database."""
    with get_session(database_url) as session:
        stmt = select(RetrainingRun).order_by(desc(RetrainingRun.id)).limit(limit)
        rows = session.execute(stmt).scalars().all()
        return [
            {
                "timestamp": _ensure_utc(r.timestamp).isoformat() if r.timestamp else None,
                "dry_run": r.dry_run,
                "triggered": r.triggered,
                "forced": r.forced,
                "action_taken": r.action_taken,
                "trigger_reasons": json.loads(r.trigger_reasons_json or "[]"),
                "evaluation_summary": json.loads(r.evaluation_summary_json or "{}"),
                "model_version": r.model_version,
                "new_champion": r.new_champion,
                "execution_status": r.execution_status,
                "error": r.error,
            }
            for r in rows
        ]


def save_drift_report(
    sample_count: int,
    labeled_count: int,
    overall_drift_detected: bool,
    drift_share: float,
    drifted_features: List[str],
    performance_metrics: Dict[str, Any],
    report_payload: Dict[str, Any],
    database_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Persist an Evidently live drift report in the shared database."""
    now = datetime.now(timezone.utc)
    row = DriftReport(
        created_at=now,
        sample_count=sample_count,
        labeled_count=labeled_count,
        overall_drift_detected=overall_drift_detected,
        drift_share=float(drift_share),
        drifted_features_json=json.dumps(drifted_features),
        performance_metrics_json=json.dumps(performance_metrics),
        report_json=json.dumps(report_payload),
    )
    with get_session(database_url) as session:
        session.add(row)
        session.commit()
        session.refresh(row)
        return {
            "id": row.id,
            "created_at": now.isoformat(),
            "sample_count": row.sample_count,
            "labeled_count": row.labeled_count,
            "overall_drift_detected": row.overall_drift_detected,
            "drift_share": row.drift_share,
            "drifted_features": drifted_features,
            "performance_metrics": performance_metrics,
        }


def get_latest_drift_report(database_url: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Return the most recent persisted Evidently drift report from the database."""
    with get_session(database_url) as session:
        stmt = select(DriftReport).order_by(desc(DriftReport.id)).limit(1)
        row = session.execute(stmt).scalar_one_or_none()
        if row is None:
            return None
        return {
            "id": row.id,
            "created_at": _ensure_utc(row.created_at).isoformat() if row.created_at else None,
            "sample_count": row.sample_count,
            "labeled_count": row.labeled_count,
            "overall_drift_detected": row.overall_drift_detected,
            "drift_share": row.drift_share,
            "drifted_features": json.loads(row.drifted_features_json or "[]"),
            "performance_metrics": json.loads(row.performance_metrics_json or "{}"),
            "report": json.loads(row.report_json or "{}"),
        }


def activate_model_version(version: str, database_url: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Cut over live traffic to a staged Green model version."""
    with get_session(database_url) as session:
        target = session.execute(
            select(ModelArtifact).where(ModelArtifact.version == str(version))
        ).scalar_one_or_none()
        if target is None:
            return None

        for row in session.execute(select(ModelArtifact).where(ModelArtifact.is_active.is_(True))).scalars().all():
            row.is_active = False
        target.is_active = True
        session.commit()
        return {"version": target.version, "champion_model": target.champion_model}


def rollback_to_previous_model(current_version: str, database_url: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Roll back to the most recent healthy model version before current_version."""
    with get_session(database_url) as session:
        prev = session.execute(
            select(ModelArtifact)
            .where(ModelArtifact.version != str(current_version))
            .order_by(desc(ModelArtifact.id))
            .limit(1)
        ).scalar_one_or_none()
        if prev is None:
            return None

        for row in session.execute(select(ModelArtifact).where(ModelArtifact.is_active.is_(True))).scalars().all():
            row.is_active = False
        prev.is_active = True
        session.commit()
        return {"version": prev.version, "champion_model": prev.champion_model}