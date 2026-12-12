
def match_resource_exchange(request_listing, available_offers):
    """
    Match a resource request with suitable available offers.

    Matching criteria:
    1. Same resource category
    2. Same city
    3. Compatible item condition
    4. Same exchange preference
    5. Sufficient available quantity
    """

    matches = []

    for offer in available_offers:

        # Only match offers with requests.
        if offer.listing_type != "offer":
            continue

        # Match resource category.
        if (
            offer.resource_category
            != request_listing.resource_category
        ):
            continue

        # Match city.
        if offer.city.lower().strip() != request_listing.city.lower().strip():
            continue

        # Match item condition.
        if offer.item_condition != request_listing.item_condition:
            continue

        # Match exchange preference.
        if (
            offer.exchange_preference
            != request_listing.exchange_preference
        ):
            continue

        # Check available quantity.
        if offer.quantity < request_listing.quantity:
            continue

        matches.append({
            "listing_id": offer.id,
            "title": offer.title,
            "resource_category": offer.resource_category,
            "quantity_available": float(offer.quantity),
            "quantity_requested": float(request_listing.quantity),
            "quantity_unit": offer.quantity_unit,
            "item_condition": offer.item_condition,
            "exchange_preference": offer.exchange_preference,
            "city": offer.city,
            "address": offer.address
        })

    # Prefer offers with the smallest sufficient quantity surplus.
    matches.sort(
        key=lambda item: (
            item["quantity_available"] - item["quantity_requested"]
        )
    )

    return {
        "request_listing_id": request_listing.id,
        "resource_category": request_listing.resource_category,
        "requested_quantity": float(request_listing.quantity),
        "total_matching_offers": len(matches),
        "matching_offers": matches,
        "message": (
            "Suitable resource offers found."
            if matches
            else "No suitable resource offers are currently available."
        )
    }
