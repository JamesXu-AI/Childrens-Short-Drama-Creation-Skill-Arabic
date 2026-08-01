"""Fixed registry and loader for department-owned workflow drivers."""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path

from arabic_short_drama.workflow.stage import StageDriver


class StageRegistryError(RuntimeError):
    """Raised when one declared department driver cannot be loaded safely."""


@dataclass(frozen=True)
class StageRegistration:
    stage_id: str
    driver_path: str
    class_name: str


STAGE_REGISTRATIONS = (
    StageRegistration(
        "screenplay",
        "skills/screenplay-writer/workflow.py",
        "ScreenplayStage",
    ),
    StageRegistration(
        "production-design",
        "skills/direct-production-design/workflow.py",
        "ProductionDesignStage",
    ),
    StageRegistration(
        "storyboard",
        "skills/previsualize-cinematography/workflow.py",
        "StoryboardStage",
    ),
    StageRegistration(
        "virtual-production",
        "skills/virtual-production/workflow.py",
        "VirtualProductionStage",
    ),
    StageRegistration(
        "picture-review",
        "skills/video-review/workflow.py",
        "PictureReviewStage",
    ),
    StageRegistration(
        "dubbing",
        "skills/dubbing/workflow.py",
        "DubbingStage",
    ),
    StageRegistration(
        "audio-review",
        "skills/video-review/workflow.py",
        "AudioReviewStage",
    ),
    StageRegistration(
        "finish-postproduction",
        "skills/finish-postproduction/workflow.py",
        "FinishPostproductionStage",
    ),
)

STAGE_IDS = tuple(item.stage_id for item in STAGE_REGISTRATIONS)


def load_stage_drivers(repository_root: Path) -> tuple[StageDriver, ...]:
    """Load only the explicitly registered department stage drivers."""

    root = repository_root.expanduser().resolve()
    drivers: list[StageDriver] = []
    for registration in STAGE_REGISTRATIONS:
        path = (root / registration.driver_path).resolve()
        try:
            path.relative_to(root)
        except ValueError as exc:
            raise StageRegistryError(
                f"Stage driver escapes the repository: {path}"
            ) from exc
        if not path.is_file():
            raise StageRegistryError(
                f"Missing {registration.stage_id} stage driver: {path}"
            )
        module_name = (
            "_arabic_short_drama_workflow_"
            + registration.stage_id.replace("-", "_")
        )
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise StageRegistryError(
                f"Cannot load {registration.stage_id} stage driver: {path}"
            )
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
            driver_type = getattr(module, registration.class_name)
            driver = driver_type()
        except Exception as exc:
            raise StageRegistryError(
                f"Invalid {registration.stage_id} stage driver: {path}: {exc}"
            ) from exc
        if driver.stage_id != registration.stage_id or not callable(
            getattr(driver, "assess", None)
        ):
            raise StageRegistryError(
                f"Stage driver contract mismatch for {registration.stage_id}: {path}"
            )
        drivers.append(driver)
    return tuple(drivers)
