
import math


def calculate_distance_km(lat1, lon1, lat2, lon2):
    """
    Calculate geographical distance between two coordinates
    using the Haversine formula.
    """

    earth_radius_km = 6371.0

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return round(earth_radius_km * c, 2)


def match_resource_facilities(
    waste_category,
    quantity_kg,
    facilities,
    user_latitude=None,
    user_longitude=None
):
    """
    Match waste materials with suitable recovery facilities.

    Matching criteria:
    1. Accepted waste category
    2. Facility availability
    3. Available processing capacity
    4. Distance, when coordinates are available
    """

    category = waste_category.lower().strip()

    matches = []

    for facility in facilities:

        accepted_categories = [
            item.strip().lower()
            for item in facility.accepted_categories.split(",")
        ]

        # Check whether the facility accepts this waste.
        if category not in accepted_categories:
            continue

        # Check facility availability.
        if not facility.is_available:
            continue

        # Check available processing capacity.
        if facility.available_capacity_kg < quantity_kg:
            continue

        distance_km = None

        # Calculate distance if all coordinates are available.
        if (
            user_latitude is not None
            and user_longitude is not None
            and facility.latitude is not None
            and facility.longitude is not None
        ):
            distance_km = calculate_distance_km(
                user_latitude,
                user_longitude,
                facility.latitude,
                facility.longitude
            )

        matches.append({
            "facility_id": facility.id,
            "facility_name": facility.facility_name,
            "facility_type": facility.facility_type,
            "city": facility.city,
            "address": facility.address,
            "accepted_categories": accepted_categories,
            "available_capacity_kg": facility.available_capacity_kg,
            "requested_quantity_kg": quantity_kg,
            "distance_km": distance_km
        })

    # Prefer facilities with known distances, then nearest distance.
    matches.sort(
        key=lambda item: (
            item["distance_km"] is None,
            item["distance_km"] if item["distance_km"] is not None else float("inf")
        )
    )

    return {
        "waste_category": category,
        "requested_quantity_kg": quantity_kg,
        "total_matching_facilities": len(matches),
        "recommended_facility": matches[0] if matches else None,
        "all_matching_facilities": matches,
        "message": (
            "Suitable recovery facilities found."
            if matches
            else "No suitable facility currently has sufficient capacity."
        )
    }
