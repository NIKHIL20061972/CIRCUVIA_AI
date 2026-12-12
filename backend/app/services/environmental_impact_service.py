
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.environmental_impact import EnvironmentalImpact


def record_environmental_impact(
    db: Session,
    user_id: int,
    activity_type: str,
    community_id: int | None = None,
    waste_diverted_kg: float = 0,
    food_rescued_kg: float = 0,
    resources_reused_kg: float = 0,
    water_saved_liters: float = 0,
    co2e_saved_kg: float = 0,
    description: str | None = None,
    reference_id: int | None = None
):
    """
    Record environmental impact from a verified activity.

    Call this service from trusted backend workflows,
    not directly with unverified user-submitted claims.
    """

    if reference_id is not None:
        existing_record = (
            db.query(EnvironmentalImpact)
            .filter(
                EnvironmentalImpact.user_id == user_id,
                EnvironmentalImpact.activity_type == activity_type,
                EnvironmentalImpact.reference_id == reference_id
            )
            .first()
        )

        if existing_record:
            return existing_record

    impact = EnvironmentalImpact(
        user_id=user_id,
        community_id=community_id,
        activity_type=activity_type,
        waste_diverted_kg=waste_diverted_kg,
        food_rescued_kg=food_rescued_kg,
        resources_reused_kg=resources_reused_kg,
        water_saved_liters=water_saved_liters,
        co2e_saved_kg=co2e_saved_kg,
        description=description,
        reference_id=reference_id
    )

    db.add(impact)
    db.flush()

    return impact


def get_environmental_impact_summary(
    db: Session,
    user_id: int | None = None,
    community_id: int | None = None
):
    """
    Calculate environmental impact totals for a user
    or a community.
    """

    query = db.query(
        func.coalesce(
            func.sum(EnvironmentalImpact.waste_diverted_kg), 0
        ).label("waste"),
        func.coalesce(
            func.sum(EnvironmentalImpact.food_rescued_kg), 0
        ).label("food"),
        func.coalesce(
            func.sum(EnvironmentalImpact.resources_reused_kg), 0
        ).label("resources"),
        func.coalesce(
            func.sum(EnvironmentalImpact.water_saved_liters), 0
        ).label("water"),
        func.coalesce(
            func.sum(EnvironmentalImpact.co2e_saved_kg), 0
        ).label("co2e"),
        func.count(EnvironmentalImpact.id).label("activities")
    )

    if user_id is not None:
        query = query.filter(
            EnvironmentalImpact.user_id == user_id
        )

    if community_id is not None:
        query = query.filter(
            EnvironmentalImpact.community_id == community_id
        )

    result = query.one()

    return {
        "total_waste_diverted_kg": float(result.waste),
        "total_food_rescued_kg": float(result.food),
        "total_resources_reused_kg": float(result.resources),
        "total_water_saved_liters": float(result.water),
        "total_co2e_saved_kg": float(result.co2e),
        "total_activities": result.activities
    }
