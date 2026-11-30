# %% [markdown]
# # ISA 4060 – Analytical Methods (10 methods)
# Are MLB pitchers over/underpaid relative to performance? Data: Statcast 2023-24 (1.49M pitches) joined to 2024 salaries.
# Upload `modeling_data.csv` and `monthly_trend.csv` (exported from SQL Server) to Colab first.

# %%
import os, warnings
import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
import statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.stats.outliers_influence import variance_inflation_factor
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import silhouette_score, roc_auc_score, accuracy_score, confusion_matrix
warnings.filterwarnings('ignore'); sns.set_theme(style='whitegrid')
os.makedirs('figures', exist_ok=True)
def save(name): plt.tight_layout(); plt.savefig(f'figures/{name}.png', dpi=150); plt.show()

# %% [markdown]
# ## Data prep

# %%
MODEL_COLS = ['pitcher','player_name','team','salary','salary_source','pitches','games','pitches_per_game','batters_faced',
              'avg_velo','avg_fastball_velo','avg_spin','avg_exit_velo_allowed','k_rate','bb_rate','whiff_rate','hard_hit_rate']
TREND_COLS = ['game_year','game_month','pitches','avg_fastball_velo','avg_spin','avg_exit_velo','hard_hit_rate']

def read_csv_any(path, cols):
    """Read a CSV whether or not SSMS saved a header row (adds the column names if they are missing)."""
    d = pd.read_csv(path, header=None, encoding='utf-8-sig')
    if str(d.iloc[0, 0]).strip().lower() == cols[0]:           # file already has a header row
        return pd.read_csv(path, encoding='utf-8-sig')
    d.columns = cols
    return d

raw = read_csv_any('modeling_data.csv', MODEL_COLS)
for c in MODEL_COLS[3:4] + MODEL_COLS[5:9] + MODEL_COLS[9:]:
    raw[c] = pd.to_numeric(raw[c], errors='coerce')
FEATS = ['avg_fastball_velo','avg_spin','k_rate','bb_rate','whiff_rate','hard_hit_rate','avg_exit_velo_allowed']
df = raw.dropna(subset=FEATS+['salary']).copy()
df['role'] = np.where(df.pitches_per_game >= 40, 'Starter', 'Reliever')
df['is_starter'] = (df.role == 'Starter').astype(int)
df['salary_m'] = df.salary / 1e6
df['log_salary'] = np.log(df.salary)
df['log_bf'] = np.log(df.batters_faced)
main = df[df.salary_source == 'usatoday'].copy()      # main sample: real salaries only
print(f'All rows: {len(df)} | main sample (real salaries): {len(main)} | assumed-minimum rows: {len(df)-len(main)}')

# %% [markdown]
# ## Method 1 – Descriptive statistics
# **Purpose:** summarize center and spread of salary and performance, and show how skewed salary is (which justifies logging it).

# %%
cols = ['salary_m','batters_faced','avg_fastball_velo','avg_spin','k_rate','bb_rate','whiff_rate','hard_hit_rate','avg_exit_velo_allowed']
d = main[cols].describe().T
d['median'] = main[cols].median(); d['mode'] = main[cols].round(3).mode().iloc[0]; d['range'] = d['max']-d['min']
d['skew'] = main[cols].skew()
print(d[['count','mean','median','mode','std','min','max','range','skew']].round(3))
print('\nBy role:'); print(main.groupby('role')[['salary_m','k_rate','bb_rate','avg_fastball_velo']].agg(['count','mean','median']).round(3))

# %% [markdown]
# ## Method 2 – Data visualization
# **Purpose:** see distributions, group differences and relationships before modeling.

# %%
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
sns.histplot(main.salary_m, bins=30, ax=ax[0]); ax[0].set_title('Salary ($M) – heavily right-skewed')
sns.histplot(main.log_salary, bins=30, ax=ax[1]); ax[1].set_title('log(Salary) – closer to normal')
sns.boxplot(data=main, x='role', y='salary_m', ax=ax[2]); ax[2].set_title('Salary by role'); ax[2].set_yscale('log')
save('m2_distributions')
fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
sns.scatterplot(data=main, x='k_rate', y='log_salary', hue='role', ax=ax[0]); ax[0].set_title('Strikeout rate vs log salary')
sns.scatterplot(data=main, x='avg_fastball_velo', y='log_salary', hue='role', ax=ax[1]); ax[1].set_title('Fastball velocity vs log salary')
save('m2_scatter')

# %% [markdown]
# ## Method 3 – Correlation analysis
# **Purpose:** identify which performance metrics move with salary and flag multicollinearity before regression.

# %%
cm = main[['log_salary','log_bf']+FEATS].corr()
plt.figure(figsize=(9,7)); sns.heatmap(cm, annot=True, fmt='.2f', cmap='RdBu_r', center=0); plt.title('Correlation matrix (Pearson)')
save('m3_corr')
print(cm['log_salary'].drop('log_salary').sort_values(ascending=False).round(3))
sp = {f: stats.spearmanr(main[f], main.log_salary)[0] for f in FEATS}
print('\nSpearman vs log_salary:', {k: round(v,3) for k,v in sp.items()})

