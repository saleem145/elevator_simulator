import numpy as np
import pandas as pd
import pytest

from src.utils.metrics import compute_gini, compute_metrics


# ========================================================
# compute_gini: Basic calculations
# ========================================================

def test_gini_perfect_equality():
    """
    Identical values must have a Gini coefficient of zero.
    """
    values = [5, 5, 5, 5]

    assert compute_gini(values) == pytest.approx(0.0)


def test_gini_all_zeros():
    """
    All-zero values represent perfect equality.
    """
    values = [0, 0, 0, 0]

    assert compute_gini(values) == pytest.approx(0.0)


def test_gini_single_value():
    """
    A single observation has no inequality.
    """
    assert compute_gini([10]) == pytest.approx(0.0)


def test_gini_two_values():
    """
    For values [0, 10], the Gini coefficient is 0.5.
    """
    assert compute_gini([0, 10]) == pytest.approx(0.5)


def test_gini_known_distribution():
    """
    Verify a known Gini coefficient.

    Values: [1, 2, 3, 4, 5]

    Gini = 4/15 = 0.266666...
    """
    values = [1, 2, 3, 4, 5]

    assert compute_gini(values) == pytest.approx(4 / 15)


def test_gini_maximum_inequality():
    """
    For N observations where one has all the value
    and the others have zero:

        Gini = (N - 1) / N
    """
    values = [0, 0, 0, 0, 10]

    assert compute_gini(values) == pytest.approx(4 / 5)


# ========================================================
# compute_gini: Input types
# ========================================================

@pytest.mark.parametrize(
    "values",
    [
        [1, 2, 3, 4],
        (1, 2, 3, 4),
        np.array([1, 2, 3, 4]),
        pd.Series([1, 2, 3, 4]),
    ]
)
def test_gini_accepts_multiple_input_types(values):
    """
    Lists, tuples, NumPy arrays, and pandas Series
    must produce the same result.
    """
    expected = compute_gini([1, 2, 3, 4])

    assert compute_gini(values) == pytest.approx(expected)


def test_gini_returns_python_float():
    """
    The result must be a native Python float.
    """
    result = compute_gini([1, 2, 3])

    assert type(result) is float


# ========================================================
# compute_gini: Mathematical properties
# ========================================================

def test_gini_independent_of_order():
    """
    Reordering observations must not change Gini.
    """
    values1 = [1, 2, 3, 4, 5]
    values2 = [5, 3, 1, 4, 2]

    assert compute_gini(values1) == pytest.approx(
        compute_gini(values2)
    )


def test_gini_scale_invariance():
    """
    Multiplying all values by a positive constant
    must not change the Gini coefficient.
    """
    values = np.array([1, 2, 3, 4, 5])

    assert compute_gini(values) == pytest.approx(
        compute_gini(values * 100)
    )


def test_gini_translation_reduces_inequality():
    """
    Adding a positive constant to all unequal
    observations reduces relative inequality.
    """
    values = np.array([1, 2, 3, 4, 5])

    original = compute_gini(values)
    shifted = compute_gini(values + 10)

    assert shifted < original


def test_gini_replication_invariance():
    """
    Repeating the same distribution must not
    change the Gini coefficient.
    """
    values = np.array([1, 2, 3, 4])

    repeated = np.tile(values, 5)

    assert compute_gini(repeated) == pytest.approx(
        compute_gini(values)
    )


def test_gini_with_fractional_values():
    """
    Gini must work with fractional waiting times.
    """
    values = [0.5, 1.0, 1.5]

    assert compute_gini(values) == pytest.approx(2 / 9)


# ========================================================
# compute_gini: Missing values
# ========================================================

def test_gini_ignores_nan():
    """
    NaN values must be excluded.
    """
    values = [1, np.nan, 2, np.nan, 3]

    assert compute_gini(values) == pytest.approx(
        compute_gini([1, 2, 3])
    )


def test_gini_ignores_nan_in_pandas_series():
    """
    Missing pandas Series values must be excluded.
    """
    values = pd.Series([1, None, 2, np.nan, 3])

    assert compute_gini(values) == pytest.approx(
        compute_gini([1, 2, 3])
    )


def test_gini_nan_and_zero():
    """
    NaN values are ignored, while zero values
    remain part of the distribution.
    """
    values = [0, np.nan, 0, 10]

    assert compute_gini(values) == pytest.approx(2 / 3)


# ========================================================
# compute_gini: Invalid inputs
# ========================================================

