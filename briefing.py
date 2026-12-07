from datetime import datetime


def build_briefing(weather):
    """Build the sentence V.A.R.I.S. speaks. weather can be None."""
    now = datetime.now()

    if now.hour < 12:
        greeting = "Good morning"
    elif now.hour < 17:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    day_text = f"{now:%A}, {now.day} {now:%B}"
    time_text = now.strftime("%I:%M %p").lstrip("0")
    text = f"{greeting}. Today is {day_text}. The time is {time_text}."

    if weather:
        text += (
            f" In {weather['city']} it is {weather['temp']} degrees with {weather['condition']}."
            f" Today's high is {weather['high']} and the low is {weather['low']}."
        )
    else:
        text += " I could not reach the weather service."
    return text