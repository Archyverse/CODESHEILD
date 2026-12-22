"""Read validated experiment reports without importing training libraries in the server."""

import json
import logging
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

from .config import ROOT

log = logging.getLogger(__name__)
REPORT_DIR = ROOT / "ml/reports/experiments"


class ReportModel(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)


class ClassMetrics(ReportModel):
    precision: float = Field(ge=0, le=1)
    recall: float = Field(ge=0, le=1)
    f1: float = Field(alias="f1-score", ge=0, le=1)
    support: float = Field(ge=0)


class Metrics(ReportModel):
    accuracy: float = Field(ge=0, le=1)
    macro_precision: float = Field(ge=0, le=1)
    macro_recall: float = Field(ge=0, le=1)
    macro_f1: float = Field(ge=0, le=1)
    false_positive_rate: float | None = Field(ge=0, le=1)
    confusion_matrix: list[list[int]]
    label_order: list[str]
    per_class: dict[str, ClassMetrics]
    sample_count: int = Field(gt=0)

    @model_validator(mode="after")
    def matrix_matches_labels(self):
        n = len(self.label_order)
        if len(self.confusion_matrix) != n or any(len(row) != n for row in self.confusion_matrix):
            raise ValueError("Confusion matrix must match label order")
        if any(x < 0 for row in self.confusion_matrix for x in row):
            raise ValueError("Negative matrix count")
        if sum(map(sum, self.confusion_matrix)) != self.sample_count:
            raise ValueError("Confusion counts differ from sample count")
        return self


class Dataset(ReportModel):
    fingerprint: str
    total_records: int = Field(gt=0)
    group_count: int = Field(gt=0)
    splits: dict[str, int]
    labels: dict[str, int]
    languages: dict[str, int]
    fixture_only: bool
    sources: list[str]


class ErrorExample(ReportModel):
    sample_id: str
    language: str
    actual: str
    predicted: str
    code: str


class Association(ReportModel):
    label: str
    terms: list[str]


class Epoch(ReportModel):
    epoch: float
    validation_loss: float
    validation_macro_f1: float = Field(ge=0, le=1)


class Experiment(ReportModel):
    schema_version: Literal[1]
    id: str
    name: str
    family: Literal["Classical ML", "Transformer"]
    created_at: datetime
    dataset: Dataset
    validation_macro_f1: float = Field(ge=0, le=1)
    test_metrics: Metrics
    training_seconds: float = Field(ge=0)
    model_size_bytes: int = Field(ge=0)
    mean_latency_ms: float = Field(ge=0)
    p95_latency_ms: float = Field(ge=0)
    errors: list[ErrorExample]
    feature_associations: list[Association]
    training_history: list[Epoch]
    selected_parameters: dict[str, JsonValue]


class ExperimentList(ReportModel):
    experiments: list[Experiment]
    warnings: list[str]


def experiments():
    reports, warnings = [], []
    if REPORT_DIR.exists():
        for path in sorted(REPORT_DIR.glob("*.json"))[:30]:
            try:
                if path.stat().st_size > 2_000_000:
                    raise ValueError("Report too large")
                report = Experiment.model_validate(json.loads(path.read_text()))
                reports.append(report.model_dump(mode="json", by_alias=True))
            except (OSError, ValueError, TypeError):
                log.warning("Could not read an experiment report", exc_info=True)
                warnings.append(
                    "An experiment report could not be loaded. Regenerate the report from the CLI."
                )
    return {"experiments": reports, "warnings": warnings}