@pytest.mark.parametrize(
    "values",
    [
        [],
        [np.nan],
        [np.nan, np.nan],
        pd.Series([], dtype=float),
    ]
)
def test_gini_rejects_empty_values(values):
    """
    Empty or entirely missing distributions
    must raise ValueError.
    """
    with pytest.raises(
        ValueError,
        match="No valid values available"
    ):
        compute_gini(values)


@pytest.mark.parametrize(
    "values",
    [
        [-1, 2, 3],
        [0, -1],
        [-5],
        [1, np.nan, -2],
    ]
)
def test_gini_rejects_negative_values(values):
    """
    Waiting times cannot be negative.
    """
    with pytest.raises(
        ValueError,
        match="Values cannot be negative"
    ):
        compute_gini(values)


@pytest.mark.parametrize(
    "values",
    [
        [1, np.inf],
        [1, -np.inf],
        [np.inf],
        [1, np.nan, np.inf],
    ]
)
def test_gini_rejects_infinite_values(values):
    """
    Positive and negative infinity must be rejected.
    """
    with pytest.raises(
        ValueError,
        match="Values must be finite"
    ):
        compute_gini(values)


def test_gini_does_not_modify_numpy_input():
    """
    Sorting must not modify the original NumPy array.
    """
    values = np.array([5.0, 1.0, 3.0, 2.0])
    original = values.copy()

    compute_gini(values)

    np.testing.assert_array_equal(values, original)


def test_gini_does_not_modify_pandas_input():
    """
    The input pandas Series must remain unchanged.
    """
    values = pd.Series([5.0, np.nan, 1.0, 3.0])
    original = values.copy()

    compute_gini(values)

    pd.testing.assert_series_equal(values, original)


# ========================================================
# compute_metrics: Basic calculations
# ========================================================

def test_metrics_known_distribution():
    """
    Verify summary statistics for a known distribution.

    Values: [1, 2, 3, 4, 5]

    Mean: 3
    Sample standard deviation: sqrt(2.5)
    Maximum: 5
    Gini: 4/15
    """
    values = pd.Series([1, 2, 3, 4, 5])

    metrics = compute_metrics(values)

    assert metrics["mean"] == pytest.approx(3.0)
    assert metrics["std"] == pytest.approx(np.sqrt(2.5))
    assert metrics["p70"] == pytest.approx(3.8)
    assert metrics["p80"] == pytest.approx(4.2)
    assert metrics["p90"] == pytest.approx(4.6)
    assert metrics["p95"] == pytest.approx(4.8)
    assert metrics["max"] == pytest.approx(5.0)
    assert metrics["gini"] == pytest.approx(4 / 15)


def test_metrics_returns_expected_keys():
    """
    Verify that the result contains exactly
    the eight expected metrics.
    """
    values = pd.Series([1, 2, 3, 4, 5])

    metrics = compute_metrics(values)

    assert set(metrics.keys()) == {
        "mean",
        "std",
        "p70",
        "p80",
        "p90",
        "p95",
        "max",
        "gini",
    }


def test_metrics_returns_python_floats():
    """
    Every metric must be a native Python float.
    """
    values = pd.Series([1, 2, 3, 4, 5])

    metrics = compute_metrics(values)

    for value in metrics.values():
        assert type(value) is float


# ========================================================
# compute_metrics: Percentiles
# ========================================================

def test_metrics_percentiles():
    """
    Verify percentile calculations using pandas'
    default linear interpolation.
    """
    values = pd.Series([0, 10, 20, 30, 40])

    metrics = compute_metrics(values)

    assert metrics["p70"] == pytest.approx(28.0)
    assert metrics["p80"] == pytest.approx(32.0)
    assert metrics["p90"] == pytest.approx(36.0)
    assert metrics["p95"] == pytest.approx(38.0)


def test_metrics_percentiles_are_monotonic():
    """
    Higher percentiles must not be smaller
    than lower percentiles.
    """
    values = pd.Series([1, 3, 5, 7, 9, 11])

    metrics = compute_metrics(values)

    assert (
        metrics["p70"]
        <= metrics["p80"]
        <= metrics["p90"]
        <= metrics["p95"]
        <= metrics["max"]
    )


# ========================================================
# compute_metrics: Special distributions
# ========================================================

def test_metrics_all_equal():
    """
    Identical waiting times have:
      - Zero standard deviation.
      - Zero Gini coefficient.
      - Equal percentiles.
    """
    values = pd.Series([5, 5, 5, 5])

    metrics = compute_metrics(values)

    assert metrics["mean"] == pytest.approx(5.0)
    assert metrics["std"] == pytest.approx(0.0)
    assert metrics["p70"] == pytest.approx(5.0)
    assert metrics["p80"] == pytest.approx(5.0)
    assert metrics["p90"] == pytest.approx(5.0)
    assert metrics["p95"] == pytest.approx(5.0)
    assert metrics["max"] == pytest.approx(5.0)
    assert metrics["gini"] == pytest.approx(0.0)


