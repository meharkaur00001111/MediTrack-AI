def answer(question, overview=None, age_groups=None):
    """Only summarize supplied SQL aggregates; never invent numeric results."""
    q = question.lower()
    if overview is None:
        return "Connect to the analytics database to retrieve current cohort aggregates. No statistics were generated."
    count = int(overview.get("encounters", 0) or 0)
    rate = overview.get("readmission_rate")
    days = overview.get("avg_length_of_stay")
    if "age" in q and age_groups is not None and len(age_groups):
        row = max(age_groups, key=lambda r: float(r.get("readmission_rate") or 0))
        return f"Among the displayed age groups, {row['age_group']} has the highest observed rate ({float(row['readmission_rate']):.1%}, {int(row['encounters'])} encounters). This is an association in the historical cohort, not a cause."
    if rate is None or count == 0:
        return "The database returned no cohort results, so I cannot summarize a readmission rate."
    return f"The database contains {count:,} encounters, with an observed 30-day readmission rate of {float(rate):.1%} and an average stay of {float(days or 0):.1f} days. These are descriptive historical cohort statistics, not clinical guidance."
