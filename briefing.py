from datetime import datetime


def build_briefing(weather, tasks):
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
    text = f"{greeting}. V.A.R.I.S. online. Today is {day_text}. The time is {time_text}."

    if weather:
        text += (
            f" In {weather['city']} it is {weather['temp']} degrees with {weather['condition']}."
            f" Today's high is {weather['high']} and the low is {weather['low']}."
        )
    else:
        text += " I could not reach the weather service."

    if tasks:
        today = now.date().isoformat()
        count = len(tasks)
        overdue = sum(1 for task in tasks if task["due_date"] < today)
        text += f" You have {count} pending {'task' if count == 1 else 'tasks'}."
        if overdue:
            text += f" {overdue} overdue."
        text += " Starting with: " + ", ".join(task["title"] for task in tasks[:3]) + "."
        if count > 3:
            text += f" And {count - 3} more."
    else:
        text += " You have no pending tasks."
    return text