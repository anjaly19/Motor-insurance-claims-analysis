"""Poisson (frequency) and Gamma (severity) GLMs, fitted with IRLS in plain NumPy.

Frequency: claim count per policy-year, log link, offset = log(exposure).
Severity:  claim amount, Gamma family, log link.
exp(coefficient) is a *relativity*: the multiplier vs the baseline level,
holding the other factors constant.
"""
import numpy as np, pandas as pd

def design(df, cols, base):
    X = pd.DataFrame({"Intercept": 1.0}, index=df.index)
    for c in cols:
        for lvl in sorted(df[c].astype(str).unique()):
            if lvl != base[c]:
                X[f"{c}={lvl}"] = (df[c].astype(str) == lvl).astype(float)
    return X

def irls(X, y, family, offset=None, iters=50):
    """Log-link GLM. Returns coefficients, std errors."""
    Xv, n = X.values, len(y)
    off = np.zeros(n) if offset is None else offset
    mu = np.where(y > 0, y, y[y > 0].mean() if (y > 0).any() else 1.0).astype(float)
    eta = np.log(mu)
    beta = np.zeros(Xv.shape[1])
    for _ in range(iters):
        mu = np.exp(eta)
        z = (eta - off) + (y - mu) / mu            # working response (log link)
        w = mu if family == "poisson" else np.ones(n)  # working weights
        XtW = Xv.T * w
        new = np.linalg.solve(XtW @ Xv, XtW @ z)
        eta = Xv @ new + off
        if np.max(np.abs(new - beta)) < 1e-8: beta = new; break
        beta = new
    mu = np.exp(eta)
    if family == "poisson":
        phi, w = 1.0, mu
    else:
        phi = np.sum((y - mu) ** 2 / mu ** 2) / (n - Xv.shape[1]); w = np.ones(n)
    cov = phi * np.linalg.inv((Xv.T * w) @ Xv)
    return beta, np.sqrt(np.diag(cov)), phi

def table(X, beta, se, model):
    t = pd.DataFrame({"model": model, "term": X.columns, "relativity": np.exp(beta),
                      "ci_low": np.exp(beta - 1.96 * se), "ci_high": np.exp(beta + 1.96 * se),
                      "significant": np.abs(beta / se) > 1.96})
    return t[t.term != "Intercept"].round(3)

pol = pd.read_csv("data/processed/policies_clean.csv")
cl = pd.read_csv("data/processed/claims_clean.csv")
base = {"age_band": "40-59", "region": "Rural", "vehicle_type": "Hatchback", "year": "2021", "claim_type": "Collision"}

# --- Frequency ---
counts = cl.groupby(["policy_id", "year"]).size().rename("n").reset_index()
f = pol.merge(counts, on=["policy_id", "year"], how="left").fillna({"n": 0})
fc = ["age_band", "region", "vehicle_type", "year"]
Xf = design(f, fc, base)
b, se, _ = irls(Xf, f.n.values.astype(float), "poisson", offset=np.log(f.exposure.values))
freq = table(Xf, b, se, "Frequency (Poisson)")

# --- Severity ---
sc = ["age_band", "region", "vehicle_type", "year", "claim_type"]
Xs = design(cl, sc, base)
b, se, phi = irls(Xs, cl.amount.values.astype(float), "gamma")
sev = table(Xs, b, se, "Severity (Gamma)")

out = pd.concat([freq, sev]); out.to_csv("reports/glm_relativities.csv", index=False)
pd.set_option("display.width", 120); print(out.to_string(index=False))
print(f"\nGamma dispersion: {phi:.3f}")
