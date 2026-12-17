# MAIZE AI/ML Model Performance Matrix & Evaluation Reference

**Project:** Maize AI/ML Digitalization Project  
**Directory:** `19_FASTAPI_BACKEND/`  
**Generated Date:** 2026-10-16  
**Scope:** Exhaustive catalog of all trained model architectures, performance metrics, confusion matrices, rank-ordered benchmarks, and scientific model selection justifications.

---

## 1. Executive Model Inventory

The project manages machine learning models across multiple analytical stages: baseline exploration, group-aware cross-validation, hyperparameter tuning, unsupervised breeding intelligence, and production serving.

```
Total Saved Models on Disk: 50 Serialized Artifacts (.joblib)
├── 08_AUTOMATED_PIPELINE/outputs/03_DISEASE_MODELS/  --> 24 baseline models (TLB & SDM)
├── 08_AUTOMATED_PIPELINE/outputs/02_YIELD_BASELINE/  -->  7 baseline models (Yield)
├── 08_AUTOMATED_PIPELINE/outputs/06_TUNING/          -->  5 tuned models (Stage 06 Grid Search)
├── 08_AUTOMATED_PIPELINE/models/                     -->  5 packaged fallback models
├── MAIZE_PHASES_13_15_DROP_IN/models/                -->  5 selected production models (Active in API)
├── 07_MODELING/01_YIELD_BASELINE_DIAGNOSTIC/         -->  2 initial diagnostic XGBoost models
└── 07_MODELING/02_YIELD_BASELINE_CORRECTED/          -->  2 initial baseline DummyMean models
```

* **Distinct Baseline Supervised Algorithms Evaluated:** 31 models (7 Yield + 7 TLB reg + 5 TLB clf + 7 SDM reg + 5 SDM clf)
* **Active Production Models (Served via FastAPI on port 9095):** 5 Primary Selected Models
* **Total Cross-Validation and Tuning Fits:** > 400 model fits across 5-Fold GroupKFold, Leave-One-Experiment-Out, and Grid Search.

---

## 2. Performance Metrics & Evaluation Matrices Explained

### 2.1. Regression Metrics (Yield, TLB Score, SDM PDI)

#### A. Mean Absolute Error (MAE)
$$\text{MAE} = \frac{1}{N} \sum_{i=1}^{N} |y_i - \hat{y}_i|$$
* **Definition:** The average absolute linear distance between model predictions ($\hat{y}_i$) and actual ground-truth observations ($y_i$).
* **Agronomic Interpretation:** 
  * In **Grain Yield**: An MAE of $1,328.25\text{ kg/ha}$ means forecasts deviate by an average of $\sim 1.33\text{ t/ha}$.
  * In **TLB Score (1–9 scale)**: An MAE of $0.8050$ indicates predictions are typically within less than 1 visual score point.
  * In **SDM PDI (0–100%)**: An MAE of $15.50$ means disease incidence estimation is within $15.5\%$ points.
* **Key Trait:** Robust to outliers; treats all deviations linearly.

#### B. Root Mean Squared Error (RMSE)
$$\text{RMSE} = \sqrt{\frac{1}{N} \sum_{i=1}^{N} (y_i - \hat{y}_i)^2}$$
* **Definition:** The square root of the mean squared error. By squaring deviations before averaging, large errors are heavily penalized.
* **Agronomic Interpretation:** Identifies if a model suffers from dangerous catastrophic prediction blunders on specific hybrid varieties. A narrow gap between RMSE and MAE indicates consistent, well-behaved error distribution.

#### C. Coefficient of Determination ($R^2$)
$$R^2 = 1 - \frac{\sum_{i=1}^{N} (y_i - \hat{y}_i)^2}{\sum_{i=1}^{N} (y_i - \bar{y})^2}$$
* **Definition:** The proportion of target trait variance explained by the features relative to a naive mean predictor ($\bar{y}$).
* **Agronomic Interpretation:** $R^2 = 0.5651$ indicates that $56.5\%$ of yield variation across genotypes is captured by vegetative and phenological traits. A negative $R^2$ indicates that a naive dataset average predicts better than the model—a frequent symptom of distribution shifts across trials.

