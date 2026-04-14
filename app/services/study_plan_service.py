try:
    from app.ai.study_plan_agent import generate_ai_study_plan
except Exception:
    generate_ai_study_plan = None


def generate_study_plan(
    target_band: str | None,
    duration_weeks: int,
    listening_band: float | None,
    reading_band: float | None,
    writing_band: float | None,
    speaking_band: float | None = None,
    weekly_hours: int | None = None
) -> dict:
    target = target_band or "6.5"
    weekly_hours = weekly_hours or 10

    module_scores = {
        "Listening": listening_band,
        "Reading": reading_band,
        "Writing": writing_band,
        "Speaking": speaking_band
    }

    weak_modules = [m for m, s in module_scores.items() if s is not None and s < 6.0]
    if not weak_modules:
        weak_modules = ["Writing", "Speaking"]

    summary = (
        f"Target Band: {target}. "
        f"{duration_weeks}-week study plan. "
        f"Weekly study hours: {weekly_hours}. "
        f"Priority modules: {', '.join(weak_modules)}."
    )

    weekly_plan = []

    for week in range(1, duration_weeks + 1):
        week_tasks = [f"Week {week}:"]
        for module in weak_modules:
            week_tasks.append(f"- {module}: focused practice and review sessions.")
        week_tasks.append("- Review: mistake analysis and progress reflection.")
        weekly_plan.append("\n".join(week_tasks))

    return {
        "summary": summary,
        "weekly_plan": "\n\n".join(weekly_plan)
    }


def generate_final_study_plan(
    diagnosis_text: str,
    target_band: str,
    weeks: int,
    weekly_hours: int
) -> dict:
    if generate_ai_study_plan is not None:
        try:
            plan_text = generate_ai_study_plan(
                diagnosis_text=diagnosis_text,
                target_band=target_band,
                weeks=weeks,
                weekly_hours=weekly_hours
            )
            return {
                "summary": f"{weeks}-week AI study plan for target band {target_band}",
                "weekly_plan": plan_text
            }
        except Exception:
            pass

    return {
        "summary": f"{weeks}-week fallback study plan for target band {target_band}",
        "weekly_plan": f"Study {weekly_hours} hours per week. Focus on weak modules and review regularly."
    }