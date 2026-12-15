# LeadIntel-AI

## Evaluation datasets

Generate the validated smoke, full, and regression datasets with
`uv run python -m evaluations.build_datasets`. This does not call an LLM.
The full suite currently contains 40 scenarios; load a suite with
`evaluations.loader.load_suite("smoke")`, `"full"`, or `"regression"`.