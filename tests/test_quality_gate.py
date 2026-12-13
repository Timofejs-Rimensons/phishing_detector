from quality_gate import check_quality_gate


def test_good_model_passes():
    assert check_quality_gate(f1=0.96, min_f1=0.90, baseline_f1=0.95, tolerance=0.01).passed


def test_model_below_threshold_fails():
    result = check_quality_gate(f1=0.85, min_f1=0.90, baseline_f1=0.0, tolerance=0.01)
    assert not result.passed
    assert "below the minimum" in result.reason


def test_regression_beyond_tolerance_fails():
    result = check_quality_gate(f1=0.92, min_f1=0.90, baseline_f1=0.95, tolerance=0.01)
    assert not result.passed
    assert "production" in result.reason


def test_small_drop_within_tolerance_passes():
    assert check_quality_gate(f1=0.945, min_f1=0.90, baseline_f1=0.95, tolerance=0.01).passed


def test_first_model_only_needs_the_threshold():
    assert check_quality_gate(f1=0.91, min_f1=0.90, baseline_f1=0.0, tolerance=0.01).passed