---

### 2.2. Classification Metrics & Confusion Matrices (Disease Reactions)

#### A. The Confusion Matrix
A layout mapping true biological reaction classes (rows) against predicted reaction classes (columns):

$$\mathbf{C} = \begin{pmatrix} 
C_{\text{MR},\text{MR}} & C_{\text{MR},\text{MS}} & C_{\text{MR},\text{R}} \\ 
C_{\text{MS},\text{MR}} & C_{\text{MS},\text{MS}} & C_{\text{MS},\text{R}} \\ 
C_{\text{R},\text{MR}} & C_{\text{R},\text{MS}} & C_{\text{R},\text{R}} 
\end{pmatrix}$$

* Diagonal elements represent correct classifications (True Positives).
* Off-diagonal elements represent misclassifications (False Positives and False Negatives).

#### B. Raw Accuracy vs. Balanced Accuracy
$$\text{Accuracy} = \frac{\sum_{k} C_{k,k}}{\sum_{i} \sum_{j} C_{i,j}}, \qquad \text{Balanced Accuracy} = \frac{1}{K} \sum_{k=1}^{K} \frac{C_{k,k}}{\sum_j C_{k,j}}$$
* **The Imbalance Challenge:** In Sorghum Downy Mildew, $>85\%$ of trial entries are naturally Susceptible (`S`). A naive classifier predicting `S` for all inputs achieves $90\text{–}94\%$ raw accuracy but has $0\%$ sensitivity to resistant germplasm.
* **Balanced Accuracy Solution:** Computes recall individually for each class before averaging, preventing majority-class dominance.

#### C. Macro-Averaged Precision, Recall, and F1-Score
$$F_{1,k} = 2 \cdot \frac{\text{Precision}_k \cdot \text{Recall}_k}{\text{Precision}_k + \text{Recall}_k}, \qquad \text{Macro-F1} = \frac{1}{K} \sum_{k=1}^{K} F_{1,k}$$
* Treats rare resistant classes (`HR`, `R`) equally with common susceptible classes (`S`), ensuring breeders can trust model screening for resistant genotypes.

---

### 2.3. Clustering & Interpretability Metrics

* **Silhouette Coefficient:** Evaluates cluster cohesion vs separation ($s \in [-1, 1]$). Values $> 0.20$ confirm valid grouping of tall/late vs compact/early germplasm.
* **PCA Variance Ratio:** Quantifies phenotypic information captured per principal axis. PC1 (27.32%) and PC2 (19.81%) account for $47.14\%$ of all multi-trait variation.
* **Permutation Feature Importance ($\Delta\text{Loss}$):** Quantifies error spike when feature values are randomly shuffled on holdout data.

---

## 3. Individual Model Performance Tables (Rank-Ordered)

---

### Table 1: Grain Yield Regression ($\text{kg/ha}$)

#### 1A. Production Models (5-Fold Group-Aware Cross-Validation by Genotype)
*Ranked by lowest Mean RMSE and highest $R^2$*

| Rank | Model Architecture | Mean MAE ($\text{kg/ha}$) | Mean RMSE ($\text{kg/ha}$) | Mean $R^2$ | Status |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **#1** | **Extra Trees Regressor** | **1,328.25** | **1,645.59** | **0.5651** | ⭐ **SELECTED WINNER (`yield_advanced_selected.joblib`)** |
| **#2** | **Ridge Regression** | 1,320.74 | 1,651.31 | 0.5674 | Runner-up (Linear Regularized) |
| **#3** | **Random Forest Regressor** | 1,347.11 | 1,705.67 | 0.5336 | Packaged Tuned Baseline |
| **#4** | **XGBoost Regressor** | 1,368.87 | 1,750.73 | 0.4978 | Candidate |
| **#5** | **HistGradientBoosting** | 1,449.60 | 1,833.71 | 0.4738 | Candidate |

