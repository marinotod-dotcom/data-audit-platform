"""
Moteur de scoring global : agrège les scores par dimension en un score
global, avec pondérations configurables, et fournit une interprétation.
"""
from typing import Dict, Optional
from app.core.config import settings


def compute_global_score(
    dimension_scores: Dict[str, float],
    weights: Optional[Dict[str, float]] = None,
) -> float:
    """Calcule le score global pondéré (0-100) à partir des scores par dimension."""
    weights = weights or settings.DEFAULT_WEIGHTS

    total_weight = sum(weights.get(dim, 0) for dim in dimension_scores)
    if total_weight == 0:
        return round(sum(dimension_scores.values()) / len(dimension_scores), 2)

    weighted_sum = sum(
        dimension_scores[dim] * weights.get(dim, 0) for dim in dimension_scores
    )
    return round(weighted_sum / total_weight, 2)


def interpret_score(score: float) -> str:
    """Retourne l'interprétation qualitative du score global."""
    for label, threshold in sorted(
        settings.SCORE_THRESHOLDS.items(), key=lambda x: -x[1]
    ):
        if score >= threshold:
            return label
    return "Critique"
