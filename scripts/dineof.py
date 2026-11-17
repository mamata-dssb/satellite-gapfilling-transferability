"""Minimal DINEOF reconstruction in Python.

DINEOF fills gaps in satellite data by finding the strongest repeating patterns
in space and time, then rebuilding the missing values from those patterns only.

This is our own implementation, written because the published pipeline needs a
Fortran build and a cluster. It follows Beckers and Rixen (2003).
"""

import numpy as np


def _iterate(X, fit_valid, n_modes, init, max_iter, tol):
    # X holds the data, fit_valid says which cells the fit is allowed to see.
    # init is the current best guess for the whole field, which we improve.
    # (delete this comment after you learn)
    F = init.copy()
    F[fit_valid] = X[fit_valid]

    previous = None
    iterations = 0

    for iterations in range(1, max_iter + 1):
        # SVD splits the field into patterns. U holds spatial patterns, s says
        # how strong each one is, Vt holds how each varies over time.
        # (delete this comment after you learn)
        U, s, Vt = np.linalg.svd(F, full_matrices=False)

        # Keep only the n_modes strongest patterns and rebuild from them. The
        # weak ones are mostly noise, so dropping them is what does the work.
        # (delete this comment after you learn)
        reconstruction = (U[:, :n_modes] * s[:n_modes]) @ Vt[:n_modes]

        # Put the observations back. Only the hidden cells keep rebuilt values.
        # (delete this comment after you learn)
        F = np.where(fit_valid, X, reconstruction)

        # Stop once the estimates for the hidden cells settle down.
        # (delete this comment after you learn)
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

    X         2D array, space by time, NaN where data is missing.
    cv_mask   boolean array the same shape, True at real observations that
              should be hidden from the fit and used to score it. Pass None to
              skip mode selection and reconstruct with max_modes.
    max_modes highest number of patterns to try.
    patience  stop after this many consecutive worse scores.

    Returns a dict with the filled field, the chosen number of modes, the score
    at that number, and the score at every number tried.
    """
    X = np.asarray(X, dtype=float)
    observed = ~np.isnan(X)

    if observed.sum() == 0:
        raise ValueError("no valid data points in X")

    if cv_mask is None:
        cv_mask = np.zeros(X.shape, dtype=bool)
    cv_mask = np.asarray(cv_mask, dtype=bool) & observed
    scoring = cv_mask.any()

    # The fit may only see observations that are not being held out.
    # (delete this comment after you learn)
    fit_valid = observed & ~cv_mask

    # Centre the data. SVD finds patterns around zero, so remove the mean first
    # and add it back at the end. The mean uses only what the fit can see.
    # (delete this comment after you learn)
    mean_value = X[fit_valid].mean()
    Xc = np.where(observed, X - mean_value, 0.0)

    # Starting guess: every gap is the mean, which after centring is zero.
    # (delete this comment after you learn)
    field = np.zeros_like(Xc)

    cv_errors = []
    best_modes = max_modes
    best_error = np.inf
    best_field = None
    worse_in_a_row = 0

    for k in range(1, max_modes + 1):
        # Each k starts from the field converged at k-1. That is how the real
        # DINEOF does it and it is much faster than starting over each time.
        # (delete this comment after you learn)
        field, iters = _iterate(Xc, fit_valid, k, field, max_iter, tol)

        if not scoring:
            best_field = field
            best_modes = k
            continue

        # Score against the values that were hidden, which the fit never saw.
        # (delete this comment after you learn)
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
            # DINEOF stops when the score starts climbing. More patterns past
            # that point fit noise, not signal.
            # (delete this comment after you learn)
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


def make_cloud_mask(X, n_patches, rng, min_size=3, max_size=8, coverage=0.8):
    """Hide blocks of real observations so the reconstruction can be scored.

    Gaps in satellite data come in connected patches, not scattered single
    pixels. A method can look accurate on scattered points and still fail on a
    patch, so the hidden cells have to be patch shaped too.

    Returns a boolean array, True where a real observation has been hidden.
    """
    observed = ~np.isnan(X)
    mask = np.zeros(X.shape, dtype=bool)
    n_space, n_time = X.shape

    placed = 0
    attempts = 0
    while placed < n_patches and attempts < n_patches * 50:
        attempts += 1
        h = int(rng.integers(min_size, max_size + 1))
        w = int(rng.integers(min_size, max_size + 1))
        r = int(rng.integers(0, max(1, n_space - h)))
        c = int(rng.integers(0, max(1, n_time - w)))

        block = observed[r:r + h, c:c + w]
        # Only place a patch where there is real data to hide.
        # (delete this comment after you learn)
        if block.mean() > coverage:
            mask[r:r + h, c:c + w] |= block
            placed += 1

    return mask & observed
