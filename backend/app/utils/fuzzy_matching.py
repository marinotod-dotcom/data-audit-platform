"""Utilitaire de détection de doublons flous via RapidFuzz."""
from typing import List, Tuple
from rapidfuzz import fuzz


def find_fuzzy_duplicates(
    values: List[Tuple[int, str]], threshold: float = 80.0
) -> List[Tuple[int, int, str, str, float]]:
    """
    Compare toutes les paires de valeurs (index, texte) et retourne celles
    dont le score de similarité (token_sort_ratio) dépasse le seuil.

    Retourne une liste de tuples : (idx_a, idx_b, texte_a, texte_b, score)
    """
    matches = []
    n = len(values)
    for i in range(n):
        idx_a, text_a = values[i]
        if not text_a or not str(text_a).strip():
            continue
        for j in range(i + 1, n):
            idx_b, text_b = values[j]
            if not text_b or not str(text_b).strip():
                continue
            score = fuzz.token_sort_ratio(str(text_a), str(text_b))
            if score >= threshold:
                matches.append((idx_a, idx_b, str(text_a), str(text_b), round(score, 1)))
    return matches
