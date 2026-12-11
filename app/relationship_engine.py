"""
Relationship Engine for StatGlimpse.

Discovers meaningful relationships between categorical dimensions
and between categorical dimensions and outcomes.

The engine produces structured candidate findings.
It does not generate final business prose; that remains the
responsibility of the Insights Engine.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from data_profiler import ProfileType


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

MAX_DIMENSION_CARDINALITY = 50
MIN_GROUP_SIZE = 10
MIN_GROUPS = 2
MAX_CANDIDATE_RELATIONSHIPS = 15

MIN_PREVALENCE_DIFFERENCE = 0.10
MIN_ASSOCIATION_STRENGTH = 0.10


PLACEHOLDER_VALUES = {
    "",
    "unknown",
    "missing",
    "na",
    "n/a",
    "none",
    "null",
    "not available",
    "not_applicable",
    "not applicable",
}


# ---------------------------------------------------------------------
# General helpers
# ---------------------------------------------------------------------

def _to_native(value: Any) -> Any:
    """Convert NumPy/Pandas values into Python-native values."""

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.floating):
        return float(value)

    if isinstance(value, np.bool_):
        return bool(value)

    if pd.isna(value):
        return None

    return value


def _normalize_text(value: Any) -> str:
    """Normalize a categorical value for comparisons."""

    if value is None:
        return ""

    return str(value).strip().lower()


def _is_placeholder(value: Any) -> bool:
    """Return True for obvious placeholder or missing category values."""

    return _normalize_text(value) in PLACEHOLDER_VALUES


def _profile_lookup(
    profile: Optional[Dict[str, Any]]
) -> Dict[str, Dict[str, Any]]:
    """Build a column-to-metadata lookup from a dataset profile."""

    if not profile:
        return {}

    columns = profile.get("columns", [])

    if isinstance(columns, dict):
        return columns

    lookup = {}

    for item in columns:
        if isinstance(item, dict) and item.get("column"):
            lookup[item["column"]] = item

    return lookup


def _is_valid_dimension(
    column: str,
    profile_lookup: Dict[str, Dict[str, Any]],
    df: pd.DataFrame,
) -> bool:
    """Determine whether a column is appropriate for categorical relationships."""

    if column not in df.columns:
        return False

    metadata = profile_lookup.get(column, {})

    profile_type = metadata.get("profile_type")

    if profile_type not in {
        ProfileType.CATEGORY,
        ProfileType.BINARY_FLAG,
    }:
        return False

    if metadata.get("is_grouping_candidate") is False:
        return False

    if metadata.get("high_cardinality") is True:
        return False

    unique_count = df[column].nunique(dropna=True)

    if unique_count < MIN_GROUPS:
        return False

    if unique_count > MAX_DIMENSION_CARDINALITY:
        return False

    return True


def _dimension_columns(
    df: pd.DataFrame,
    profile: Optional[Dict[str, Any]],
) -> List[str]:
    """Return suitable categorical dimensions for relationship analysis."""

    lookup = _profile_lookup(profile)

    dimensions = []

    for column in df.columns:
        if _is_valid_dimension(column, lookup, df):
            dimensions.append(column)

    return dimensions


# ---------------------------------------------------------------------
# Categorical relationship analysis
# ---------------------------------------------------------------------

def _contingency_strength(table: pd.DataFrame) -> float:
    """
    Calculate Cramér's V for a contingency table.

    Returns a value between approximately 0 and 1.
    """

    if table.empty:
        return 0.0

    observed = table.to_numpy(dtype=float)

    total = observed.sum()

    if total <= 0:
        return 0.0

    row_totals = observed.sum(axis=1, keepdims=True)
    col_totals = observed.sum(axis=0, keepdims=True)

    expected = (row_totals @ col_totals) / total

    valid = expected > 0

    if not np.any(valid):
        return 0.0

    chi_square = np.sum(
        ((observed - expected) ** 2)[valid] / expected[valid]
    )

    n = observed.sum()

    r, k = observed.shape

    denominator = n * min(r - 1, k - 1)

    if denominator <= 0:
        return 0.0

    return float(np.sqrt(chi_square / denominator))


def _category_category_relationship(
    df: pd.DataFrame,
    dimension_a: str,
    dimension_b: str,
) -> Optional[Dict[str, Any]]:
    """
    Analyze a relationship between two categorical dimensions.

    The result describes whether the distribution of dimension B
    differs meaningfully across groups of dimension A.
    """

    if dimension_a == dimension_b:
        return None

    working = df[[dimension_a, dimension_b]].copy()

    working = working.dropna()

    if working.empty:
        return None

    working = working[
        ~working[dimension_a].map(_is_placeholder)
        & ~working[dimension_b].map(_is_placeholder)
    ]

    if working.empty:
        return None

    table = pd.crosstab(
        working[dimension_a],
        working[dimension_b],
    )

    if table.shape[0] < MIN_GROUPS or table.shape[1] < MIN_GROUPS:
        return None

    # Keep only groups with enough observations.
    valid_a = table.sum(axis=1) >= MIN_GROUP_SIZE

    table = table.loc[valid_a]

    if table.shape[0] < MIN_GROUPS:
        return None

    association_strength = _contingency_strength(table)

    if association_strength < MIN_ASSOCIATION_STRENGTH:
        return None

    row_percentages = table.div(
        table.sum(axis=1),
        axis=0,
    )

    overall_distribution = (
        table.sum(axis=0)
        / table.to_numpy().sum()
    )

    findings = []

    # Examine every category combination rather than only the
    # most common category within each group.
    for category_a in row_percentages.index:

        distribution = row_percentages.loc[category_a]

        group_size = int(
            table.loc[category_a].sum()
        )

        for category_b in distribution.index:

            group_prevalence = float(
                distribution[category_b]
            )

            overall_prevalence = float(
                overall_distribution.get(
                    category_b,
                    0.0,
                )
            )

            prevalence_difference = (
                group_prevalence
                - overall_prevalence
            )

            if prevalence_difference < MIN_PREVALENCE_DIFFERENCE:
                continue

            findings.append(
                {
                    "group": _to_native(category_a),
                    "associated_category": _to_native(category_b),
                    "group_prevalence": round(
                        group_prevalence,
                        4,
                    ),
                    "overall_prevalence": round(
                        overall_prevalence,
                        4,
                    ),
                    "prevalence_difference": round(
                        prevalence_difference,
                        4,
                    ),
                    "group_size": group_size,
                }
            )

    if not findings:
        return None

    # Rank findings by how much the group prevalence exceeds
    # the overall prevalence, while also considering group size.
    findings.sort(
        key=lambda x: (
            x["prevalence_difference"],
            x["group_size"],
        ),
        reverse=True,
    )

    strongest = findings[0]

    return {
        "relationship_type": "category_category",
        "dimension": dimension_a,
        "related_dimension": dimension_b,
        "association_strength": round(
            association_strength,
            4,
        ),
        "strongest_finding": strongest,
        "findings": findings[:5],
        "group_count": int(table.shape[0]),
        "related_category_count": int(table.shape[1]),
        "sample_size": int(table.to_numpy().sum()),
    }


# ---------------------------------------------------------------------
# Semantic scoring
# ---------------------------------------------------------------------

HIGH_VALUE_TERMS = {
    "condition",
    "diagnosis",
    "status",
    "type",
    "category",
    "segment",
    "department",
    "job",
    "role",
    "position",
    "product",
    "service",
    "region",
    "territory",
    "market",
    "channel",
    "campaign",
    "program",
    "course",
    "class",
    "plan",
    "specialty",
    "admission",
    "travel",
    "overtime",
    "attrition",
}


LOW_VALUE_TERMS = {
    "gender",
    "sex",
    "name",
    "first",
    "last",
    "middle",
    "code",
    "id",
    "number",
    "flag",
    "indicator",
}


def _semantic_score(
    column: str,
    high_value_terms: set[str],
) -> float:
    """Score a dimension according to generic business relevance."""

    tokens = {
        token.strip().lower()
        for token in str(column).replace("_", " ").split()
    }

    score = 0.0

    for token in tokens:

        if token in high_value_terms:
            score += 2.0

        if token in LOW_VALUE_TERMS:
            score -= 2.0

    return score


def _relationship_quality(
    relationship: Dict[str, Any],
) -> float:
    """Calculate a ranking score for a relationship candidate."""

    strength = relationship.get(
        "association_strength",
        0.0,
    )

    difference = relationship[
        "strongest_finding"
    ].get(
        "prevalence_difference",
        0.0,
    )

    dimension_score = _semantic_score(
        relationship["dimension"],
        HIGH_VALUE_TERMS,
    )

    related_score = _semantic_score(
        relationship["related_dimension"],
        HIGH_VALUE_TERMS,
    )

    return (
        strength * 100
        + difference * 100
        + dimension_score * 3
        + related_score * 3
    )


# ---------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------

def discover_category_relationships(
    df: pd.DataFrame,
    profile: Optional[Dict[str, Any]] = None,
    max_relationships: int = MAX_CANDIDATE_RELATIONSHIPS,
) -> List[Dict[str, Any]]:
    """
    Discover meaningful categorical relationships.

    Returns structured relationship candidates that can later be
    ranked and converted into readable insights.
    """

    if not isinstance(df, pd.DataFrame) or df.empty:
        return []

    dimensions = _dimension_columns(
        df,
        profile,
    )

    if len(dimensions) < MIN_GROUPS:
        return []

    relationships = []

    for index, dimension_a in enumerate(dimensions):

        for dimension_b in dimensions[index + 1:]:

            relationship = _category_category_relationship(
                df,
                dimension_a,
                dimension_b,
            )

            if relationship is None:
                continue

            relationship["quality_score"] = round(
                _relationship_quality(
                    relationship
                ),
                4,
            )

            relationships.append(
                relationship
            )

    relationships.sort(
        key=lambda item: (
            item.get(
                "quality_score",
                0.0,
            ),
            item.get(
                "association_strength",
                0.0,
            ),
        ),
        reverse=True,
    )

    return relationships[
        :max_relationships
    ]


def discover_relationships(
    df: pd.DataFrame,
    profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Main relationship-analysis entry point.

    Currently focuses on categorical-to-categorical relationships.
    Additional relationship types can be added later without
    changing the public structure.
    """

    category_relationships = (
        discover_category_relationships(
            df,
            profile,
        )
    )

    return {
        "category_category": category_relationships,
        "relationship_count": len(
            category_relationships
        ),
    }
