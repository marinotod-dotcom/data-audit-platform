"""Moteur d'audit de cohérence : applique le registre de règles métier."""
import pandas as pd
from app.rules.business_rules import ACTIVE_RULES
from app.models.audit import DimensionResult, Anomaly


def audit_consistency(df: pd.DataFrame) -> DimensionResult:
    total_rows = len(df)
    anomalies = []
    per_rule_violations = {name: 0 for name in ACTIVE_RULES}

    total_checks = total_rows * len(ACTIVE_RULES)
    total_violations = 0

    for idx, row in df.iterrows():
        for rule_name, rule_fn in ACTIVE_RULES.items():
            message = rule_fn(row)
            if message:
                total_violations += 1
                per_rule_violations[rule_name] += 1
                anomalies.append(Anomaly(
                    dimension="consistency", rule=rule_name, row_index=int(idx),
                    details={"message": message}, severity="high",
                ))

    score = round(100 * (total_checks - total_violations) / total_checks, 2) if total_checks else 100.0

    summary = {
        "rules_evaluated": list(ACTIVE_RULES.keys()),
        "total_checks": total_checks,
        "total_violations": total_violations,
        "violations_per_rule": per_rule_violations,
    }

    return DimensionResult(dimension="consistency", score=score, summary=summary, anomalies=anomalies)
