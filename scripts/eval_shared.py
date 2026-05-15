from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "4.0"
TRAJECTORY_KIND = "code_repo.skill_evaluation_eval"


def source_label(source_type: str | None, repo_name: str | None) -> str:
    prefix_map = {"code_repo": "repo", "code_doc": "doc", "domain_knowledge_doc": "cl"}
    prefix = prefix_map.get((source_type or "").strip(), (source_type or "unknown").strip() or "unknown")
    name = (repo_name or "").strip()
    return f"{prefix}_{name}" if name else prefix


def write_trial_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


class TrajectoryBuilder:
    def __init__(self, task_id: str, trial_num: int, model: str):
        self.run_id = f"{task_id}-trial{trial_num:03d}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.started_at = datetime.now().isoformat()
        self.task_id = task_id
        self.trial_num = trial_num
        self.model = model
        self.events: list[dict[str, Any]] = []
        self._index = 0

    def add_event(
        self,
        phase: str,
        action: str,
        status: str,
        duration_ms: float,
        payload: dict[str, Any] | None = None,
    ) -> None:
        self._index += 1
        event = {
            "index": self._index,
            "timestamp": datetime.now().isoformat(),
            "phase": phase,
            "action": action,
            "status": status,
            "duration_ms": round(duration_ms, 2),
        }
        if payload:
            event["payload"] = payload
        self.events.append(event)

    def build(self, final_metrics: dict[str, Any], artifacts: dict[str, str]) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "trajectory_kind": TRAJECTORY_KIND,
            "run": {
                "run_id": self.run_id,
                "model": self.model,
                "experiment": "code_repo-skill_evaluation",
                "started_at": self.started_at,
                "ended_at": datetime.now().isoformat(),
            },
            "task": {
                "task_id": self.task_id,
                "trial": self.trial_num,
            },
            "events": self.events,
            "final_metrics": final_metrics,
            "artifacts": artifacts,
        }