# %% [markdown]
# ## Method 4 – Linear regression ("fair market salary" model)
# **Purpose:** the core model. Predict log salary from performance + workload; residual = actual − predicted. Positive = overpaid, negative = underpaid.

# %%
formula = 'log_salary ~ avg_fastball_velo + k_rate + bb_rate + hard_hit_rate + log_bf + is_starter'
ols = smf.ols(formula, data=main).fit(cov_type='HC3')
print(ols.summary().tables[1]); print(f'R² = {ols.rsquared:.3f} | adj R² = {ols.rsquared_adj:.3f} | n = {int(ols.nobs)}')
X = sm.add_constant(main[['avg_fastball_velo','k_rate','bb_rate','hard_hit_rate','log_bf','is_starter']])
print('\nVIF:', {c: round(variance_inflation_factor(X.values, i),2) for i, c in enumerate(X.columns) if c != 'const'})
main['pred_log'] = ols.fittedvalues; main['resid'] = ols.resid
main['pred_salary_m'] = np.exp(main.pred_log)/1e6
main['gap_m'] = main.salary_m - main.pred_salary_m          # +$ = overpaid
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
sns.scatterplot(data=main, x='pred_log', y='log_salary', hue='role', ax=ax[0]); lim = [main.log_salary.min(), main.log_salary.max()]
ax[0].plot(lim, lim, 'k--'); ax[0].set_title('Predicted vs actual log salary')
sns.scatterplot(x=main.pred_log, y=main.resid, ax=ax[1]); ax[1].axhline(0, color='k', ls='--'); ax[1].set_title('Residuals vs fitted')
save('m4_regression')
cols_show = ['player_name','team','role','salary_m','pred_salary_m','gap_m']
print('\nMost OVERPAID:'); print(main.nlargest(10,'gap_m')[cols_show].round(2).to_string(index=False))
print('\nMost UNDERPAID:'); print(main.nsmallest(10,'gap_m')[cols_show].round(2).to_string(index=False))
team = main[main.team!='Unknown'].groupby('team').agg(pitchers=('gap_m','size'), payroll_m=('salary_m','sum'), net_gap_m=('gap_m','sum')).query('pitchers>=5').sort_values('net_gap_m')
print('\nTeam rollup (net $M over/under expected):'); print(team.round(1))
team.net_gap_m.plot(kind='barh', figsize=(8,8), color=np.where(team.net_gap_m>0,'#c0392b','#2e86c1')); plt.title('Net pitcher overpay by team ($M)'); plt.xlabel('+ = overpaying'); save('m4_team')
# robustness: include assumed-minimum rows
rob = smf.ols(formula, data=df).fit(cov_type='HC3'); print(f'\nRobustness (incl. assumed-min rows): R²={rob.rsquared:.3f}, n={int(rob.nobs)}')

# %% [markdown]
# ## Method 5 – Logistic regression
# **Purpose:** binary outcome – does performance predict whether a pitcher is a high earner (≥ $5M)? Odds ratios show which skills the market rewards.

# %%
main['high_paid'] = (main.salary >= 5e6).astype(int)
lf = ['avg_fastball_velo','k_rate','bb_rate','hard_hit_rate','log_bf']
Z = pd.DataFrame(StandardScaler().fit_transform(main[lf]), columns=lf, index=main.index)
lg = sm.Logit(main.high_paid, sm.add_constant(Z)).fit(disp=0)
print(pd.DataFrame({'odds_ratio_per_1SD': np.exp(lg.params), 'p': lg.pvalues}).round(3))
Xtr, Xte, ytr, yte = train_test_split(Z, main.high_paid, test_size=.3, random_state=42, stratify=main.high_paid)
clf = LogisticRegression(max_iter=1000).fit(Xtr, ytr); pr = clf.predict_proba(Xte)[:,1]
print(f'\nHigh-paid share: {main.high_paid.mean():.1%} | test accuracy {accuracy_score(yte, clf.predict(Xte)):.3f} | AUC {roc_auc_score(yte, pr):.3f}')
print(confusion_matrix(yte, clf.predict(Xte)))

# %% [markdown]
# ## Method 6 – Time-series analysis
# **Purpose:** check month-by-month trends in pitch-level velocity and contact quality across 2023–24 (uses all 1.49M pitches via SQL aggregation).

# %%
ts = read_csv_any('monthly_trend.csv', TREND_COLS); ts = ts[ts.pitches >= 50000].copy()   # drop partial months (late March / early October)
ts = ts; ts['date'] = pd.to_datetime(dict(year=ts.game_year, month=ts.game_month, day=1))
ts = ts.sort_values('date'); ts['t'] = range(len(ts))
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
for a, c, t in zip(ax, ['avg_fastball_velo','avg_exit_velo','hard_hit_rate'], ['Fastball velocity (mph)','Avg exit velocity (mph)','Hard-hit rate']):
    a.plot(ts.date, ts[c], marker='o'); a.set_title(t); a.tick_params(axis='x', rotation=45)