def test_metrics_all_zero():
    """
    All-zero waiting times must produce
    zero for every metric.
    """
    values = pd.Series([0, 0, 0, 0])

    metrics = compute_metrics(values)

    for value in metrics.values():
        assert value == pytest.approx(0.0)


def test_metrics_single_value():
    """
    With one observation:
      - Mean equals the observation.
      - Sample standard deviation is NaN.
      - Percentiles equal the observation.
      - Gini is zero.
    """
    values = pd.Series([10])

    metrics = compute_metrics(values)

    assert metrics["mean"] == pytest.approx(10.0)
    assert np.isnan(metrics["std"])
    assert metrics["p70"] == pytest.approx(10.0)
    assert metrics["p80"] == pytest.approx(10.0)
    assert metrics["p90"] == pytest.approx(10.0)
    assert metrics["p95"] == pytest.approx(10.0)
    assert metrics["max"] == pytest.approx(10.0)
    assert metrics["gini"] == pytest.approx(0.0)


# ========================================================
# compute_metrics: Missing values
# ========================================================

def test_metrics_ignores_nan():
    """
    Missing values must not affect statistics.
    """
    values = pd.Series([1, np.nan, 2, 3, np.nan, 4, 5])

    metrics = compute_metrics(values)
    expected = compute_metrics(pd.Series([1, 2, 3, 4, 5]))

    for key in metrics:
        assert metrics[key] == pytest.approx(expected[key])


def test_metrics_all_nan_raises():
    """
    compute_gini() must reject a Series containing
    only missing values.
    """
    values = pd.Series([np.nan, np.nan])

    with pytest.raises(
        ValueError,
        match="No valid values available"
    ):
        compute_metrics(values)


def test_metrics_empty_series_raises():
    """
    Empty Series must raise ValueError through
    compute_gini().
    """
    values = pd.Series([], dtype=float)

    with pytest.raises(
        ValueError,
        match="No valid values available"
    ):
        compute_metrics(values)


# ========================================================
# compute_metrics: Invalid values
# ========================================================

def test_metrics_rejects_negative_waiting_times():
    """
    Negative waiting times must raise ValueError.
    """
    values = pd.Series([1, 2, -3, 4])

    with pytest.raises(
        ValueError,
        match="Values cannot be negative"
    ):
        compute_metrics(values)


def test_metrics_rejects_infinite_waiting_times():
    """
    Infinite waiting times must raise ValueError.
    """
    values = pd.Series([1, 2, np.inf, 4])

    with pytest.raises(
        ValueError,
        match="Values must be finite"
    ):
        compute_metrics(values)


# ========================================================
# compute_metrics: Integration with compute_gini
# ========================================================

def test_metrics_calls_compute_gini(monkeypatch):
    """
    Verify that compute_metrics() delegates
    Gini calculation to compute_gini().
    """
    import src.utils.metrics as metrics_module

    calls = []

    def mock_compute_gini(values):
        calls.append(values)
        return 0.42

    monkeypatch.setattr(
        metrics_module,
        "compute_gini",
        mock_compute_gini
    )

    values = pd.Series([1, 2, 3, 4])

    result = metrics_module.compute_metrics(values)

    assert len(calls) == 1
    assert calls[0] is values
    assert result["gini"] == pytest.approx(0.42)


def test_metrics_gini_matches_standalone():
    """
    The Gini value returned by compute_metrics()
    must match compute_gini() on the same data.
    """
    values = pd.Series([0, 1, 2, 5, 10])

    metrics = compute_metrics(values)

    assert metrics["gini"] == pytest.approx(
        compute_gini(values)
    )


# ========================================================
# compute_metrics: State preservation
# ========================================================

def test_metrics_does_not_modify_input():
    """
    Computing metrics must not modify the input Series.
    """
    values = pd.Series([5.0, np.nan, 1.0, 3.0])
    original = values.copy()

    compute_metrics(values)

    pd.testing.assert_series_equal(values, original)


def test_metrics_repeated_calls_are_deterministic():
    """
    Repeated calls with the same input must
    produce identical results.
    """
    values = pd.Series([1, 2, 3, 4, 5])

    first = compute_metrics(values)
    second = compute_metrics(values)

    assert first == second
