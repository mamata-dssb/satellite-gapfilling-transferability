"""DINEOF gap filling.

Reconstructs missing values in a space by time matrix by finding the strongest
repeating patterns and rebuilding the gaps from those patterns only.

Follows Beckers and Rixen (2003). Written as a standalone implementation so the
method can be run without the original Fortran build.
"""

import numpy as np


def _svd(F):
    """Thin SVD, falling back to a slower driver when the fast one fails.

    numpy uses LAPACK gesdd, which occasionally fails to converge on large
    matrices. gesvd is slower and more robust and returns the same
    decomposition. Observed on a 6912 by 1096 real matrix, 18 November 2026.
    """
    if not np.all(np.isfinite(F)):
        raise ValueError("matrix holds non-finite values before the SVD, "
                         "the iteration has diverged")
    try:
        return np.linalg.svd(F, full_matrices=False)
    except np.linalg.LinAlgError:
        from scipy.linalg import svd as scipy_svd
        return scipy_svd(F, full_matrices=False, lapack_driver="gesvd")


def _iterate(X, fit_valid, n_modes, init, max_iter, tol):
    F = init.copy()
    F[fit_valid] = X[fit_valid]

    previous = None
    iterations = 0

    for iterations in range(1, max_iter + 1):
        U, s, Vt = _svd(F)
        reconstruction = (U[:, :n_modes] * s[:n_modes]) @ Vt[:n_modes]
        F = np.where(fit_valid, X, reconstruction)

        current = reconstruction[~fit_valid]
        if previous is not None:
            change = np.sqrt(np.mean((current - previous) ** 2))
            if change < tol:
                break
        previous = current

    return F, iterations


def dineof(X, cv_mask=None, max_modes=30, max_iter=100, tol=1e-4,
           patience=2, verbose=False):
    """Reconstruct gaps in X.

    X         2D array, space by time, NaN where missing.
    cv_mask   boolean array, True at observations to hide from the fit and use
              for scoring. None skips mode selection and uses max_modes.
    max_modes highest number of patterns to try.
    patience  stop after this many consecutive worse scores.

    Returns dict with keys: filled, n_modes, cv_rmse, cv_errors.
    """
    X = np.asarray(X, dtype=float)
    observed = ~np.isnan(X)

    if observed.sum() == 0:
        raise ValueError("no valid data points in X")

    if cv_mask is None:
        cv_mask = np.zeros(X.shape, dtype=bool)
    cv_mask = np.asarray(cv_mask, dtype=bool) & observed
    scoring = cv_mask.any()

    fit_valid = observed & ~cv_mask
    if fit_valid.sum() == 0:
        raise ValueError("cv_mask hides every observation")

    mean_value = X[fit_valid].mean()
    Xc = np.where(observed, X - mean_value, 0.0)

    field = np.zeros_like(Xc)
    cv_errors = []
    best_modes = max_modes
    best_error = np.inf
    best_field = None
    worse_in_a_row = 0

    for k in range(1, max_modes + 1):
        field, iters = _iterate(Xc, fit_valid, k, field, max_iter, tol)

        if not scoring:
            best_field = field
            best_modes = k
            continue

        error = np.sqrt(np.mean((field[cv_mask] - Xc[cv_mask]) ** 2))
        cv_errors.append(error)

        if verbose:
            print(f"  modes={k:3d}  cv_rmse={error:.5f}  iters={iters}")

        if error < best_error:
            best_error = error
            best_modes = k
            best_field = field.copy()
            worse_in_a_row = 0
        else:
            worse_in_a_row += 1
            if worse_in_a_row >= patience:
                break

    if best_field is None:
        best_field = field

    return {
        "filled": best_field + mean_value,
        "n_modes": best_modes,
        "cv_rmse": best_error if scoring else None,
        "cv_errors": cv_errors,
    }


def make_cloud_mask(X, target_fraction, rng, min_size=3, max_size=8,
                    max_attempts=200000):
    """Hide a fraction of the observations as cloud shaped patches.

    Gaps in satellite data come in connected patches rather than scattered
    pixels, so the hidden cells are placed as patches too. Patches are placed
    at random positions and whatever observations fall inside them are hidden,
    which mirrors applying a real cloud mask from one day to another.

    Returns a boolean array, True where an observation has been hidden.
    """
    observed = ~np.isnan(X)
    n_observed = int(observed.sum())
    if n_observed == 0:
        return np.zeros(X.shape, dtype=bool)

    target = int(n_observed * target_fraction)
    mask = np.zeros(X.shape, dtype=bool)
    n_space, n_time = X.shape

    hidden = 0
    for _ in range(max_attempts):
        if hidden >= target:
            break
        h = int(rng.integers(min_size, max_size + 1))
        w = int(rng.integers(min_size, max_size + 1))
        r = int(rng.integers(0, max(1, n_space - h)))
        c = int(rng.integers(0, max(1, n_time - w)))

        block = observed[r:r + h, c:c + w] & ~mask[r:r + h, c:c + w]
        if not block.any():
            continue
        mask[r:r + h, c:c + w] |= block
        hidden += int(block.sum())

    return mask
