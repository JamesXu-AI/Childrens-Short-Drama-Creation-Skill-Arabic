from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(
    0,
    str(REPOSITORY_ROOT / "skills/direct-production-design/scripts"),
)

import build_initial_production_design as builder  # noqa: E402
from build_initial_production_design import (  # noqa: E402
    CANDIDATE_RETRY_POLICY,
    InitialProductionDesignError,
    _apply_generated_visual_decisions,
    _candidate_entry_for_job,
    _candidate_session_relative_root,
    _committed_cleanup_root,
    _empty_candidate_state,
    _finish_committed_publish_cleanup,
    _jobs_from_model_plan,
    _load_candidate_state,
    _parse_generated_visual_rejections,
    _publish_asset_transaction,
    _record_generation_failed,
    _record_generation_started,
    _record_generation_succeeded,
    _recover_publish_transaction,
    _require_codex_semantic_decisions,
    _semantic_reuse_review,
    _uncatalogued_exact_path_matches,
    _write_candidate_state,
)
from production_design.contract import (  # noqa: E402
    render_generation_prompt,
    validate_generation_prompt_text,
)

from arabic_short_drama.core.contract_ids import (  # noqa: E402
    PRODUCTION_DESIGN_ASSETS_CONTRACT,
)

WHITE = (
    "Seamless pure-white (#FFFFFF) studio backdrop; no environment, horizon, "
    "floor line, texture, gradient, tint, or background cast shadow."
)


def _prop_prompt() -> dict[str, object]:
    return {
        "intent_en": "Create one reusable crown.",
        "subject_en": "One rounded woven crown with nine soft feathers.",
        "background_en": WHITE,
        "composition_en": "One centered complete three-quarter product view.",
        "continuity": {
            "reference_asset_ids": [],
            "locks_en": ["Preserve one band and exactly nine feathers."],
        },
        "style_en": "3D Healing Animation",
        "exclusions_en": [
            "No text, subtitles, or typography.",
            "No logos or brand marks.",
            "No watermarks.",
            "No duplicate, cloned, or repeated props.",
        ],
    }


def _count_authority(
    *, subject: str = "wings", count: int = 2
) -> dict[str, object]:
    return {
        "subject_en": subject,
        "count": count,
        "provenance": {
            "source_task_path": "workspace/tasks/bee-story",
            "source_path": "story.md",
            "exact_quote": f"The bee has exactly {count} {subject}.",
        },
    }


