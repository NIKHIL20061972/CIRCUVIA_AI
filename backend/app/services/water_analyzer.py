
def analyze_water_reading(reading):
    """
    Analyze a water reading using configurable monitoring rules.

    These rules identify unusual measurements. They do not
    certify whether water is safe for drinking.
    """

    alerts = []
    recommendations = []

    # 1. pH monitoring
    if reading.ph_value is not None:
        if reading.ph_value < 6.5:
            alerts.append("Low pH detected: water is acidic.")
            recommendations.append(
                "Investigate the water source and arrange appropriate testing."
            )
        elif reading.ph_value > 8.5:
            alerts.append("High pH detected: water is alkaline.")
            recommendations.append(
                "Investigate the cause of elevated pH and arrange appropriate testing."
            )

    # 2. Turbidity monitoring
    if reading.turbidity_ntu is not None:
        if reading.turbidity_ntu > 5:
            alerts.append("Elevated turbidity detected.")
            recommendations.append(
                "Inspect the storage tank, filtration system and possible contamination sources."
            )

    # 3. Conductivity monitoring
    if reading.conductivity_us_cm is not None:
        if reading.conductivity_us_cm > 1000:
            alerts.append("High electrical conductivity detected.")
            recommendations.append(
                "Investigate dissolved mineral or salt levels through further water testing."
            )

    # 4. Water-level monitoring
    if reading.water_level_cm is not None:
        if reading.water_level_cm < 30:
            alerts.append("Low water level detected.")
            recommendations.append(
                "Check water availability, leakage and storage requirements."
            )

    # 5. Overall monitoring status
    if alerts:
        status = "attention_required"
    else:
        status = "normal"

    if not recommendations:
        recommendations.append(
            "No unusual measurements were identified by the configured monitoring rules. Continue regular monitoring."
        )

    return {
        "reading_id": reading.id,
        "location_name": reading.location_name,
        "monitoring_status": status,
        "alerts": alerts,
        "recommendations": recommendations,
        "disclaimer": (
            "This is preliminary rule-based monitoring, not a "
            "drinking-water safety assessment or laboratory certification."
        )
    }
