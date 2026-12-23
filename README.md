# \# Zippto Night Owl: Late-Night Profitability \& A/B Experiment Analysis

# 

# \*\*India AI Open — Round 2 · Data Analyst (Gen AI) Build\*\*  

# Author: Jagadeeshwar K V (`Jagadeeshwar-18`)

# 

# \## Problem Statement

# Zippto launched midnight-to-4 AM delivery (`00:00–04:00 IST`) in 4 cities (Bengaluru, Mumbai, Gurugram, Hyderabad) 8 weeks ago and randomly waived the \*\*₹25 delivery fee\*\* for half of its 42,000 users. The CFO thinks nights burn cash; Growth thinks they build a habit. This project settles it with data.

# 

# \## Headline Decision

# \*\*End the ₹0 free-delivery subsidy (restore the ₹25 night fee), keep Night Owl running in Bengaluru and Mumbai (already profitable in Control), and pause or consolidate Gurugram and Hyderabad until they clear \~47–48 orders/store-night.\*\*

# 

# \- Overall night CM: \*\*−₹21.52/order\*\* (−₹6.32L across 29,343 delivered orders), \*\*not\*\* because variable economics fail (\*\*CM1 = +₹48.71/order\*\* before the ₹2,300/store-night fixed cost).

# \- Control group (₹25 fee): \*\*Bengaluru +₹10.58/order\*\* and \*\*Mumbai +₹4.31/order\*\* are profitable.

# \- Free-delivery A/B test: lift decayed from \*\*+36.6% (W9) → 0.0% (W16)\*\* while cutting CM by \*\*−₹24.60/order\*\*.

# \- Daytime halo: \*\*no significant spillover\*\* (experimental day orders/user +0.95%, p = 0.275; DiD = −0.053, p = 0.089).

# 

# \---

# 

# \## Project Structure

# ```text

# zippto-night-owl/

# ├── data/

# │   ├── raw/                        # zippto\_night\_owl\_v1.1.zip CSVs (gitignored)

# │   └── processed/                  # Cleaned pickles \& dashboard JSON

# ├── src/

# │   ├── 01\_data\_audit\_cleaning.py   # M1: UTC->IST, city normalization, dedup, tests, refunds

# │   ├── 02\_unit\_economics.py        # M2: GMV -> CM1 -> night store cost allocation \& break-even

# │   ├── 03\_business\_questions.py    # M3: Official 12 business questions (v1.1 spec)

# │   ├── 04\_experiment\_analysis.py   # M4: SRM, balance, ITT/buyer metrics, CIs, novelty decay

# │   └── 05\_bonus\_analysis.py        # Bonus: Daytime halo DiD + 4-week night demand forecast

# ├── dashboard/

# │   └── app.py                      # Day 4: Streamlit live dashboard + Ask-the-Data chat

# ├── reports/

# │   └── zippto\_night\_owl\_report.pdf # Day 5: Executive report + 1-page CFO memo

# ├── requirements.txt

# └── README.md

# ```

# 

# \---

# 

# \## Daily Commit Log \& Verified Outputs

# 

# \### Day 1 — Dec 21, 2026: Repo Setup \& Data Quality Audit (M1)

# \- \*\*Commits:\*\*

# &#x20; - `chore: initialize project structure and python dependencies`

# &#x20; - `feat(m1): add data quality audit and cleaning script`

# \- \*\*Verified Outputs (`src/01\_data\_audit\_cleaning.py`):\*\*

# &#x20; - Raw rows: \*\*340,249\*\* (`336,547` unique `order\_id`s)

# &#x20; - UTC rows converted to IST (`legacy\_pos`): \*\*102,224\*\* (`10,423` date-shifted)

# &#x20; - Non-canonical city rows normalized: \*\*102,359\*\* (30.1%)

# &#x20; - Duplicate `order\_id` rows removed: \*\*3,702\*\* (`1,133` exact raw + `2,569` cross-system UTC/IST pairs)

# &#x20; - QA test orders removed (`is\_test=True`): \*\*900\*\* (post-dedup)

# &#x20; - Refund rows collapsed (`-R`, `REFUNDED`): \*\*10,005\*\* (post-dedup; 100% matched)

# &#x20; - Clean base orders: \*\*325,642\*\* (\*\*316,981 delivered\*\*, \*\*8,661 cancelled\*\*)

# 

# \### Day 2 — Dec 22, 2026: Unit Economics \& Official 12 Questions (M2 \& M3)

# \- \*\*Commit:\*\* `feat(m2,m3): add unit economics, break-even, and official 12 business questions`

# \- \*\*Verified Night Unit Economics (`src/02\_unit\_economics.py`):\*\*

# 

# | City | Orders | Ord/Store-Night | Break-Even | CM1 (₹) | CM Overall (₹) | CM Control (₹25) | CM Free Deliv | Total CM (₹) |

# |---|---:|---:|---:|---:|---:|---:|---:|---:|

# | Bengaluru | 10,070 | 45.0 | 46.6 | +49.39 | −1.77 | \*\*+10.58\*\* | −12.72 | −17,816 |

# | Mumbai | 8,973 | 40.1 | 47.9 | +48.01 | −9.41 | \*\*+4.31\*\* | −20.78 | −84,422 |

# | Gurugram | 5,239 | 23.4 | 48.2 | +47.68 | −50.65 | −37.14 | −61.95 | −2,65,380 |

