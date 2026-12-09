from datetime import datetime

INTROS = {
    "morning": "Good morning. V.A.R.I.S. online.",
    "afternoon": "Good afternoon. V.A.R.I.S. online.",
    "evening": "Good evening. V.A.R.I.S. online.",
}


def current_intro():
    """Return (key, sentence) for the current time of day."""
    hour = datetime.now().hour
    if hour < 12:
        key = "morning"
    elif hour < 17:
        key = "afternoon"
    else:
        key = "evening"
    return key, INTROS[key]


def build_details(weather, tasks, plan, workout_done):
    """The part spoken after the intro: date, time, weather, workout, tasks."""
    now = datetime.now()
    day_text = f"{now:%A}, {now.day} {now:%B}"
    time_text = now.strftime("%I:%M %p").lstrip("0")
    text = f"Today is {day_text}. The time is {time_text}."

    if weather:
        text += (
            f" In {weather['city']} it is {weather['temp']} degrees with {weather['condition']}."
            f" Today's high is {weather['high']} and the low is {weather['low']}."
        )
    else:
        text += " I could not reach the weather service."

    if plan is not None:
        if not plan["exercises"].strip():
            text += " Today is a rest day."
        elif workout_done:
            text += " You have already finished today's workout."
        else:
            text += f" Today's workout is {plan['title']}."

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