from pathlib import Path

from evaluations.schemas import EvaluationSuite

DATASET_DIR = Path(__file__).parent / "datasets"


def load_dataset(path: Path) -> EvaluationSuite:
    content = path.read_text(encoding="utf-8")
    return EvaluationSuite.model_validate_json(content)


def load_suite(suite_name: str) -> EvaluationSuite:
    supported_suites = {"smoke", "full", "regression"}
    if suite_name not in supported_suites:
        raise ValueError(f"Unsupported evaluation suite: {suite_name}")

    return load_dataset(DATASET_DIR / f"{suite_name}.json")