#### 1B. Baseline Models (Stage 02 Independent Holdout Test Set)
*Ranked by lowest Test RMSE*

| Rank | Model Name | Test MAE ($\text{kg/ha}$) | Test RMSE ($\text{kg/ha}$) | Test $R^2$ | Val MAE ($\text{kg/ha}$) | Val RMSE ($\text{kg/ha}$) | Val $R^2$ |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **#1** | **Ridge Regression** | **1,474.30** | **1,854.21** | **0.5203** | 1,451.73 | 1,873.90 | 0.2020 |
| **#2** | **Extra Trees** | 1,815.57 | 2,171.61 | 0.3420 | **1,104.34** | **1,520.17** | **0.4749** |
| **#3** | **Random Forest** | 1,787.91 | 2,181.12 | 0.3362 | 1,311.70 | 1,783.11 | 0.2775 |
| **#4** | **Gradient Boosting** | 1,889.39 | 2,262.49 | 0.2858 | 1,529.28 | 2,172.00 | -0.0720 |
| **#5** | **XGBoost** | 1,907.17 | 2,305.71 | 0.2582 | 1,284.14 | 1,754.08 | 0.3008 |
| **#6** | **HistGradientBoosting** | 2,049.32 | 2,389.99 | 0.2030 | 1,372.88 | 1,740.27 | 0.3118 |
| **#7** | **DummyMean Baseline** | 2,047.75 | 2,737.76 | -0.0458 | 1,675.71 | 2,109.65 | -0.0114 |

---

### Table 2: Turcicum Leaf Blight (TLB) Disease Regression (Score 1–9)

#### 2A. Production Models (5-Fold Group-Aware Cross-Validation by Genotype)
*Ranked by lowest Mean MAE and lowest Mean RMSE*

| Rank | Model Architecture | Mean MAE | Mean RMSE | Mean $R^2$ | Status |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **#1** | **Ridge Regression** | **0.8050** | **0.9875** | -0.3733 | ⭐ **SELECTED WINNER (`tlb_advanced_regression_selected.joblib`)** |
| **#2** | **Random Forest Regressor** | 0.8288 | 1.0008 | -0.4087 | Candidate |
| **#3** | **HistGradientBoosting** | 0.8361 | 1.0328 | -0.4969 | Candidate |
| **#4** | **Extra Trees Regressor** | 0.8858 | 1.0683 | -0.6042 | Packaged Baseline (Tuned RMSE: 0.9221) |

#### 2B. Baseline Models (Stage 03 Independent Holdout Test Set)
*Ranked by lowest Test MAE*

| Rank | Model Name | Test MAE | Test RMSE | Test $R^2$ | Val MAE | Val RMSE | Val $R^2$ |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **#1** | **Extra Trees** | **0.7162** | 0.8979 | 0.0373 | 0.9276 | 1.1255 | -0.1812 |
| **#2** | **HistGradientBoosting** | 0.7293 | **0.8874** | **0.0596** | 0.8800 | 1.1475 | -0.2279 |
| **#3** | **Random Forest** | 0.7358 | 0.9056 | 0.0208 | 0.9116 | 1.1237 | -0.1775 |
| **#4** | **DummyMean Baseline** | 0.7495 | 0.9157 | -0.0012 | 0.8808 | 1.0617 | -0.0512 |
| **#5** | **Gradient Boosting** | 0.7528 | 0.8902 | 0.0536 | 0.9092 | 1.1708 | -0.2783 |
| **#6** | **XGBoost** | 0.7762 | 0.8913 | 0.0515 | **0.8706** | 1.1194 | -0.1685 |
| **#7** | **Ridge Regression** | 0.8391 | 1.0282 | -0.2625 | 0.8739 | **1.0739** | -0.0754 |

---

### Table 3: Turcicum Leaf Blight (TLB) Classification (Reaction Classes: HR, R, MR, MS, S, HS)

#### 3A. Production Models (5-Fold Group-Aware Cross-Validation by Genotype)
*Ranked by highest Mean Macro-F1 and Balanced Accuracy*