save('m6_timeseries')
for c in ['avg_fastball_velo','avg_exit_velo','hard_hit_rate']:
    m = sm.OLS(ts[c], sm.add_constant(ts.t)).fit(); print(f'{c}: slope/month = {m.params["t"]:.4f}, p = {m.pvalues["t"]:.3f}')
print('\nMonth seasonality (avg fastball velo, both years):'); print(ts.groupby('game_month').avg_fastball_velo.mean().round(2))

# %% [markdown]
# ## Method 7 – Clustering (k-means)
# **Purpose:** find natural pitcher archetypes from performance alone, then see whether salary follows the archetypes.

# %%
cf = ['avg_fastball_velo','avg_spin','k_rate','bb_rate','whiff_rate','hard_hit_rate','avg_exit_velo_allowed']
Zc = StandardScaler().fit_transform(main[cf])
sil = {k: silhouette_score(Zc, KMeans(k, n_init=10, random_state=42).fit_predict(Zc)) for k in range(2,8)}
print('Silhouette by k:', {k: round(v,3) for k,v in sil.items()})
K = 4; main['cluster'] = KMeans(K, n_init=10, random_state=42).fit_predict(Zc)
prof = main.groupby('cluster').agg(n=('pitcher','size'), starters=('is_starter','mean'), salary_median_m=('salary_m','median'), resid_mean=('resid','mean'), **{f: (f,'mean') for f in cf}).round(3)
print(prof)

# %% [markdown]
# ## Method 8 – t-test and ANOVA
# **Purpose:** test whether mean log salary differs between starters and relievers (Welch t-test) and across clusters (one-way ANOVA).

# %%
a, b = main[main.role=='Starter'].log_salary, main[main.role=='Reliever'].log_salary
t, p = stats.ttest_ind(a, b, equal_var=False); print(f'Welch t-test log salary Starter vs Reliever: t={t:.2f}, p={p:.4g} | median $M: {a.pipe(np.exp).median()/1e6:.2f} vs {b.pipe(np.exp).median()/1e6:.2f}')
groups = [g.log_salary.values for _, g in main.groupby('cluster')]
F, p = stats.f_oneway(*groups); print(f'ANOVA log salary across {K} clusters: F={F:.2f}, p={p:.4g}')
aov = sm.stats.anova_lm(smf.ols('log_salary ~ C(cluster)', data=main).fit(), typ=2); print(aov.round(4))

# %% [markdown]
# ## Method 9 – Principal component analysis
# **Purpose:** reduce the seven correlated skill metrics to a few "talent" dimensions and see which one salary tracks.

# %%
pca = PCA().fit(Zc); ev = pca.explained_variance_ratio_
print('Explained variance:', ev.round(3), '| cumulative:', ev.cumsum().round(3))
load = pd.DataFrame(pca.components_[:3].T, index=cf, columns=['PC1','PC2','PC3']).round(3); print(load)
sc = pca.transform(Zc); main['pc1'], main['pc2'] = sc[:,0], sc[:,1]
print('\nCorr of PCs with log_salary:', {f'PC{i+1}': round(np.corrcoef(sc[:,i], main.log_salary)[0,1],3) for i in range(3)})
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
ax[0].plot(range(1, len(ev)+1), ev.cumsum(), marker='o'); ax[0].set_title('Cumulative variance explained'); ax[0].set_xlabel('Component')
sns.scatterplot(data=main, x='pc1', y='pc2', hue='role', size='salary_m', ax=ax[1]); ax[1].set_title('Pitchers in PC space')
save('m9_pca')

# %% [markdown]
# ## Method 10 – Hypothesis-specific tests (Mann-Whitney U and chi-square)
# **H1:** Starters and relievers are paid equally relative to performance (residuals differ?) – Mann-Whitney U (residuals are not normal).
# **H2:** Being overpaid is independent of role – chi-square test of independence.

# %%
r_s, r_r = main[main.role=='Starter'].resid, main[main.role=='Reliever'].resid
u, p = stats.mannwhitneyu(r_s, r_r, alternative='two-sided')
print(f'Mann-Whitney U on residuals: U={u:.0f}, p={p:.4g} | median resid Starter {r_s.median():.3f}, Reliever {r_r.median():.3f}')
main['overpaid'] = np.where(main.resid > 0, 'Overpaid', 'Underpaid')
ct = pd.crosstab(main.role, main.overpaid); chi2, p, dof, _ = stats.chi2_contingency(ct)
print(ct); print(f'Chi-square: χ²={chi2:.2f}, dof={dof}, p={p:.4g}')
sns.boxplot(data=main, x='role', y='resid'); plt.axhline(0, color='k', ls='--'); plt.title('Pay residual by role (+ = overpaid)'); save('m10_resid_role')
main.to_csv('model_results.csv', index=False)

# %% [markdown]
# ## Save the charts
# Zips the `figures` folder and downloads it (in Colab).

# %%
import shutil
shutil.make_archive('figures', 'zip', 'figures')
print(sorted(os.listdir('figures')))
try:
    from google.colab import files
    files.download('figures.zip')
except Exception as e:
    print('Not in Colab - the zip is saved as figures.zip in this folder.')
