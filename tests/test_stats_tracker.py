from stats_tracker import StatsTracker


def test_success_rate_and_counts():
    s = StatsTracker()
    assert s.get_success_rate() == 0.0  # no division by zero before any action
    for ok in (True, True, False, True):
        s.record_action(ok)
    assert (s.actions_performed, s.successful_actions, s.failed_actions) == (4, 3, 1)
    assert s.get_success_rate() == 75.0


def test_api_calls_and_detection_breakdown():
    s = StatsTracker()
    s.record_query_call()
    s.record_point_call()
    s.record_point_call()
    s.record_reasoning_call()  # reasoning calls are reported separately, not in the API total
    s.record_detection("moondream")
    s.record_detection("uiautomator")
    s.record_detection("moondream")
    s.record_detection("something-else")  # ignored
    summary = s.get_summary()
    assert summary["api_calls"] == {"moondream_query": 1, "moondream_point": 2, "moondream_reasoning": 1, "total": 3}
    assert summary["detection"]["total"] == 3 and summary["detection"]["moondream_percentage"] == 66.7


def test_duration_and_reset():
    s = StatsTracker()
    assert s.get_duration() == 0.0
    s.start_time, s.end_time = 10.0, 12.5
    assert s.get_duration() == 2.5
    s.record_action(True)
    s.reset()
    assert s.actions_performed == 0 and s.start_time is None
