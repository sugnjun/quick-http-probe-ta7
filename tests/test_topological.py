"""依赖拓扑排序单元测试。"""

from __future__ import annotations

import unittest

from flowkit.errors import PipelineError
from flowkit.models import StageConfig
from flowkit.pipeline import topological_order


def stage(name: str, *dependencies: str) -> StageConfig:
    return StageConfig(name=name, type="noop", depends_on=dependencies)


class TopologicalOrderTests(unittest.TestCase):
    def test_declaration_order_is_preserved_when_no_dependencies(self) -> None:
        stages = (stage("a"), stage("b"), stage("c"))
        self.assertEqual(
            [item.name for item in topological_order(stages)], ["a", "b", "c"]
        )

    def test_dependencies_come_before_dependents(self) -> None:
        stages = (
            stage("third", "second"),
            stage("first"),
            stage("second", "first"),
        )
        ordered = [item.name for item in topological_order(stages)]
        self.assertEqual(ordered, ["first", "second", "third"])

    def test_deterministic_for_simultaneously_ready_stages(self) -> None:
        stages = (
            stage("d", "a"),
            stage("a"),
            stage("c", "a"),
            stage("b", "a"),
        )
        ordered = [item.name for item in topological_order(stages)]
        self.assertEqual(ordered, ["a", "d", "c", "b"])

    def test_empty_pipeline(self) -> None:
        self.assertEqual(topological_order(()), ())

    def test_rejects_unknown_dependency(self) -> None:
        with self.assertRaisesRegex(PipelineError, "不存在"):
            topological_order((stage("a", "missing"),))

    def test_rejects_self_dependency(self) -> None:
        with self.assertRaisesRegex(PipelineError, "不能依赖自身"):
            topological_order((stage("a", "a"),))

    def test_rejects_duplicate_dependency(self) -> None:
        with self.assertRaisesRegex(PipelineError, "不能重复"):
            topological_order((stage("a"), stage("b", "a", "a")))

    def test_rejects_cycle(self) -> None:
        with self.assertRaisesRegex(PipelineError, "循环依赖"):
            topological_order((stage("a", "b"), stage("b", "a")))

    def test_rejects_duplicate_stage_names(self) -> None:
        with self.assertRaisesRegex(PipelineError, "重复"):
            topological_order((stage("a"), stage("a")))

    def test_rejects_invalid_dependency_type(self) -> None:
        bad = StageConfig(name="a", type="noop", depends_on="b")  # type: ignore[arg-type]
        with self.assertRaisesRegex(PipelineError, "元组"):
            topological_order((bad,))


if __name__ == "__main__":
    unittest.main()