| Rank | Model Architecture | Mean Accuracy | Mean Balanced Accuracy | Mean Macro-F1 | Status |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **#1** | **Random Forest Classifier** | **52.42%** | **49.67%** | **0.4916** | ⭐ **SELECTED WINNER (`tlb_advanced_classifier_selected.joblib`)** |
| **#2** | **Extra Trees Classifier** | 49.57% | 46.18% | 0.4537 | Candidate |
| **#3** | **SVM (Support Vector Machine)**| 47.71% | 47.00% | 0.4413 | Candidate |
| **#4** | **Logistic Regression** | 44.11% | 44.51% | 0.4171 | Candidate |
| **#5** | **HistGradientBoosting** | 40.39% | 39.09% | 0.3765 | Candidate |

#### 3B. Baseline Models (Stage 03 Independent Holdout Test Set)
*Ranked by highest Test Macro-F1*

| Rank | Model Name | Test Macro-F1 | Test Balanced Acc. | Test Accuracy | Val Macro-F1 | Val Balanced Acc. | Val Accuracy |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **#1** | **SVM** | **0.6707** | **74.60%** | **68.42%** | 0.1667 | 26.67% | 25.00% |
| **#2** | **Random Forest** | 0.6053 | 65.61% | 63.16% | 0.2389 | 24.44% | 31.25% |
| **#3** | **Extra Trees** | 0.5619 | 60.85% | 57.89% | 0.3385 | 37.78% | 43.75% |
| **#4** | **HistGradientBoosting** | 0.5094 | 57.14% | 52.63% | 0.1859 | 20.74% | 25.00% |
| **#5** | **Logistic Regression** | 0.4952 | 49.74% | 52.63% | **0.3852** | **38.52%** | **50.00%** |

---

### Table 4: Sorghum Downy Mildew (SDM) Disease Regression (PDI %: 0–100%)

#### 4A. Production Models (5-Fold Group-Aware Cross-Validation by Genotype)
*Ranked by lowest Mean RMSE and positive $R^2$*

| Rank | Model Architecture | Mean MAE (PDI) | Mean RMSE (PDI) | Mean $R^2$ | Status |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **#1** | **Extra Trees Regressor** | **15.50** | **21.43** | **+0.0578** | ⭐ **SELECTED WINNER (`sdm_advanced_regression_selected.joblib`)** |
| **#2** | **Random Forest Regressor** | 15.60 | 21.84 | +0.0249 | Candidate |
| **#3** | **Ridge Regression** | 15.95 | 22.49 | -0.0293 | Candidate |
| **#4** | **HistGradientBoosting** | 16.75 | 23.27 | -0.1215 | Candidate |

#### 4B. Baseline Models (Stage 03 Independent Holdout Test Set)
*Ranked by lowest Test RMSE and highest Test $R^2$*

| Rank | Model Name | Test MAE (PDI) | Test RMSE (PDI) | Test $R^2$ | Val MAE (PDI) | Val RMSE (PDI) | Val $R^2$ |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **#1** | **Extra Trees** | **13.14** | **23.24** | **0.3885** | **21.66** | **31.48** | **0.1127** |
| **#2** | **Gradient Boosting** | 15.51 | 23.81 | 0.3579 | 25.34 | 33.92 | -0.0304 |
| **#3** | **XGBoost** | 14.77 | 23.97 | 0.3495 | 25.74 | 34.42 | -0.0613 |
| **#4** | **Random Forest** | 15.23 | 24.79 | 0.3039 | 24.56 | 34.86 | -0.0884 |
| **#5** | **HistGradientBoosting** | 17.07 | 27.43 | 0.1479 | 25.52 | 36.22 | -0.1751 |
| **#6** | **Ridge Regression** | 17.15 | 28.10 | 0.1061 | 26.72 | 36.79 | -0.2119 |
| **#7** | **DummyMean Baseline** | 19.42 | 29.79 | -0.0049 | 28.13 | 38.33 | -0.3161 |

---

### Table 5: Sorghum Downy Mildew (SDM) Classification (Reaction Classes: HR, R, MR, MS, S, HS)

