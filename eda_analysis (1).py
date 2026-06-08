"""
=============================================================
AUTO MARKET PORTFOLIO PROJECT - FULL EDA ANALYSIS
Dataset: German Used Car Listings (eBay Kleinanzeigen)
Rows: 50,000 | Columns: 20
=============================================================
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

# ── Styling ──────────────────────────────────────────────────
sns.set_theme(style="whitegrid", palette="muted")
COLORS = ["#1E3A5F", "#2E86AB", "#A23B72", "#F18F01", "#C73E1D",
          "#3B1F2B", "#44BBA4", "#E94F37", "#393E41", "#F5A623"]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'figure.facecolor': 'white'})

print("=" * 60)
print("  USED CAR MARKET — DATA ANALYSIS PIPELINE")
print("=" * 60)

# ══════════════════════════════════════════════════════════════
# SECTION 1 — DATA LOADING & UNDERSTANDING
# ══════════════════════════════════════════════════════════════
print("\n[1] LOADING DATA...")
df = pd.read_csv('/mnt/user-data/uploads/autos.csv', encoding='latin1')

print(f"    Raw dataset: {df.shape[0]:,} rows × {df.shape[1]} columns")
print("\n  Column overview:")
for col in df.columns:
    nulls = df[col].isnull().sum()
    pct   = nulls / len(df) * 100
    dtype = df[col].dtype
    print(f"    {col:<25} dtype={str(dtype):<10} nulls={nulls:,} ({pct:.1f}%)")

# ══════════════════════════════════════════════════════════════
# SECTION 2 — DATA CLEANING
# ══════════════════════════════════════════════════════════════
print("\n[2] CLEANING DATA...")

# 2a — Fix price (strip $, commas → float)
df['price_clean'] = (df['price']
                     .str.replace(r'[\$,]', '', regex=True)
                     .astype(float))

# 2b — Fix odometer
df['odometer_km'] = (df['odometer']
                     .str.replace(r'[,km]', '', regex=True)
                     .astype(float))

# 2c — Parse dates
df['dateCrawled'] = pd.to_datetime(df['dateCrawled'])
df['dateCreated'] = pd.to_datetime(df['dateCreated'])
df['lastSeen']    = pd.to_datetime(df['lastSeen'])

# 2d — Drop irrelevant columns
df.drop(columns=['nrOfPictures', 'abtest', 'postalCode'], inplace=True)

# 2e — Filter outlier prices & implausible years
BEFORE = len(df)
df_clean = df[
    (df['price_clean'] > 100) & (df['price_clean'] < 150_000) &
    (df['yearOfRegistration'] >= 1990) & (df['yearOfRegistration'] <= 2016)
].copy()
AFTER = len(df_clean)
print(f"    Removed {BEFORE - AFTER:,} rows ({(BEFORE-AFTER)/BEFORE*100:.1f}%) — price/year outliers")

# 2f — Fill missing categoricals with 'Unknown'
for col in ['vehicleType', 'gearbox', 'fuelType', 'notRepairedDamage', 'model']:
    df_clean[col].fillna('unknown', inplace=True)

# 2g — Derived features
df_clean['car_age'] = 2016 - df_clean['yearOfRegistration']
df_clean['price_log'] = np.log1p(df_clean['price_clean'])

print(f"    Clean dataset: {len(df_clean):,} rows")
print(f"    Price range: ${df_clean['price_clean'].min():,.0f} – ${df_clean['price_clean'].max():,.0f}")
print(f"    Median price: ${df_clean['price_clean'].median():,.0f}")

df_clean.to_csv('/home/claude/auto_portfolio/autos_clean.csv', index=False)
print("    Saved: autos_clean.csv")

# ══════════════════════════════════════════════════════════════
# SECTION 3 — EDA VISUALISATIONS
# ══════════════════════════════════════════════════════════════
print("\n[3] GENERATING EDA CHARTS...")

# ─── Fig 1: Price Distribution ───────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
fig.suptitle("Price Distribution — Used Car Listings", fontsize=15, fontweight='bold', y=1.01)

axes[0].hist(df_clean['price_clean'], bins=60, color=COLORS[1], edgecolor='white', linewidth=0.4)
axes[0].set_title("Raw Price Distribution")
axes[0].set_xlabel("Price (USD)")
axes[0].set_ylabel("Count")
axes[0].axvline(df_clean['price_clean'].median(), color='red', linestyle='--', label=f"Median ${df_clean['price_clean'].median():,.0f}")
axes[0].legend()

axes[1].hist(df_clean['price_log'], bins=60, color=COLORS[2], edgecolor='white', linewidth=0.4)
axes[1].set_title("Log-Transformed Price")
axes[1].set_xlabel("log(1 + Price)")
axes[1].set_ylabel("Count")

plt.tight_layout()
plt.savefig('/home/claude/auto_portfolio/chart1_price_dist.png', dpi=150, bbox_inches='tight')
plt.close()

# ─── Fig 2: Brand Comparison ─────────────────────────────────
top_brands = df_clean['brand'].value_counts().head(12).index
brand_df   = df_clean[df_clean['brand'].isin(top_brands)]
brand_avg  = brand_df.groupby('brand')['price_clean'].mean().sort_values(ascending=True)

fig, axes = plt.subplots(1, 2, figsize=(15, 6))
fig.suptitle("Brand Analysis", fontsize=15, fontweight='bold')

# Count
brand_count = brand_df['brand'].value_counts()
axes[0].barh(brand_count.index, brand_count.values, color=COLORS[1])
axes[0].set_title("Listing Count by Brand")
axes[0].set_xlabel("Number of Listings")

# Avg price
colors_bar = [COLORS[0] if b in ['porsche','audi','bmw','mercedes_benz'] else COLORS[1] for b in brand_avg.index]
axes[1].barh(brand_avg.index, brand_avg.values, color=colors_bar)
axes[1].set_title("Average Price by Brand (USD)")
axes[1].set_xlabel("Average Price")
for i, v in enumerate(brand_avg.values):
    axes[1].text(v + 50, i, f"${v:,.0f}", va='center', fontsize=8)

plt.tight_layout()
plt.savefig('/home/claude/auto_portfolio/chart2_brand.png', dpi=150, bbox_inches='tight')
plt.close()

# ─── Fig 3: Vehicle Type & Fuel ──────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
fig.suptitle("Vehicle Type & Fuel Type Analysis", fontsize=15, fontweight='bold')

vtype = df_clean[df_clean['vehicleType'] != 'unknown'].groupby('vehicleType')['price_clean'].mean().sort_values()
axes[0].barh(vtype.index, vtype.values, color=COLORS[3])
axes[0].set_title("Avg Price by Vehicle Type")
axes[0].set_xlabel("Avg Price (USD)")

fuel = df_clean[df_clean['fuelType'] != 'unknown'].groupby('fuelType')['price_clean'].mean().sort_values()
fuel_colors = ['#2ecc71' if f == 'elektro' else '#3498db' if f == 'hybrid' else COLORS[4] for f in fuel.index]
axes[1].barh(fuel.index, fuel.values, color=fuel_colors)
axes[1].set_title("Avg Price by Fuel Type")
axes[1].set_xlabel("Avg Price (USD)")

plt.tight_layout()
plt.savefig('/home/claude/auto_portfolio/chart3_type_fuel.png', dpi=150, bbox_inches='tight')
plt.close()

# ─── Fig 4: Odometer vs Price ────────────────────────────────
sample = df_clean.sample(3000, random_state=42)
fig, ax = plt.subplots(figsize=(10, 6))
scatter = ax.scatter(sample['odometer_km'], sample['price_clean'],
                     alpha=0.35, c=sample['car_age'], cmap='RdYlGn_r', s=12)
cbar = plt.colorbar(scatter, ax=ax)
cbar.set_label('Car Age (years)')
ax.set_title("Odometer vs Price (colored by Age)", fontsize=14, fontweight='bold')
ax.set_xlabel("Odometer (km)")
ax.set_ylabel("Price (USD)")
plt.tight_layout()
plt.savefig('/home/claude/auto_portfolio/chart4_odometer_price.png', dpi=150, bbox_inches='tight')
plt.close()

# ─── Fig 5: Damage Impact ────────────────────────────────────
dmg = df_clean[df_clean['notRepairedDamage'] != 'unknown'].copy()
dmg['Damage'] = dmg['notRepairedDamage'].map({'ja': 'Damaged', 'nein': 'No Damage'})

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
fig.suptitle("Impact of Unrepaired Damage on Listing Price", fontsize=14, fontweight='bold')

dmg.boxplot(column='price_clean', by='Damage', ax=axes[0], 
            boxprops=dict(color=COLORS[0]), medianprops=dict(color='red', linewidth=2))
axes[0].set_title("Price Distribution")
axes[0].set_xlabel("")
axes[0].set_ylabel("Price (USD)")
axes[0].set_ylim(0, 30000)
plt.sca(axes[0]); plt.title("Price Distribution by Damage Status")

stats = dmg.groupby('Damage')['price_clean'].agg(['mean','median','count']).reset_index()
axes[1].bar(stats['Damage'], stats['mean'], color=[COLORS[4], COLORS[6]], width=0.5)
for i, row in stats.iterrows():
    axes[1].text(i, row['mean'] + 150, f"${row['mean']:,.0f}\n(n={row['count']:,})", 
                 ha='center', fontsize=10)
axes[1].set_title("Mean Price by Damage Status")
axes[1].set_ylabel("Mean Price (USD)")

plt.suptitle("Impact of Unrepaired Damage on Listing Price", fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('/home/claude/auto_portfolio/chart5_damage.png', dpi=150, bbox_inches='tight')
plt.close()

# ─── Fig 6: Year & Gearbox ───────────────────────────────────
year_price = df_clean.groupby('yearOfRegistration')['price_clean'].median()
gearbox_df = df_clean[df_clean['gearbox'] != 'unknown']

fig, axes = plt.subplots(1, 2, figsize=(15, 5))
fig.suptitle("Year of Registration & Gearbox Analysis", fontsize=14, fontweight='bold')

axes[0].plot(year_price.index, year_price.values, marker='o', color=COLORS[0], linewidth=2, markersize=5)
axes[0].fill_between(year_price.index, year_price.values, alpha=0.15, color=COLORS[0])
axes[0].set_title("Median Price by Registration Year")
axes[0].set_xlabel("Year of Registration")
axes[0].set_ylabel("Median Price (USD)")

gear_data = gearbox_df.groupby('gearbox')['price_clean'].mean()
axes[1].bar(gear_data.index, gear_data.values, color=[COLORS[1], COLORS[2]], width=0.5)
for i, (g, v) in enumerate(gear_data.items()):
    axes[1].text(i, v + 100, f"${v:,.0f}", ha='center', fontsize=12, fontweight='bold')
axes[1].set_title("Avg Price: Manual vs Automatic")
axes[1].set_ylabel("Avg Price (USD)")

plt.tight_layout()
plt.savefig('/home/claude/auto_portfolio/chart6_year_gearbox.png', dpi=150, bbox_inches='tight')
plt.close()

# ─── Fig 7: Correlation Heatmap ──────────────────────────────
num_cols = ['price_clean', 'odometer_km', 'powerPS', 'car_age',
            'yearOfRegistration', 'monthOfRegistration']
corr = df_clean[num_cols].corr()

fig, ax = plt.subplots(figsize=(8, 6))
mask = np.triu(np.ones_like(corr, dtype=bool))
sns.heatmap(corr, mask=mask, annot=True, fmt='.2f', cmap='RdBu_r',
            center=0, ax=ax, square=True, linewidths=0.5,
            cbar_kws={'shrink': 0.8})
ax.set_title("Correlation Heatmap — Numeric Features", fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig('/home/claude/auto_portfolio/chart7_correlation.png', dpi=150, bbox_inches='tight')
plt.close()

# ─── Fig 8: Outlier boxplot ──────────────────────────────────
fig, ax = plt.subplots(figsize=(12, 5))
top10 = df_clean[df_clean['brand'].isin(df_clean['brand'].value_counts().head(10).index)]
top10.boxplot(column='price_clean', by='brand', ax=ax,
              boxprops=dict(color=COLORS[0]),
              medianprops=dict(color='red', linewidth=2),
              flierprops=dict(marker='.', alpha=0.3))
ax.set_ylim(0, 50000)
ax.set_title("Price Distribution & Outliers by Top 10 Brands", fontsize=13, fontweight='bold')
ax.set_xlabel("Brand")
ax.set_ylabel("Price (USD)")
plt.suptitle("")
plt.xticks(rotation=30)
plt.tight_layout()
plt.savefig('/home/claude/auto_portfolio/chart8_outliers.png', dpi=150, bbox_inches='tight')
plt.close()

# ─── Summary Statistics ──────────────────────────────────────
print("\n[4] KEY FINDINGS SUMMARY:")
print(f"    Total valid listings  : {len(df_clean):,}")
print(f"    Median price          : ${df_clean['price_clean'].median():,.0f}")
print(f"    Most common brand     : {df_clean['brand'].value_counts().idxmax()} ({df_clean['brand'].value_counts().max():,} listings)")
print(f"    Most common fuel      : {df_clean[df_clean['fuelType']!='unknown']['fuelType'].value_counts().idxmax()}")
print(f"    Manual vs Auto premium: Automatic costs ${df_clean[df_clean['gearbox']=='automatik']['price_clean'].mean() - df_clean[df_clean['gearbox']=='manuell']['price_clean'].mean():,.0f} more on avg")
print(f"    Damage discount       : Damaged cars cost {(1 - df_clean[df_clean['notRepairedDamage']=='ja']['price_clean'].mean() / df_clean[df_clean['notRepairedDamage']=='nein']['price_clean'].mean())*100:.0f}% less")
print(f"\n    All charts saved to /home/claude/auto_portfolio/")
print("\n✅ EDA Pipeline Complete!")