class AssetReuseAndStyleTests(unittest.TestCase):
    def test_provider_prompt_preserves_model_authored_fields(self) -> None:
        rendered = render_generation_prompt(_prop_prompt())
        validated = validate_generation_prompt_text(rendered, asset_type="prop")
        payload = json.loads(validated)

        self.assertEqual(payload, _prop_prompt())
        self.assertNotIn("style_execution_en", payload)
        self.assertNotIn("style_medium_exclusions_en", payload)

    def test_generated_visual_rejection_parser_only_accepts_current_classes(
        self,
    ) -> None:
        for invalid in (
            "asset=old unclassified reason",
            "asset=unknown_class:reason",
            "asset=visible_defect:",
            "=visible_defect:reason",
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(InitialProductionDesignError):
                    _parse_generated_visual_rejections([invalid])

        parsed = _parse_generated_visual_rejections(
            [
                "one=visible_defect:duplicate subject in the background",
                "two=prompt_mismatch:two-tone wing color is wrong in a "
                "three-quarter 3D 4K 1080p render",
                "three=prompt_mismatch:the hidden watermark behind the "
                "7-year-old character must be removed",
                "four=visible_defect:occluded logo and text artifact",
                "five=visible_defect:  原样保留拒图理由  ",
            ]
        )

        self.assertEqual(parsed["one"]["classification"], "visible_defect")
        self.assertEqual(parsed["three"]["classification"], "prompt_mismatch")
        self.assertEqual(parsed["five"]["detail"], "  原样保留拒图理由  ")

    def test_general_rejections_preserve_free_text_without_semantic_judgment(
        self,
    ) -> None:
        character_job = {"asset_id": "hero", "kind": "character"}
        ensemble_job = {
            "asset_id": "night-patrol",
            "kind": "ensemble_roster",
            "group_role_type_en": "night patrol insects",
            "allowed_member_types_en": ["firefly", "red beetle"],
        }
        model_classified_details = (
            (character_job, "visible_defect", "four wings are visible"),
            (character_job, "prompt_mismatch", "the wing count is wrong"),
            (character_job, "prompt_mismatch", "all wings must be visible"),
            (character_job, "prompt_mismatch", "all the wings must be visible"),
            (
                character_job,
                "prompt_mismatch",
                "Basma's wings are wrong in quantity",
            ),
            (character_job, "prompt_mismatch", "wing cardinality is incorrect"),
            (character_job, "visible_defect", "leg topology cannot be verified"),
            (character_job, "visible_defect", "two wing colors are wrong"),
            (character_job, "visible_defect", "the wing logo model number is 7"),
            (character_job, "prompt_mismatch", "7-year-old appearance mismatch"),
            (
                character_job,
                "visible_defect",
                "two-tone three-quarter 2D 3D 4K 1080p render mismatch",
            ),
            (ensemble_job, "prompt_mismatch", "six fireflies are visible"),
            (
                ensemble_job,
                "prompt_mismatch",
                "all night patrol insects must be visible",
            ),
            (
                ensemble_job,
                "visible_defect",
                "night patrol insects overlap one another",
            ),
            (
                ensemble_job,
                "prompt_mismatch",
                "the night-patrol-insects headcount is wrong",
            ),
            (ensemble_job, "visible_defect", "成员互相遮挡"),
            (ensemble_job, "prompt_mismatch", "全员必须可见"),
            (ensemble_job, "prompt_mismatch", "救援鸟缺员"),
            (ensemble_job, "prompt_mismatch", "救援鸟没有全部出镜"),
        )
        for job, classification, detail in model_classified_details:
            with self.subTest(detail=detail):
                raw = _parse_generated_visual_rejections(
                    [f"{job['asset_id']}={classification}:{detail}"]
                )[job["asset_id"]]
                evidence = builder._canonical_user_rejection(job, raw)
                self.assertEqual(evidence["classification"], classification)
                self.assertEqual(evidence["detail"], detail)
                self.assertIsNone(evidence["resolved_authority"])

        untrimmed = "  大模型已经判断：四片翅膀可见  "
        evidence = builder._canonical_user_rejection(
            character_job,
            {"classification": "visible_defect", "detail": untrimmed},
        )
        self.assertEqual(evidence["detail"], untrimmed)
        with self.assertRaisesRegex(
            InitialProductionDesignError, "requires a detail"
        ):
            builder._canonical_user_rejection(
                character_job,
                {"classification": "visible_defect", "detail": " \t "},
            )

    def test_jobs_and_reuse_semantics_carry_only_explicit_count_authority(
        self,
    ) -> None:
        authority = _count_authority()
        prompt = _prop_prompt()
        prompt["verified_exact_counts"] = [authority]
        character = {
            "type": "character",
            "entity_id": "bee-hero",
            "description_en": "A reusable bee hero identity.",
            "actor_profile": {
                "name_en": "Bee Hero",
                "screen_presence_en": "Warm and readable.",
            },
            "media_path": "workspace/assets/characters/bee-hero.png",
            "generation_prompt": prompt,
            "verified_exact_counts": [authority],
        }
        without_authority = {
            **character,
            "entity_id": "bee-friend",
            "media_path": "workspace/assets/characters/bee-friend.png",
            "generation_prompt": _prop_prompt(),
        }
        without_authority.pop("verified_exact_counts")
        plan = {
            "characters": [character, without_authority],
            "ensemble_rosters": [],
            "props": [],
            "costumes": [],
            "locations": [],
        }

        jobs = _jobs_from_model_plan(plan)

        self.assertEqual(jobs[0]["verified_exact_counts"], [authority])
        self.assertNotIn("verified_exact_counts", jobs[1])
        self.assertEqual(jobs[0]["target_asset"], character)
        self.assertEqual(
            jobs[0]["target_asset"]["verified_exact_counts"], [authority]
        )
        self.assertIn('"verified_exact_counts"', jobs[0]["prompt"])
        self.assertNotIn('"verified_exact_counts"', jobs[1]["prompt"])
        self.assertEqual(jobs[0]["generation_mode"], "parallel")

    def test_dependency_graph_parallelizes_roots_and_serializes_state_chains(
        self,
    ) -> None:
        jobs = [
            {
                "asset_id": "lantern-unlit",
                "kind": "prop",
                "depends_on": [],
            },
            {
                "asset_id": "crown-clean",
                "kind": "prop",
                "depends_on": [],
            },
            {
                "asset_id": "lantern-lit",
                "kind": "prop",
                "depends_on": ["lantern-unlit"],
            },
            {
                "asset_id": "crown-broken",
                "kind": "prop",
                "depends_on": ["crown-clean"],
            },
        ]
        root_barrier = threading.Barrier(2)
        lock = threading.Lock()
        started: list[str] = []
        finished: set[str] = set()

        def fake_generate(
            _root: Path,
            job: dict[str, object],
            _timeout: int,
            **kwargs: object,
        ) -> dict[str, str]:
            asset_id = str(job["asset_id"])
            with lock:
                started.append(asset_id)
            if not job["depends_on"]:
                root_barrier.wait(timeout=2)
            input_by_asset = kwargs["input_by_asset"]
            with lock:
                self.assertTrue(set(job["depends_on"]).issubset(finished))
                self.assertTrue(
                    set(job["depends_on"]).issubset(input_by_asset)
                )
                finished.add(asset_id)
            return {
                "path": f"workspace/assets/props/{asset_id}.png",
                "uri": f"https://example.com/{asset_id}.png",
            }

        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(
            builder, "_generate_job", side_effect=fake_generate
        ):
            completed = builder._run_dependency_graph(
                Path(temporary),
                jobs,
                reusable={},
                timeout=30,
                max_workers=4,
            )

        self.assertEqual(set(started[:2]), {"lantern-unlit", "crown-clean"})
        self.assertEqual(
            set(started[2:]), {"lantern-lit", "crown-broken"}
        )
        self.assertEqual(set(completed), {job["asset_id"] for job in jobs})

    def test_semantic_reuse_review_supports_cross_id_candidates_without_images(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "runtime" / "task"
            task_root.mkdir(parents=True)
            media = (
                repository_root / "workspace" / "assets" / "library" / "old-crown.png"
            )
            media.parent.mkdir(parents=True)
            media.write_bytes(b"existing-media")
            catalog = {
                "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                "path_resolution": "repository_root_relative",
                "assets": {
                    "old-crown": {
                        "type": "prop",
                        "description_en": "A soft ceremonial crown.",
                        "generation_prompt_en": render_generation_prompt(
                            _prop_prompt()
                        ),
                        "visual": {
                            "path": "workspace/assets/library/old-crown.png",
                            "uri": "https://example.com/old-crown.png",
                        },
                    }
                },
            }
            (repository_root / "workspace" / "assets" / "assets.json").write_text(
                json.dumps(catalog), encoding="utf-8"
            )
            jobs = [
                {
                    "asset_id": "new-crown",
                    "kind": "prop",
                    "target_asset": {
                        "type": "prop",
                        "asset_id": "new-crown",
                        "description_en": "A softly rounded ceremonial crown.",
                        "media_path": "workspace/assets/props/new-crown.png",
                        "generation_prompt": _prop_prompt(),
                    },
                    "prompt": render_generation_prompt(_prop_prompt()),
                    "relative_path": Path("workspace/assets/props/new-crown.png"),
                    "references": [],
                    "depends_on": [],
                }
            ]

            review = _semantic_reuse_review(
                task_root,
                jobs,
                force_regenerate=set(),
                repository_root=repository_root,
            )

        self.assertEqual(review[0]["target_asset_id"], "new-crown")
        self.assertEqual(
            review[0]["existing_candidates"][0]["source_asset_id"],
            "old-crown",
        )
        self.assertEqual(
            review[0]["existing_candidates"][0]["source_asset"]["description_en"],
            "A soft ceremonial crown.",
        )
        self.assertEqual(
            review[0]["target_asset"]["asset_id"],
            "new-crown",
        )
        self.assertNotIn("existing_media_path", review[0]["existing_candidates"][0])
        self.assertNotIn("current_generation_prompt", review[0])
        _require_codex_semantic_decisions(
            review,
            codex_reuse={"new-crown": "old-crown"},
            codex_regenerate_visual=set(),
        )
        with self.assertRaises(InitialProductionDesignError):
            _require_codex_semantic_decisions(
                review,
                codex_reuse={},
                codex_regenerate_visual=set(),
            )

    def test_partial_generated_visual_acceptance_only_updates_recoverable_state(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "crown-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            review_relative_path = (
                session_relative_root
                / "candidates"
                / "prop"
                / "new-crown"
                / "attempt-001.png"
            )
            review_path = repository_root / review_relative_path
            review_path.parent.mkdir(parents=True)
            review_path.write_bytes(b"reviewed-image")
            jobs = [
                {
                    "asset_id": "new-crown",
                    "kind": "prop",
                    "relative_path": Path("workspace/assets/props/new-crown.png"),
                    "prompt": render_generation_prompt(_prop_prompt()),
                }
            ]
            state = _empty_candidate_state(task_root, repository_root)
            entry = _candidate_entry_for_job(
                jobs[0], attempt_count=1, status="pending_review"
            )
            entry["candidate"] = {
                "review_media_path": review_relative_path.as_posix(),
                "source_uri": "https://example.com/generated/new-crown.png",
            }
            state["assets"]["new-crown"] = entry
            final_path = (
                repository_root / "workspace" / "assets" / "props" / "new-crown.png"
            )
            self.assertFalse(final_path.exists())

            _apply_generated_visual_decisions(
                state=state,
                jobs=jobs,
                accepted={"new-crown"},
                rejected={},
                regenerate=set(),
                repository_root=repository_root,
                session_relative_root=session_relative_root,
            )
            _write_candidate_state(task_root, repository_root, state)
            recovered = _load_candidate_state(task_root, repository_root)

            self.assertTrue(review_path.is_file())
            self.assertFalse(final_path.exists())
            self.assertEqual(recovered["assets"]["new-crown"]["status"], "accepted")
            self.assertEqual(
                recovered["assets"]["new-crown"]["candidate"]["source_uri"],
                "https://example.com/generated/new-crown.png",
            )
            self.assertRegex(
                recovered["assets"]["new-crown"]["prompt_sha256"],
                r"^[0-9a-f]{64}$",
            )

            _apply_generated_visual_decisions(
                state=recovered,
                jobs=jobs,
                accepted={"new-crown"},
                rejected={},
                regenerate=set(),
                repository_root=repository_root,
                session_relative_root=session_relative_root,
            )
            self.assertEqual(
                recovered["assets"]["new-crown"]["status"], "accepted"
            )

    def test_generated_visual_rejection_replay_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "crown-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            review_relative_path = (
                session_relative_root
                / "candidates"
                / "prop"
                / "new-crown"
                / "attempt-001.png"
            )
            review_path = repository_root / review_relative_path
            review_path.parent.mkdir(parents=True)
            review_path.write_bytes(b"reviewed-image")
            job = {
                "asset_id": "new-crown",
                "kind": "prop",
                "relative_path": Path("workspace/assets/props/new-crown.png"),
                "prompt": render_generation_prompt(_prop_prompt()),
            }
            state = _empty_candidate_state(task_root, repository_root)
            entry = _candidate_entry_for_job(
                job, attempt_count=1, status="pending_review"
            )
            entry["candidate"] = {
                "review_media_path": review_relative_path.as_posix(),
                "source_uri": "https://example.com/generated/new-crown.png",
            }
            state["assets"]["new-crown"] = entry
            rejection = _parse_generated_visual_rejections(
                ["new-crown=visible_defect:fused crown outline"]
            )

            for _ in range(2):
                _apply_generated_visual_decisions(
                    state=state,
                    jobs=[job],
                    accepted=set(),
                    rejected=rejection,
                    regenerate=set(),
                    repository_root=repository_root,
                    session_relative_root=session_relative_root,
                )

            self.assertEqual(state["assets"]["new-crown"]["status"], "retry_required")
            self.assertEqual(
                len(state["assets"]["new-crown"]["rejected_candidates"]), 1
            )

    def test_verified_exact_count_rejection_resolves_and_archives_authority(
        self,
    ) -> None:
        authority = _count_authority()
        job = {
            "asset_id": "bee-hero",
            "kind": "character",
            "relative_path": Path("workspace/assets/characters/bee-hero.png"),
            "prompt": render_generation_prompt(_prop_prompt()),
            "verified_exact_counts": [authority],
        }
        exact = _parse_generated_visual_rejections(
            ["bee-hero=verified_exact_count: WINGS "]
        )["bee-hero"]
        with self.assertRaisesRegex(
            InitialProductionDesignError, "no verified_exact_counts authority"
        ):
            builder._canonical_user_rejection(
                {
                    key: value
                    for key, value in job.items()
                    if key != "verified_exact_counts"
                },
                exact,
            )
        with self.assertRaisesRegex(
            InitialProductionDesignError, "does not exactly resolve"
        ):
            builder._canonical_user_rejection(
                job,
                {
                    "classification": "verified_exact_count",
                    "detail": "legs",
                },
            )

        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "bee-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            review_relative_path = (
                session_relative_root
                / "candidates"
                / "character"
                / "bee-hero"
                / "attempt-001.png"
            )
            review_path = repository_root / review_relative_path
            review_path.parent.mkdir(parents=True)
            review_path.write_bytes(b"four-wing-candidate")
            state = _empty_candidate_state(task_root, repository_root)
            entry = _candidate_entry_for_job(
                job, attempt_count=1, status="pending_review"
            )
            entry["candidate"] = {
                "review_media_path": review_relative_path.as_posix(),
                "source_uri": "https://example.com/four-wing-bee.png",
            }
            state["assets"]["bee-hero"] = entry

            _apply_generated_visual_decisions(
                state=state,
                jobs=[job],
                accepted=set(),
                rejected={"bee-hero": exact},
                regenerate=set(),
                repository_root=repository_root,
                session_relative_root=session_relative_root,
            )
            _write_candidate_state(task_root, repository_root, state)
            recovered = _load_candidate_state(task_root, repository_root)

            self.assertEqual(
                recovered["assets"]["bee-hero"]["status"],
                "retry_required",
            )
            rejection = recovered["assets"]["bee-hero"]["rejected_candidates"][0]
            self.assertEqual(rejection["classification"], "verified_exact_count")
            self.assertEqual(rejection["detail"], "wings")
            self.assertEqual(rejection["resolved_authority"], authority)
            self.assertNotIn("reason", rejection)
            self.assertFalse(review_path.exists())
            self.assertTrue(
                (repository_root / rejection["review_media_path"]).is_file()
            )

    def test_second_rejection_escalates_without_automatic_generation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "crown-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            job = {
                "asset_id": "new-crown",
                "kind": "prop",
                "relative_path": Path("workspace/assets/props/new-crown.png"),
                "prompt": render_generation_prompt(_prop_prompt()),
            }
            state = _empty_candidate_state(task_root, repository_root)
            first_relative = (
                session_relative_root
                / "candidates"
                / "prop"
                / "new-crown"
                / "attempt-001.png"
            )
            first = repository_root / first_relative
            first.parent.mkdir(parents=True)
            first.write_bytes(b"first")
            entry = _candidate_entry_for_job(
                job, attempt_count=1, status="pending_review"
            )
            entry["candidate"] = {
                "review_media_path": first_relative.as_posix(),
                "source_uri": "https://example.com/first.png",
            }
            state["assets"]["new-crown"] = entry
            first_rejection = _parse_generated_visual_rejections(
                ["new-crown=visible_defect:visible duplicate crown outline"]
            )

            with self.assertRaisesRegex(
                InitialProductionDesignError, "contradictory lifecycle decisions"
            ):
                _apply_generated_visual_decisions(
                    state=state,
                    jobs=[job],
                    accepted=set(),
                    rejected=first_rejection,
                    regenerate={"new-crown"},
                    repository_root=repository_root,
                    session_relative_root=session_relative_root,
                )
            self.assertTrue(first.is_file())
            self.assertEqual(state["assets"]["new-crown"]["status"], "pending_review")

            _apply_generated_visual_decisions(
                state=state,
                jobs=[job],
                accepted=set(),
                rejected=first_rejection,
                regenerate=set(),
                repository_root=repository_root,
                session_relative_root=session_relative_root,
            )
            _apply_generated_visual_decisions(
                state=state,
                jobs=[job],
                accepted=set(),
                rejected={},
                regenerate={"new-crown"},
                repository_root=repository_root,
                session_relative_root=session_relative_root,
            )
            second_relative = _record_generation_started(
                root=task_root,
                repository_root=repository_root,
                session_relative_root=session_relative_root,
                state=state,
                job=job,
            )
            second = repository_root / second_relative
            second.parent.mkdir(parents=True, exist_ok=True)
            second.write_bytes(b"second")
            _record_generation_succeeded(
                root=task_root,
                repository_root=repository_root,
                session_relative_root=session_relative_root,
                state=state,
                asset_id="new-crown",
                visual={
                    "path": second_relative.as_posix(),
                    "uri": "https://example.com/second.png",
                },
            )
            _apply_generated_visual_decisions(
                state=state,
                jobs=[job],
                accepted=set(),
                rejected=_parse_generated_visual_rejections(
                    [
                        "new-crown=prompt_mismatch:"
                        "the crown identity mismatch remains"
                    ]
                ),
                regenerate=set(),
                repository_root=repository_root,
                session_relative_root=session_relative_root,
            )

            self.assertEqual(
                state["assets"]["new-crown"]["status"],
                "authority_review_required",
            )
            self.assertEqual(
                state["assets"]["new-crown"]["attempt_count"],
                CANDIDATE_RETRY_POLICY["max_generation_attempts"],
            )
            self.assertEqual(
                [
                    rejection["classification"]
                    for rejection in state["assets"]["new-crown"][
                        "rejected_candidates"
                    ]
                ],
                ["visible_defect", "prompt_mismatch"],
            )
            with self.assertRaises(InitialProductionDesignError):
                _apply_generated_visual_decisions(
                    state=state,
                    jobs=[job],
                    accepted=set(),
                    rejected={},
                    regenerate={"new-crown"},
                    repository_root=repository_root,
                    session_relative_root=session_relative_root,
                )

    def test_second_provider_failure_requires_authority_review(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "crown-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            job = {
                "asset_id": "new-crown",
                "kind": "prop",
                "relative_path": Path("workspace/assets/props/new-crown.png"),
                "prompt": render_generation_prompt(_prop_prompt()),
            }
            state = _empty_candidate_state(task_root, repository_root)
            state["assets"]["new-crown"] = _candidate_entry_for_job(
                job, attempt_count=1, status="retry_required"
            )

            _record_generation_started(
                root=task_root,
                repository_root=repository_root,
                session_relative_root=session_relative_root,
                state=state,
                job=job,
            )
            _record_generation_failed(
                root=task_root,
                repository_root=repository_root,
                session_relative_root=session_relative_root,
                state=state,
                asset_id="new-crown",
                error=RuntimeError("provider failed again"),
            )

            self.assertEqual(state["assets"]["new-crown"]["attempt_count"], 2)
            self.assertEqual(
                state["assets"]["new-crown"]["status"],
                "authority_review_required",
            )
            self.assertEqual(
                state["assets"]["new-crown"]["authority_review_reason"],
                "generation retry budget exhausted",
            )

    def test_publication_failure_restores_all_media_catalog_and_state(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "crown-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            session_root = repository_root / session_relative_root
            staged_one = session_root / "candidates" / "prop" / "one.png"
            staged_two = session_root / "candidates" / "prop" / "two.png"
            staged_one.parent.mkdir(parents=True)
            staged_one.write_bytes(b"new-one")
            staged_two.write_bytes(b"new-two")
            state_marker = session_root / "state.json"
            state_marker.write_text("candidate-state", encoding="utf-8")
            final_one = repository_root / "workspace/assets/props/one.png"
            final_two = repository_root / "workspace/assets/props/two.png"
            final_one.parent.mkdir(parents=True)
            final_one.write_bytes(b"old-one")
            final_two.write_bytes(b"old-two")
            catalog_path = repository_root / "workspace/assets/assets.json"
            old_catalog = {
                "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                "path_resolution": "repository_root_relative",
                "assets": {"old": {"type": "prop"}},
            }
            catalog_path.write_text(json.dumps(old_catalog), encoding="utf-8")
            new_catalog = {
                "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                "path_resolution": "repository_root_relative",
                "assets": {"new": {"type": "prop"}},
            }
            failed_once = False

            def fail_catalog_commit_once(source: Path, target: Path) -> None:
                nonlocal failed_once
                if (
                    not failed_once
                    and source.name == "assets.json.ready"
                    and target == catalog_path
                ):
                    failed_once = True
                    raise OSError("simulated catalog commit failure")
                source.replace(target)

            with mock.patch.object(
                builder, "_replace_path", side_effect=fail_catalog_commit_once
            ):
                with self.assertRaisesRegex(
                    InitialProductionDesignError, "rolled back"
                ):
                    _publish_asset_transaction(
                        repository_root=repository_root,
                        session_relative_root=session_relative_root,
                        catalog=new_catalog,
                        staged_visuals={
                            "one": {
                                "staged_path": staged_one.relative_to(
                                    repository_root
                                ).as_posix(),
                                "final_path": final_one.relative_to(
                                    repository_root
                                ).as_posix(),
                            },
                            "two": {
                                "staged_path": staged_two.relative_to(
                                    repository_root
                                ).as_posix(),
                                "final_path": final_two.relative_to(
                                    repository_root
                                ).as_posix(),
                            },
                        },
                    )

            self.assertEqual(staged_one.read_bytes(), b"new-one")
            self.assertEqual(staged_two.read_bytes(), b"new-two")
            self.assertEqual(final_one.read_bytes(), b"old-one")
            self.assertEqual(final_two.read_bytes(), b"old-two")
            self.assertEqual(
                json.loads(catalog_path.read_text(encoding="utf-8")), old_catalog
            )
            self.assertEqual(
                state_marker.read_text(encoding="utf-8"), "candidate-state"
            )

    def test_catalog_ready_write_failure_is_rolled_back_and_not_left_stuck(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "crown-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            session_root = repository_root / session_relative_root
            staged = session_root / "candidates" / "prop" / "one.png"
            staged.parent.mkdir(parents=True)
            staged.write_bytes(b"accepted-one")
            final = repository_root / "workspace/assets/props/one.png"
            catalog = {
                "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                "path_resolution": "repository_root_relative",
                "assets": {"one": {"type": "prop"}},
            }
            original_write = builder.write_json_atomic

            def fail_ready_write(path: Path, value: object) -> None:
                if Path(path).name == "assets.json.ready":
                    raise OSError("simulated ready-catalog write failure")
                original_write(path, value)

            with mock.patch.object(
                builder, "write_json_atomic", side_effect=fail_ready_write
            ):
                with self.assertRaisesRegex(
                    InitialProductionDesignError, "rolled back"
                ):
                    _publish_asset_transaction(
                        repository_root=repository_root,
                        session_relative_root=session_relative_root,
                        catalog=catalog,
                        staged_visuals={
                            "one": {
                                "staged_path": staged.relative_to(
                                    repository_root
                                ).as_posix(),
                                "final_path": final.relative_to(
                                    repository_root
                                ).as_posix(),
                            }
                        },
                    )

            self.assertTrue(staged.is_file())
            self.assertFalse(final.exists())
            self.assertFalse((session_root / ".publish-transaction").exists())

    def test_interrupted_publication_is_automatically_recovered(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "crown-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            session_root = repository_root / session_relative_root
            staged = session_root / "candidates" / "prop" / "one.png"
            staged.parent.mkdir(parents=True)
            staged.write_bytes(b"accepted-one")
            final = repository_root / "workspace/assets/props/one.png"
            catalog_path = repository_root / "workspace/assets/assets.json"
            catalog = {
                "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                "path_resolution": "repository_root_relative",
                "assets": {"one": {"type": "prop"}},
            }

            def interrupt_catalog_commit(source: Path, target: Path) -> None:
                if source.name == "assets.json.ready" and target == catalog_path:
                    raise KeyboardInterrupt("simulated process interruption")
                source.replace(target)

            with mock.patch.object(
                builder, "_replace_path", side_effect=interrupt_catalog_commit
            ):
                with self.assertRaises(KeyboardInterrupt):
                    _publish_asset_transaction(
                        repository_root=repository_root,
                        session_relative_root=session_relative_root,
                        catalog=catalog,
                        staged_visuals={
                            "one": {
                                "staged_path": staged.relative_to(
                                    repository_root
                                ).as_posix(),
                                "final_path": final.relative_to(
                                    repository_root
                                ).as_posix(),
                            }
                        },
                    )

            self.assertTrue((session_root / ".publish-transaction").is_dir())
            self.assertTrue(final.is_file())
            self.assertFalse(staged.exists())

            self.assertTrue(
                _recover_publish_transaction(
                    repository_root=repository_root,
                    session_relative_root=session_relative_root,
                )
            )
            self.assertEqual(staged.read_bytes(), b"accepted-one")
            self.assertFalse(final.exists())
            self.assertFalse(catalog_path.exists())
            self.assertFalse((session_root / ".publish-transaction").exists())

    def test_committed_cleanup_failure_is_reported_and_retried(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "crown-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            session_root = repository_root / session_relative_root
            cleanup_root = _committed_cleanup_root(session_root)
            staged = session_root / "candidates" / "prop" / "one.png"
            staged.parent.mkdir(parents=True)
            staged.write_bytes(b"accepted-one")
            final = repository_root / "workspace/assets/props/one.png"
            catalog = {
                "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                "path_resolution": "repository_root_relative",
                "assets": {"one": {"type": "prop"}},
            }
            original_rmtree = builder.shutil.rmtree

            def fail_committed_cleanup(
                path: Path, *args: object, **kwargs: object
            ) -> None:
                if Path(path) == cleanup_root:
                    raise OSError("simulated committed cleanup failure")
                original_rmtree(path, *args, **kwargs)

            with mock.patch.object(
                builder.shutil, "rmtree", side_effect=fail_committed_cleanup
            ):
                with self.assertRaisesRegex(
                    InitialProductionDesignError, "cleanup is pending"
                ):
                    _publish_asset_transaction(
                        repository_root=repository_root,
                        session_relative_root=session_relative_root,
                        catalog=catalog,
                        staged_visuals={
                            "one": {
                                "staged_path": staged.relative_to(
                                    repository_root
                                ).as_posix(),
                                "final_path": final.relative_to(
                                    repository_root
                                ).as_posix(),
                            }
                        },
                    )

            self.assertEqual(final.read_bytes(), b"accepted-one")
            self.assertTrue(cleanup_root.is_dir())
            self.assertFalse(session_root.exists())
            self.assertTrue(
                _finish_committed_publish_cleanup(
                    repository_root=repository_root,
                    session_relative_root=session_relative_root,
                )
            )
            self.assertFalse(cleanup_root.exists())

    def test_successful_publication_commits_media_and_catalog_then_cleans_state(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "workspace" / "tasks" / "crown-story"
            task_root.mkdir(parents=True)
            session_relative_root = _candidate_session_relative_root(
                task_root, repository_root
            )
            session_root = repository_root / session_relative_root
            staged = session_root / "candidates" / "prop" / "one.png"
            staged.parent.mkdir(parents=True)
            staged.write_bytes(b"accepted-one")
            (session_root / "state.json").write_text(
                "candidate-state", encoding="utf-8"
            )
            final = repository_root / "workspace/assets/props/one.png"
            catalog = {
                "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                "path_resolution": "repository_root_relative",
                "assets": {"one": {"type": "prop"}},
            }

            _publish_asset_transaction(
                repository_root=repository_root,
                session_relative_root=session_relative_root,
                catalog=catalog,
                staged_visuals={
                    "one": {
                        "staged_path": staged.relative_to(repository_root).as_posix(),
                        "final_path": final.relative_to(repository_root).as_posix(),
                    }
                },
            )

            self.assertEqual(final.read_bytes(), b"accepted-one")
            self.assertEqual(
                json.loads(
                    (repository_root / "workspace/assets/assets.json").read_text(
                        encoding="utf-8"
                    )
                ),
                catalog,
            )
            self.assertFalse(session_root.exists())

    def test_exact_library_media_missing_from_catalog_is_exposed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository_root = Path(temporary)
            task_root = repository_root / "runtime" / "task"
            task_root.mkdir(parents=True)
            existing = (
                repository_root
                / "workspace"
                / "assets"
                / "costumes"
                / "elephant-wounded"
                / "image.png"
            )
            existing.parent.mkdir(parents=True)
            existing.write_bytes(b"existing-injured-elephant")
            catalog = {
                "contract": PRODUCTION_DESIGN_ASSETS_CONTRACT,
                "path_resolution": "repository_root_relative",
                "assets": {},
            }
            (repository_root / "workspace" / "assets" / "assets.json").write_text(
                json.dumps(catalog), encoding="utf-8"
            )
            jobs = [
                {
                    "asset_id": "costume-elephant-wounded",
                    "kind": "costume",
                    "relative_path": Path(
                        "workspace/assets/costumes/elephant-wounded/image.png"
                    ),
                }
            ]

            matches = _uncatalogued_exact_path_matches(
                task_root,
                jobs,
                repository_root=repository_root,
            )

        self.assertEqual(
            matches,
            [
                {
                    "target_asset_id": "costume-elephant-wounded",
                    "asset_type": "costume",
                    "existing_media_path": (
                        "workspace/assets/costumes/elephant-wounded/image.png"
                    ),
                    "required_catalog_path": "workspace/assets/assets.json",
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