# | Hyderabad | 5,061 | 22.6 | 46.3 | +49.65 | −52.14 | −38.24 | −64.74 | −2,63,896 |

# 

# \- \*\*Official 12 Business Questions (`src/03\_business\_questions.py`, `v1.1`):\*\*

# 

# | # | Question | Verified Answer |

# |---|---|---|

# | Q1 | Delivered orders after cleaning (all 16 weeks) | \*\*316,981\*\* |

# | Q2 | Net GMV (GMV − refunds) by city since launch, ranked | 1. Bengaluru ₹32,123,771.74 · 2. Mumbai ₹29,164,027.49 · 3. Gurugram ₹17,017,372.66 · 4. Hyderabad ₹16,815,852.52 |

# | Q3 | Share of orders since launch that are night (%) | \*\*16.89%\*\* (29,343 / 173,726) |

# | Q4 | AOV (GMV) of night and day orders since launch | Night \*\*₹475.08\*\* · Day \*\*₹575.30\*\* |

# | Q5 | On-time % for night and day orders since launch | Night \*\*80.31%\*\* · Day \*\*66.58%\*\* |

# | Q6 | CM/order since launch (incl. all 896 store-nights) | Night \*\*−₹21.52\*\* · Day \*\*+₹97.17\*\* \*(refund-adj 22%: −₹24.36 · +₹94.88)\* |

# | Q7 | City with most negative CM per night order | \*\*Hyderabad (−₹52.14/order)\*\* |

# | Q8 | Night repeat rate (2+ night orders since launch) | \*\*85.72%\*\* (7,687 / 8,968) |

# | Q9 | Refund rate (refunded GMV / GMV) since launch | Night \*\*2.72%\*\* · Day \*\*1.81%\*\* |

# | Q10 | Duplicate order rows removed | \*\*3,702\*\* |

# | Q11 | Raw rows with timestamps in UTC | \*\*102,224\*\* |

# | Q12 | Experiment night orders/assigned user \& % lift | Free \*\*0.7467\*\* · Control \*\*0.6501\*\* · \*\*+14.85% lift\*\* |

# 

# \### Day 3 — Dec 23, 2026: A/B Experiment Readout \& Bonus Analyses (M4 \& Bonus)

# \- \*\*Commit:\*\* `feat(m4,bonus): add A/B experiment readout, novelty decay, DiD halo, and 4-week forecast`

# \- \*\*Verified Outputs (`src/04\_experiment\_analysis.py`):\*\*

# &#x20; - SRM check: `free\_delivery = 21,098` (50.23%) vs `control = 20,902` (49.77%), `chi2 = 0.915, p = 0.3389` (passed)

# &#x20; - City balance: `p = 0.4925` · Pre-orders `p = 0.8257` · Pre-GMV `p = 0.5337` · \*(small `pre\_active` imbalance: 86.82% vs 85.77%, `p = 0.0017`)\*

# &#x20; - Night conversion (ITT): `21.53%` vs `21.18%` (`+0.35 pp`, `p = 0.377`, NS)

# &#x20; - Night orders/user (ITT): `0.7467` vs `0.6501` (`+14.85%`, `p = 1.66e-10`)

# &#x20; - Night AOV: `₹475.54` vs `₹474.54` (`+₹0.99`, `p = 0.707`, NS)

# &#x20; - Night CM/order: `−₹32.91` vs `−₹8.31` (\*\*`−₹24.60/order`\*\*, `p < 1e-298`)

# &#x20; - Total Day+Night CM/user (ITT): `₹311.97` vs `₹326.13` (\*\*`−₹14.16/user`\*\*, `−4.34%`, `p = 8.43e-6`)

# &#x20; - Novelty decay: \*\*W9 +36.6% → W10 +27.2% → W11 +12.0% → W12 +14.4% → W13 +10.2% → W14 +12.5% → W15 +7.5% → W16 0.0%\*\*

# \- \*\*Verified Bonus Outputs (`src/05\_bonus\_analysis.py`):\*\*

# &#x20; - \*\*Bonus 1 (Daytime Halo DiD):\*\* Night users `3.454 → 3.439` (`−0.015`) vs Non-night `3.399 → 3.437` (`+0.038`); \*\*DiD = −0.053 (`p = 0.089`, NS)\*\*.

# &#x20; - \*\*Bonus 2 (4-Week Forecast, W17–W20):\*\* Linear trend `−51.6 orders/wk` (`R² = 0.705, p = 0.0091`) → \*\*3,436 / 3,384 / 3,332 / 3,281\*\* · Flat last-4-week mean: \*\*3,570/wk\*\* (95% band: `3,478–3,662`).

# 

# \### Day 4 — Dec 24, 2026: Live Streamlit Dashboard (Pending)

# \### Day 5 — Dec 25–26, 2026: Final PDF Report, CFO Memo \& Walkthrough Prep (Pending)

# 

# \---

# 

# \## How to Reproduce

# ```bash

# pip install -r requirements.txt

# python src/01\_data\_audit\_cleaning.py

# python src/02\_unit\_economics.py

# python src/03\_business\_questions.py

# python src/04\_experiment\_analysis.py

# python src/05\_bonus\_analysis.py

# ```

# 

# \## Live Links

# \- \*\*Dashboard:\*\* TBD (Day 4 — Streamlit Community Cloud)

# \- \*\*Report \& 1-Page CFO Memo:\*\* TBD (Day 5 — Public PDF in `reports/`)



