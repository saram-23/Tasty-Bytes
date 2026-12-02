"""Recommendation engine for Tasty Bytes (Component 3.3)."""

from __future__ import annotations

import sqlite3
from typing import Any


def get_all_ingredients(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Return all available ingredients sorted alphabetically."""
    rows = conn.execute(
        "SELECT ingredient_id, name FROM ingredients ORDER BY name ASC"
    ).fetchall()
    return [dict(row) for row in rows]


def recommend_recipes(
    conn: sqlite3.Connection,
    selected_ids: set[int],
    max_cooking_minutes: int | None = None,
    strict_mode: bool = False,
) -> list[dict[str, Any]]:
    """
    Filter and rank recipes based on selected fridge ingredients.

    - Calculates match percentage, matched ingredients, and missing ingredients.
    - Supports filtering by maximum cooking time (in minutes).
    - Supports strict mode (only recipes where 100% of ingredients are available).
    """
    if not selected_ids:
        return []

    recipes = conn.execute(
        "SELECT recipe_id, title, cooking_h, cooking_min, servings FROM recipes"
    ).fetchall()

    links = conn.execute(
        """
        SELECT ri.recipe_id, ri.ingredient_id, i.name
        FROM recipe_ingredients ri
        JOIN ingredients i ON i.ingredient_id = ri.ingredient_id
        ORDER BY ri.sort_order ASC, i.name ASC
        """
    ).fetchall()

    recipe_ingredients: dict[int, list[tuple[int, str]]] = {}
    for link in links:
        recipe_ingredients.setdefault(link["recipe_id"], []).append(
            (link["ingredient_id"], link["name"])
        )

    results: list[dict[str, Any]] = []

    for recipe in recipes:
        r_id = recipe["recipe_id"]
        total_minutes = (recipe["cooking_h"] * 60) + recipe["cooking_min"]

        if max_cooking_minutes is not None and total_minutes > max_cooking_minutes:
            continue

        req_items = recipe_ingredients.get(r_id, [])
        if not req_items:
            continue

        matched_names = [name for ing_id, name in req_items if ing_id in selected_ids]
        missing_names = [name for ing_id, name in req_items if ing_id not in selected_ids]

        matched_count = len(matched_names)
        total_count = len(req_items)

        if matched_count == 0:
            continue

        if strict_mode and len(missing_names) > 0:
            continue

        match_percent = round((matched_count / total_count) * 100)

        results.append(
            {
                "recipe_id": r_id,
                "title": recipe["title"],
                "cooking_h": recipe["cooking_h"],
                "cooking_min": recipe["cooking_min"],
                "total_minutes": total_minutes,
                "servings": recipe["servings"],
                "matched_count": matched_count,
                "total_ingredients": total_count,
                "match_percent": match_percent,
                "matched_ingredients": matched_names,
                "missing_ingredients": missing_names,
                "can_cook_now": len(missing_names) == 0,
            }
        )

    # Sort: 100% ready first, then highest match %, fewest missing items, fastest prep time
    results.sort(
        key=lambda r: (
            -r["match_percent"],
            len(r["missing_ingredients"]),
            -r["matched_count"],
            r["total_minutes"],
            r["title"].lower(),
        )
    )

    return results