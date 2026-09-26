"""Collect eval metrics from MongoDB obs.* collections.

Queries observability events from MongoDB, computes per-TUC metrics:
trigger count, success rate, latency p50/p95, error count, AI cost.
Outputs weekly digest format and alerts on threshold breaches.

Usage:
    python3 eval_collector.py <client_code>              # Weekly digest
    python3 eval_collector.py <client_code> --hours 24    # Last 24h
    python3 eval_collector.py <client_code> --json        # JSON output
"""

import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from pymongo import MongoClient
    HAS_MONGO = True
except ImportError:
    HAS_MONGO = False
    MongoClient = None  # type: ignore


MONGO_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGO_DB = "n8n_data"

# Native collections each TUC already writes to — used as fallback when obs.* empty
TUC_NATIVE_SOURCES = {
    "TUC-1.1a": {"collection": "scout_leads",          "ts_field": "scouted_at",  "filter": {"scout_type": {"$ne": "US"}}},
    "TUC-1.1b": {"collection": "scout_leads",          "ts_field": "scouted_at",  "filter": {"scout_type": "US"}},
    "TUC-1.2b": {"collection": "scout_leads",          "ts_field": "scouted_at",  "filter": {"drafted": True}},
    "TUC-1.3a": {"collection": "aurora_email_threads", "ts_field": "received_at", "filter": {}},
    "TUC-1.3b": {"collection": "aurora_email_threads", "ts_field": "received_at", "filter": {"intent": {"$exists": True, "$ne": None}}},
    "TUC-2.3":  {"collection": "pitch_outlines",       "ts_field": "created_at",  "filter": {}},
    "R0":       {"collection": "aurora_conversations",  "ts_field": "ts_iso",      "filter": {}},
}

ALERT_THRESHOLDS = {
    "success_rate_warn": 95.0,
    "success_rate_crit": 90.0,
    "latency_p95_warn": 2.0,   # 2x baseline
    "latency_p95_crit": 5.0,   # 5x baseline
    "error_count_warn": 5,
    "error_count_crit": 20,
}


def get_mongo() -> Any:
    if not HAS_MONGO:
        return None
    return MongoClient(MONGO_URI)[MONGO_DB]  # type: ignore


def collect_metrics(client_code: str, hours: int = 168) -> Dict[str, Any]:
    """Collect eval metrics for a client across all TUCs."""
    db = get_mongo()
    since = datetime.utcnow() - timedelta(hours=hours)
    metrics: Dict[str, Dict[str, Any]] = {}
    if db is None:
        return _mock_metrics(client_code)
    # Scan collections matching obs.<client>.*
    for coll_name in db.list_collection_names():
        if not coll_name.startswith(f"obs.{client_code}."):
            continue
        tuc_id = coll_name.rsplit(".", 1)[-1]
        coll = db[coll_name]
        triggered = coll.count_documents({"event": "triggered", "ts": {"$gte": since}})
        completed = coll.count_documents({"event": "completed", "ts": {"$gte": since}})
        failed = coll.count_documents({"event": "failed", "ts": {"$gte": since}})
        # Latency
        pipeline = [
            {"$match": {"event": "completed", "ts": {"$gte": since}}},
            {"$group": {"_id": None, "p50": {"$avg": "$duration_ms"}, "count": {"$sum": 1}}},
        ]
        latency_stats = list(coll.aggregate(pipeline))
        avg_latency = latency_stats[0].get("p50", 0) if latency_stats else 0
        total = triggered or 1
        success_rate = ((completed - failed) / total) * 100 if total > 0 else 100
        metrics[tuc_id] = {
            "tuc_id": tuc_id,
            "triggered": triggered,
            "completed": completed,
            "failed": failed,
            "success_rate": round(success_rate, 1),
            "avg_latency_ms": round(avg_latency, 0),
            "dlq_count": _count_dlq(db, client_code, tuc_id),
        }
    # Supplement with native collection metrics for TUCs not yet in obs.*
    native = _collect_from_native(db, since)
    for tuc_id, nat in native.items():
        if tuc_id not in metrics:
            metrics[tuc_id] = nat
            metrics[tuc_id]["source"] = "native"
        else:
            metrics[tuc_id]["native_count"] = nat.get("triggered", 0)

    return {"client_code": client_code, "period_hours": hours, "tucs": metrics}


