import numpy as np


def compute_gini(values):
    """
    Compute the Gini coefficient for a distribution
    of nonnegative values.

    Args:
        values:
            NumPy array, pandas Series, or list.

            Missing values (NaN) are excluded.

    Returns:
        float:
            Gini coefficient between 0 and 1.

    Raises:
        ValueError:
            If no valid values remain.
            If values contain negative or infinite values.

    Notes:
        A Gini coefficient of zero represents
        perfect equality.

        When all values are zero, the Gini
        coefficient is defined as zero.
    """

    # Convert to NumPy array and remove NaN.
    values = np.asarray(values, dtype=float)
    values = values[~np.isnan(values)]

    if len(values) == 0:
        raise ValueError("No valid values available")

    if not np.all(np.isfinite(values)):
        raise ValueError("Values must be finite")

    if np.any(values < 0):
        raise ValueError("Values cannot be negative")

    # Sort in ascending order.
    values = np.sort(values)

    n = len(values)
    total = values.sum()

    # All values are zero.
    if total == 0:
        return 0.0

    # Cumulative distribution.
    cumulative = np.concatenate(
        ([0.0], np.cumsum(values) / total)
    )

    # Cumulative population fraction.
    population = np.arange(n + 1) / n

    # Area under Lorenz curve.
    area = np.trapezoid(cumulative, population)

    # Gini coefficient.
    return float(1.0 - 2.0 * area)


def compute_metrics(wait_times):
    """
    Compute summary statistics for passenger waiting times.

    Args:
        wait_times:
            Pandas Series containing passenger waiting times.

            Missing values (NaN) are excluded by pandas
            statistical functions and compute_gini().

    Returns:
        dict:
            Dictionary containing:
              - mean
              - std
              - p70
              - p80
              - p90
              - p95
              - max
              - gini

    Notes:
        Standard deviation uses pandas' default
        sample standard deviation (ddof=1).

        The Gini coefficient measures inequality
        in waiting times.
    """

    return {
        "mean": float(wait_times.mean()),
        "std": float(wait_times.std()),
        "p70": float(wait_times.quantile(0.70)),
        "p80": float(wait_times.quantile(0.80)),
        "p90": float(wait_times.quantile(0.90)),
        "p95": float(wait_times.quantile(0.95)),
        "max": float(wait_times.max()),
        "gini": compute_gini(wait_times),
    }
