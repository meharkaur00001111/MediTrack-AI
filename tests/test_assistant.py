from src.ai_assistant.rules import answer

def test_no_stats_without_database_results():
    assert "No statistics" in answer("what is the rate?")

def test_summary_uses_supplied_aggregates():
    result=answer("summarize",{"encounters":100,"readmission_rate":.12,"avg_length_of_stay":4.5})
    assert "100 encounters" in result and "12.0%" in result