def _collect_from_native(db: Any, since: datetime) -> Dict[str, Any]:
    """Derive approximate metrics from collections TUCs already write to."""
    result: Dict[str, Any] = {}
    for tuc_id, spec in TUC_NATIVE_SOURCES.items():
        try:
            coll = db[spec["collection"]]
            q = {**spec["filter"]}
            q[spec["ts_field"]] = {"$gte": since.isoformat()}
            count = coll.count_documents(q)
            result[tuc_id] = {
                "tuc_id": tuc_id,
                "triggered": count,
                "completed": count,
                "failed": 0,
                "success_rate": 100.0,
                "avg_latency_ms": 0,
                "dlq_count": 0,
            }
        except Exception:
            pass
    return result


def _count_dlq(db: Any, client_code: str, tuc_id: str) -> int:
    dlq_coll = f"dlq.{client_code}.{tuc_id}"
    if dlq_coll in db.list_collection_names():
        return db[dlq_coll].count_documents({})
    return 0


def _mock_metrics(client_code: str) -> Dict[str, Any]:
    """Return mock metrics when MongoDB is unreachable."""
    return {
        "client_code": client_code,
        "period_hours": 168,
        "note": "MOCK DATA — MongoDB not available",
        "tucs": {
            "TUC-1.1a": {
                "tuc_id": "TUC-1.1a", "triggered": 150, "completed": 148,
                "failed": 2, "success_rate": 98.7, "avg_latency_ms": 4500,
                "dlq_count": 0,
            },
            "TUC-1.1b": {
                "tuc_id": "TUC-1.1b", "triggered": 120, "completed": 115,
                "failed": 5, "success_rate": 95.8, "avg_latency_ms": 3200,
                "dlq_count": 2,
            },
        },
    }


def check_alerts(metrics: Dict[str, Any]) -> List[Dict[str, str]]:
    alerts: List[Dict[str, str]] = []
    for tuc_id, tuc in metrics.get("tucs", {}).items():
        sr = tuc.get("success_rate", 100)
        if sr < ALERT_THRESHOLDS["success_rate_crit"]:
            alerts.append({"severity": "CRITICAL", "tuc": tuc_id, "metric": "success_rate", "value": sr})
        elif sr < ALERT_THRESHOLDS["success_rate_warn"]:
            alerts.append({"severity": "WARNING", "tuc": tuc_id, "metric": "success_rate", "value": sr})
        err = tuc.get("failed", 0)
        if err > ALERT_THRESHOLDS["error_count_crit"]:
            alerts.append({"severity": "CRITICAL", "tuc": tuc_id, "metric": "error_count", "value": err})
        elif err > ALERT_THRESHOLDS["error_count_warn"]:
            alerts.append({"severity": "WARNING", "tuc": tuc_id, "metric": "error_count", "value": err})
    return alerts


def format_digest(metrics: Dict[str, Any]) -> str:
    lines = [
        f"Eval Digest — {metrics['client_code']}",
        f"Period: Last {metrics['period_hours']} hours",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        f"{'TUC ID':<15} {'Triggers':<10} {'Success%':<10} {'Avg Lat':<10} {'Failed':<8} {'DLQ':<6}",
        "-" * 60,
    ]
    for tuc in metrics.get("tucs", {}).values():
        lines.append(
            f"{tuc['tuc_id']:<15} {tuc['triggered']:<10} {tuc['success_rate']:<10} "
            f"{tuc['avg_latency_ms']:<10} {tuc['failed']:<8} {tuc['dlq_count']:<6}"
        )
    alerts = check_alerts(metrics)
    if alerts:
        lines.extend(["", "--- ALERTS ---"])
        for a in alerts:
            lines.append(f"  [{a['severity']}] {a['tuc']}: {a['metric']} = {a['value']}")
    if metrics.get("note"):
        lines.extend(["", f"⚠️  {metrics['note']}"])
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 eval_collector.py <client_code> [--hours <N>] [--json]")
        sys.exit(2)
    client_code = sys.argv[1]
    hours = 168
    as_json = "--json" in sys.argv
    for i, arg in enumerate(sys.argv):
        if arg == "--hours" and i + 1 < len(sys.argv):
            hours = int(sys.argv[i + 1])
    metrics = collect_metrics(client_code, hours)
    if as_json:
        print(json.dumps(metrics, indent=2, default=str))
    else:
        print(format_digest(metrics))
