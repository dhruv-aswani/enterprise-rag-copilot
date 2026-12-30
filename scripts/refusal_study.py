"""Compare known questions with unsupported questions sharing policy vocabulary."""

from run_eval import RAGEngine, evaluate_case, load_cases

from app.config import Settings

PROBES = (
    "Who can delete audit logs?",
    "How much does an audit log export cost?",
    "How long are payroll logs retained?",
    "What was the measured uptime last December?",
    "When was the Friday change freeze first introduced?",
    "What is the monthly API subscription price?",
)


def study():
    known = [c for c in load_cases() if not c["should_refuse"]]
    for threshold in (0.45, 0.60, 0.75, 0.90, 1.0):
        engine = RAGEngine(config=Settings(mode="extractive", top_k=4, refusal_threshold=threshold))
        passed = sum(evaluate_case(engine, case)["passed"] for case in known)
        misses = [q for q in PROBES if not engine.query(q)["refused"]]
        print(
            f"{threshold:.2f} | {passed}/{len(known)} supported cases pass | "
            f"{len(PROBES) - len(misses)}/{len(PROBES)} probes refused"
        )
        for question in misses:
            print("  Unexpected answer:", question)


if __name__ == "__main__":
    study()