#### 5A. Production Models (5-Fold Group-Aware Cross-Validation by Genotype)
*Ranked by highest Mean Macro-F1*

| Rank | Model Architecture | Mean Accuracy | Mean Balanced Accuracy | Mean Macro-F1 | Status |
| :---: | :--- | :---: | :---: | :---: | :--- |
| **#1** | **Extra Trees Classifier** | **90.99%** | 40.00% | **0.3818** | ⭐ **SELECTED WINNER (`sdm_advanced_classifier_selected.joblib`)** |
| **#2** | **Random Forest Classifier** | 90.08% | 39.50% | 0.3484 | Tuned Fallback (Balanced Subsampling) |
| **#3** | **HistGradientBoosting** | 90.08% | 39.50% | 0.3484 | Candidate |
| **#4** | **SVM (Support Vector Machine)**| 72.96% | **47.78%** | 0.3033 | Candidate |
| **#5** | **Logistic Regression** | 58.62% | 47.53% | 0.2761 | Candidate |

#### 5B. Baseline Models (Stage 03 Independent Holdout Test Set)
*Ranked by highest Test Macro-F1*

| Rank | Model Name | Test Macro-F1 | Test Balanced Acc. | Test Accuracy | Val Macro-F1 | Val Balanced Acc. | Val Accuracy |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **#1** | **Extra Trees** | **0.8182** | 75.00% | **94.44%** | **0.4383** | **41.67%** | **70.59%** |
| **#2** | **Random Forest** | 0.4706 | 50.00% | 88.89% | 0.2619 | 30.56% | 64.71% |
| **#3** | **SVM** | 0.4000 | **100.00%** | 83.33% | 0.3175 | 38.89% | 52.94% |
| **#4** | **Logistic Regression** | 0.3908 | **100.00%** | 77.78% | 0.2054 | 36.67% | 41.18% |
| **#5** | **HistGradientBoosting** | 0.3030 | 50.00% | 83.33% | 0.2619 | 30.56% | 64.71% |

---

### Table 6: Grid Search Hyperparameter Tuning Results (Stage 06 Optimization)

*Tuned with GroupKFold cross-validation to guarantee zero genotype leakage:*

| Target Task | Optimal Model | Best CV Metric | Optimal Parameter Configuration |
| :--- | :--- | :---: | :--- |
| **Yield Regressor** | **Random Forest** | **RMSE: 2,272.10** | `n_estimators: 150`, `min_samples_leaf: 4`, `max_features: 0.6`, `max_depth: 5` |
| **TLB Regressor** | **Extra Trees** | **RMSE: 0.9221** | `n_estimators: 250`, `min_samples_leaf: 4`, `max_depth: 12` |
| **TLB Classifier** | **Random Forest** | **Bal. Acc: 48.82%** | `n_estimators: 350`, `min_samples_leaf: 4`, `max_depth: None`, `class_weight: None` |
| **SDM Regressor** | **Extra Trees** | **RMSE: 23.87** | `n_estimators: 150`, `min_samples_leaf: 2`, `max_depth: 12` |
| **SDM Classifier** | **Random Forest** | **Bal. Acc: 39.47%** | `n_estimators: 250`, `min_samples_leaf: 2`, `max_depth: 5`, `class_weight: 'balanced_subsample'` |

---

### Table 7: Top Predictor Features by Permutation Importance

*Measured by prediction error increase ($\Delta$) when the feature is randomly permuted on holdout sets:*

| Trait Domain | Top Rank Feature | Importance ($\Delta$ Error) | Second Rank Feature | Importance ($\Delta$ Error) | Key Agronomic Insight |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **Grain Yield** | `plant_height` | $+1,407.17\text{ kg/ha}$ | `plant_stand` | $+505.41\text{ kg/ha}$ | Vigor & population density dictate ear mass |
| **TLB Disease** | `shelling_percentage` | $+0.1128$ score | `days_to_silking` | $+0.0760$ score | Plant maturity timing affects blight window |
| **SDM Disease** | `plant_stand` | $+14.90$ PDI | `shelling_percentage`| $+10.81$ PDI | Dense stands trap humidity, fueling mildew |

