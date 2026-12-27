"""Meta-learners for uplift (CATE) estimation, built on LightGBM."""

import numpy as np
import lightgbm as lgb

# Shared settings. min_child_samples is large because the outcome is rare:
# small leaves would fit noise.
LGB_PARAMS = dict(
    n_estimators=300,
    learning_rate=0.05,
    num_leaves=63,
    min_child_samples=1000,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.8,
    n_jobs=-1,
    random_state=42,
    verbose=-1,
)


def _clf():
    return lgb.LGBMClassifier(**LGB_PARAMS)


def _reg():
    return lgb.LGBMRegressor(**LGB_PARAMS)


class ResponseModel:
    """Baseline: predicts P(visit | X) among treated users.
    This is 'target the people most likely to respond': NOT an uplift model."""

    def fit(self, X, t, y):
        self.model = _clf().fit(X[t == 1], y[t == 1])
        return self

    def predict(self, X):
        return self.model.predict_proba(X)[:, 1]


class SLearner:
    """One model with treatment as a feature; uplift = f(X, 1) - f(X, 0)."""

    def fit(self, X, t, y):
        self.model = _clf().fit(np.column_stack([X, t]), y)
        return self

    def predict(self, X):
        ones  = np.ones(len(X))
        zeros = np.zeros(len(X))
        p1 = self.model.predict_proba(np.column_stack([X, ones]))[:, 1]
        p0 = self.model.predict_proba(np.column_stack([X, zeros]))[:, 1]
        return p1 - p0


class TLearner:
    """Separate models for treated and control; uplift = m1(X) - m0(X)."""

    def fit(self, X, t, y):
        self.m1 = _clf().fit(X[t == 1], y[t == 1])
        self.m0 = _clf().fit(X[t == 0], y[t == 0])
        return self

    def predict(self, X):
        return self.m1.predict_proba(X)[:, 1] - self.m0.predict_proba(X)[:, 1]


class XLearner:
    """Kunzel et al. (2019). Stage 1: T-learner outcome models.
    Stage 2: impute individual effects and model them directly.
    Stage 3: blend the two effect models using the estimated propensity."""

    def fit(self, X, t, y):
        X1, y1 = X[t == 1], y[t == 1]
        X0, y0 = X[t == 0], y[t == 0]

        # stage 1: outcome models
        self.m1 = _clf().fit(X1, y1)
        self.m0 = _clf().fit(X0, y0)

        # stage 2: imputed individual treatment effects
        d1 = y1 - self.m0.predict_proba(X1)[:, 1]   # treated: actual - predicted control
        d0 = self.m1.predict_proba(X0)[:, 1] - y0   # control: predicted treated - actual
        self.tau1 = _reg().fit(X1, d1)
        self.tau0 = _reg().fit(X0, d0)

        # propensity model: in this pooled data, P(treated) depends on X
        self.g = _clf().fit(X, t)
        return self

    def predict(self, X):
        e = np.clip(self.g.predict_proba(X)[:, 1], 0.01, 0.99)
        return e * self.tau0.predict(X) + (1 - e) * self.tau1.predict(X)