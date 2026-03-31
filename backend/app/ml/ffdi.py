"""
McArthur Forest Fire Danger Index (FFDI) - Mark 5
Based on the Australian Bureau of Meteorology (BOM) standard formula.
"""
import math


def calculate_ffdi(temperature: float, humidity: float, wind_speed: float, drought_factor: float) -> float:
    """
    Calculate the McArthur Forest Fire Danger Index (Mark 5).

    Args:
        temperature: Ambient temperature in Celsius
        humidity: Relative humidity as a percentage (0-100)
        wind_speed: Wind speed in km/h
        drought_factor: Drought factor on a 0-10 scale (Keetch-Byram index proxy)

    Returns:
        FFDI value (0 = no danger, 100+ = catastrophic)
    """
    temperature = max(0.0, min(55.0, temperature))
    humidity = max(1.0, min(100.0, humidity))
    wind_speed = max(0.0, min(200.0, wind_speed))
    drought_factor = max(0.0, min(10.0, drought_factor))

    if drought_factor < 0.1:
        drought_factor = 0.1

    ffdi = (
        2.0
        * math.exp(
            -0.45
            + 0.987 * math.log(drought_factor)
            - 0.0345 * humidity
            + 0.0338 * temperature
            + 0.0234 * wind_speed
        )
    )
    return round(ffdi, 2)


def ffdi_to_danger_rating(ffdi: float) -> str:
    """Convert FFDI score to BOM danger rating category."""
    if ffdi < 12:
        return "Low-Moderate"
    elif ffdi < 25:
        return "High"
    elif ffdi < 50:
        return "Very High"
    elif ffdi < 75:
        return "Severe"
    elif ffdi < 100:
        return "Extreme"
    else:
        return "Catastrophic"


def ffdi_to_risk_level(ffdi: float) -> str:
    """Convert FFDI to simplified risk level for ML label mapping."""
    if ffdi < 12:
        return "low"
    elif ffdi < 25:
        return "moderate"
    elif ffdi < 50:
        return "high"
    elif ffdi < 75:
        return "extreme"
    else:
        return "catastrophic"
