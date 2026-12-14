"""ALS fold-in (ADR-0013) against brute-force minimisation of the implicit-feedback objective."""

import numpy as np

from bdm.recsys import als_fold_in


def _objective(x, y, c, p, reg, n_pos):
    return float((c * (p - y @ x) ** 2).sum() + reg * n_pos * x @ x)


def test_fold_in_is_exact_minimiser_of_implicit_objective():
    rng = np.random.default_rng(0)
    n, k, alpha, reg = 60, 5, 10.0, 0.05
    y = rng.normal(size=(n, k))
    items = np.array([3, 17, 42, 8])
    ratings = np.log1p(np.array([1.0, 3.0, 5.0, 9.0]))
    x = als_fold_in(y, y.T @ y, items, ratings, alpha, reg)
    # brute force: weighted ridge regression over every item, c = 1 + alpha r on positives, 1 elsewhere
    c = np.ones(n)
    p = np.zeros(n)
    c[items] = 1 + alpha * ratings
    p[items] = 1.0
    w = np.sqrt(c)
    a = np.vstack([w[:, None] * y, np.sqrt(reg * len(items)) * np.eye(k)])
    b = np.concatenate([w * p, np.zeros(k)])
    ref = np.linalg.lstsq(a, b, rcond=None)[0]
    assert np.allclose(x, ref, atol=1e-9)
    f = _objective(x, y, c, p, reg, len(items))
    for _ in range(20):
        assert f <= _objective(x + 1e-3 * rng.normal(size=k), y, c, p, reg, len(items))


def test_fold_in_ranks_users_own_cluster_first():
    # two clusters of items; a user who touched cluster A should score unseen cluster-A items above cluster B
    rng = np.random.default_rng(1)
    a = rng.normal([2, 0], 0.1, size=(20, 2))
    b = rng.normal([0, 2], 0.1, size=(20, 2))
    y = np.vstack([a, b])
    x = als_fold_in(y, y.T @ y, [0, 1, 2], [1.0, 1.0, 1.0], 10.0, 0.05)
    s = y @ x
    assert s[3:20].min() > s[20:].max()