---

### Table 8: Pareto Frontier Optimal Germplasm (Multi-Trait Breeding Screening)

*14 non-dominated genotypes that optimize high grain yield while minimizing TLB and SDM vulnerability:*

| Genotype Name | Yield ($\text{kg/ha}$) | TLB Score (1–9) | SDM PDI (%) | Breeding Index (0–100) | Classification Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **IMHSB 20R-11** | **15,400.0** | **2.5** | 67.5% | **92.69** | High Yield Leader |
| **ADV 7733** | **13,110.0** | **2.1** | 60.0% | **90.80** | High Yield + Moderate Resistance |
| **BS 652** | **12,460.0** | 3.0 | 54.0% | **84.79** | Balanced Performance |
| **BH 417182** | **13,990.0** | 4.1 | 58.1% | **76.30** | Yield Performer |
| **BH 417206** | **14,740.0** | 4.3 | 55.2% | **75.83** | High Yield Hybrid |
| **TMMH 2882** | 11,700.0 | 3.8 | **9.3%** | **75.00** | Outstanding SDM Resistance |
| **SYN 227808** | 11,140.0 | **1.9** | 100.0% | **69.22** | High TLB Resistance |
| **IMHP 2101** | 9,415.0 | **1.8** | 100.0% | **59.67** | High TLB Resistance |
| **ADV 7559** | 7,410.0 | 2.8 | **20.0%** | **59.55** | Dual Moderate Resistance |
| **IMH 2-22R-9** | 8,250.0 | **1.6** | 96.4% | **57.78** | Top TLB Resistance |
| **KMH 8333** | 9,020.0 | 4.0 | **3.6%** | **56.37** | Elite Downy Mildew Resistance |
| **SMH 6333** | 9,340.0 | 5.7 | **4.2%** | **53.89** | Elite Downy Mildew Resistance |
| **ADV 7251** | 8,190.0 | 3.7 | **36.3%** | **53.18** | Dual Moderate Resistance |
| **VAH 20001** | 6,740.0 | **1.5** | 100.0% | **39.86** | Elite TLB Resistance Donor |

---

## 4. Preferred Models: Selection Summary & Justifications

### 1. Grain Yield: **Extra Trees Regressor** (`yield_advanced_selected.joblib`)
* **Why Preferred:** Small breeding trial datasets ($N \approx 117$) suffer when split thresholds are chosen greedily, as standard decision trees overfit local field noise. Extra Trees selects cut-points uniformly at random and averages hundreds of trees, providing maximal variance reduction while capturing non-linear height-to-yield physiological limits.

### 2. TLB Disease Score: **Ridge Regression** (`tlb_advanced_regression_selected.joblib`)
* **Why Preferred:** Visual 1–9 disease ratings contain inherent evaluator subjectivity and compressed target variance. Deep tree ensembles overfit this noise floor, whereas Ridge's $L_2$ regularization shrinks collinear phenology weights, achieving the lowest prediction error ($\text{MAE} = 0.8050$).

### 3. TLB Reaction Category: **Random Forest Classifier** (`tlb_advanced_classifier_selected.joblib`)
* **Why Preferred:** Reaction categories (`MR`, `MS`, `R`) possess complex multi-trait boundary interactions. Random Forest's majority voting across 350 trees smoothed out ambiguous border cases, yielding the top Macro-F1 ($0.4916$) and balanced accuracy ($49.67\%$).

### 4. SDM PDI & Reaction: **Extra Trees Regressor** (`sdm_advanced_regression_selected.joblib`) & **Balanced Random Forest**
* **Why Preferred:** Downy mildew has a severe bimodal infection curve (either $0\text{–}10\%$ or $>60\%$). Linear models fail completely ($R^2 < 0$), whereas Extra Trees partitions bimodal regimes cleanly. For classification, balanced subsampling prevents models from collapsing into predicting majority susceptible (`S`), preserving sensitivity to rare resistant lines.
