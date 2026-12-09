from decimal import ROUND_HALF_UP, Decimal

from app.schemas.planning import (
    BudgetCategoryAllocation,
    BudgetSummary,
    WorkhorseBudgetCategory,
)


def inr_to_paise(amount_inr: float | int | Decimal) -> int:
    """Convert INR value deterministically to integer paise."""
    dec = Decimal(str(amount_inr))
    paise = (dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(paise)


def paise_to_inr(paise: int) -> float:
    """Convert integer paise back to 2-decimal INR float for presentation."""
    return float((Decimal(paise) / Decimal("100")).quantize(Decimal("0.01")))


def allocate_largest_remainder(total_paise: int, weights: list[float]) -> list[int]:
    """Allocate integer paise across weights using Hamilton largest-remainder method.

    Guarantees sum(allocations) == total_paise with non-negative integer amounts.
    """
    if total_paise < 0:
        raise ValueError("Total paise cannot be negative.")
    if not weights:
        raise ValueError("At least one category weight is required.")

    scaled_weights = [Decimal(str(w)) for w in weights]
    total_weight = sum(scaled_weights)
    if total_weight <= 0:
        raise ValueError("Sum of allocation weights must be positive.")

    exact_shares = [(Decimal(total_paise) * w) / total_weight for w in scaled_weights]
    floors = [int(share) for share in exact_shares]
    remainders = [
        (share - Decimal(floor), -idx)
        for idx, (share, floor) in enumerate(zip(exact_shares, floors, strict=True))
    ]

    deficit = total_paise - sum(floors)
    # Sort descending by fractional remainder, breaking ties by earlier index.
    ranked_indices = sorted(
        range(len(weights)),
        key=lambda idx: remainders[idx],
        reverse=True,
    )
    for idx in ranked_indices[:deficit]:
        floors[idx] += 1

    return floors


def compute_budget_summary(
    total_budget_inr: float,
    guest_count: int,
    raw_categories: list[WorkhorseBudgetCategory],
) -> BudgetSummary:
    """Compute exact deterministic budget summary from Workhorse allocation weights."""
    total_budget_paise = inr_to_paise(total_budget_inr)
    weights = [cat.allocation_weight for cat in raw_categories]
    allocated_paise_list = allocate_largest_remainder(total_budget_paise, weights)

    categories: list[BudgetCategoryAllocation] = []
    contingency_paise = 0

    for cat, amount_paise in zip(raw_categories, allocated_paise_list, strict=True):
        is_cont = cat.is_contingency or "contingency" in cat.category.lower()
        if is_cont:
            contingency_paise += amount_paise
        pct = (
            round((amount_paise / total_budget_paise) * 100.0, 2) if total_budget_paise > 0 else 0.0
        )
        categories.append(
            BudgetCategoryAllocation(
                category=cat.category,
                allocation_weight=cat.allocation_weight,
                amount_paise=amount_paise,
                amount_inr=paise_to_inr(amount_paise),
                percentage=pct,
                reason=cat.reason,
                essential=cat.essential,
                is_contingency=is_cont,
            )
        )

    total_allocated_paise = sum(c.amount_paise for c in categories)
    remaining_paise = total_budget_paise - total_allocated_paise
    cost_per_guest_paise = total_budget_paise // guest_count if guest_count > 0 else 0

    return BudgetSummary(
        total_budget_paise=total_budget_paise,
        total_allocated_paise=total_allocated_paise,
        remaining_paise=remaining_paise,
        contingency_paise=contingency_paise,
        cost_per_guest_paise=cost_per_guest_paise,
        total_budget_inr=paise_to_inr(total_budget_paise),
        total_allocated_inr=paise_to_inr(total_allocated_paise),
        remaining_inr=paise_to_inr(remaining_paise),
        contingency_inr=paise_to_inr(contingency_paise),
        cost_per_guest_inr=paise_to_inr(cost_per_guest_paise),
        categories=categories,
    )
