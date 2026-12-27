# Memo: Who should see our ads?

**To:** Head of Performance Marketing
**From:** Amal M Raju, Data Science
**Re:** Ad incrementality test (13.98M users) and targeting recommendation

---

## Bottom line

**Stop showing ads to everyone. Targeting the right ~20% of users earns about 2.8× the profit of blanket targeting.** Which model picks those users depends on ad cost: when ads are cheap, a simple "likely visitor" model is enough; when ads are expensive, an uplift model earns 7% to 200% more.

## What we tested

A randomized test held 15% of users back from ads (control) and made the other 85% eligible (treated). Comparing the two groups tells us what the ads *caused*, not just what happened after them.

## What we found

**1. The ads work, but the headline numbers overstate it.**
Among users who actually saw an ad, it raised conversion by **2.5 percentage points** (95% CI 2.1–2.9) and site visits by **22 points**. Only **3.6%** of eligible users ever saw an ad, so the average effect across everyone is much smaller (+0.09 pp conversion).

**2. Two common shortcuts give the wrong answer.**
- Comparing "people who saw the ad" with control **doubles** the conversion effect (5.2 vs. 2.5 pp). People who see ads were already far more active: they visit about 3× and convert about 11× more often anyway.
- Even the standard treated-vs-control comparison overstates the visit effect by **30–45%** (1.03 vs. 0.70–0.79 pp). The data combines several tests, and the users most responsive to ads were slightly over-represented in the treated group. We corrected for this.

**3. "Likely to visit" is not the same as "persuaded by the ad."**
In the top 10% of users, the two approaches disagree on one-third of picks. Users only the likely-visitor model picks already visit 33% of the time, and the ad adds just **0.8 points**. Users only the uplift model picks visit 5% of the time, and the ad adds **3.1 points**, nearly 4× the effect.

## Recommendation

| If targeting one user costs… | Then |
|---|---|
| Less than ~0.6% of a visit's value | Target the top ~20–50% with the simpler likely-visitor model; uplift modeling adds nothing here |
| More than ~1% of a visit's value | Switch to uplift targeting and target the top 5–12%; it earns **7% to 200% more** |
| More than ~0.7% of a visit's value | Never target everyone: it loses money |

A practical rule needs no tuning: **target any user whose predicted uplift exceeds the break-even point.** In testing it achieved **99.4%** of the best possible profit.

## Caveats

- Costs and values are **assumptions**; we tested a wide range, and the recommendation above holds across it.
- The original test IDs aren't available, so the correction for mixed tests relies on user features and may not be complete.
- The 2.5-point effect applies to users our ads can reach; it shouldn't be extrapolated to all users.
- Models were built on site visits; conversions are too rare to model user-by-user.

## Next step

**Validate before scaling:** run a new three-arm test of uplift targeting vs. likely-visitor targeting vs. random targeting. Use a 70/30 or 80/20 holdout rather than 85/15, which needs about 2× as many users for the same precision. Record the test ID for every user, so future analyses don't need the corrections described above.