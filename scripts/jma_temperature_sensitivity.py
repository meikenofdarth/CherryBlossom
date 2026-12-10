import pandas as pd
import numpy as np
import statsmodels.api as sm
import matplotlib.pyplot as plt
import os
from pathlib import Path

# --- 1. Load canonical station-year weather data ---
weather_file = os.environ.get('WEATHER_FILE', 'data/station_year_weather_jma.csv')
df_merged = pd.read_csv(weather_file)
df_merged = df_merged[df_merged['Main_Analysis_Eligible']].copy()

results = []

print("=== STATION TEMPERATURE SENSITIVITY ===")
print("Comparing bloom timings against spring temperatures:\n")

for site, group in df_merged.groupby('Site Name'):
    # Regress Full DOY vs March Temp (How much does a warmer March advance the bloom?)
    X_march = sm.add_constant(group['Mar_Temp'])
    mod_march = sm.OLS(group['Full_DOY'], X_march).fit()
    
    # Regress Duration vs Feb-Mar Mean Temp (Does a warmer late winter stretch the bloom?)
    X_fm = sm.add_constant(group['Feb_Mar_Temp'])
    mod_dur = sm.OLS(group['Duration_Days'], X_fm).fit()

    results.append({
        'Site Name': site,
        'Species': group['Species'].iloc[0],
        'n_years': len(group),
        'Bloom_Temp_Slope': mod_march.params.iloc[1],
        'Bloom_Temp_R2': mod_march.rsquared,
        'Bloom_Temp_CI_Lower': mod_march.conf_int().iloc[1, 0],
        'Bloom_Temp_CI_Upper': mod_march.conf_int().iloc[1, 1],
        'Duration_Temp_Slope': mod_dur.params.iloc[1],
        'Duration_Temp_R2': mod_dur.rsquared,
        'Duration_Temp_CI_Lower': mod_dur.conf_int().iloc[1, 0],
        'Duration_Temp_CI_Upper': mod_dur.conf_int().iloc[1, 1],
    })
    
    print(f"{site.upper()}:")
    print(f"  DOY vs March Temp:   {mod_march.params.iloc[1]:.2f} days/°C (R² = {mod_march.rsquared:.2f})")
    print(f"  Duration vs Feb/Mar: {mod_dur.params.iloc[1]:.2f} days/°C (R² = {mod_dur.rsquared:.2f})\n")

# --- 3. Plotting ---
os.makedirs('plots', exist_ok=True)
fig, axes = plt.subplots(1, 2, figsize=(15, 5))

sites_to_plot = ['Asahikawa', 'Kyoto', 'Kagoshima']
colors = ['blue', 'green', 'red']

# Plot 1: Full Bloom vs March Temp
for site, color in zip(sites_to_plot, colors):
    subset = df_merged[df_merged['Site Name'] == site]
    if not subset.empty:
        axes[0].scatter(subset['Mar_Temp'], subset['Full_DOY'], label=site, alpha=0.6, color=color)
        z = np.polyfit(subset['Mar_Temp'], subset['Full_DOY'], 1)
        axes[0].plot(subset['Mar_Temp'], np.poly1d(z)(subset['Mar_Temp']), color=color)

axes[0].set_title('Full Bloom DOY vs March Temperature')
axes[0].set_xlabel('March Mean Temperature (°C)')
axes[0].set_ylabel('Full Bloom DOY')
axes[0].legend()

# Plot 2: Duration vs Feb-Mar Temp
for site, color in zip(sites_to_plot, colors):
    subset = df_merged[df_merged['Site Name'] == site]
    if not subset.empty:
        axes[1].scatter(subset['Feb_Mar_Temp'], subset['Duration_Days'], label=site, alpha=0.6, color=color)
        z = np.polyfit(subset['Feb_Mar_Temp'], subset['Duration_Days'], 1)
        axes[1].plot(subset['Feb_Mar_Temp'], np.poly1d(z)(subset['Feb_Mar_Temp']), color=color)

axes[1].set_title('Bloom Duration vs Feb-Mar Mean Temperature')
axes[1].set_xlabel('Feb-Mar Mean Temperature (°C)')
axes[1].set_ylabel('Duration (Days)')
axes[1].legend()

plt.tight_layout()
plt.savefig('plots/temperature_sensitivity.png', dpi=300)
suffix = '_jma' if weather_file.endswith('weather_jma.csv') else ''
# Own file name: station_physical_analysis.py writes station_temperature_sensitivity{suffix}.csv.
pd.DataFrame(results).to_csv(f'data/station_temperature_slopes_ci{suffix}.csv', index=False)
print("Plots saved to plots/temperature_sensitivity.png")
print(f"Saved data/station_temperature_slopes_ci{suffix}.csv")

# Keep a source-specific Kyoto panel separate from the general sensitivity figure.
if Path(weather_file).name == 'station_year_weather_jma.csv':
    kyoto = df_merged[df_merged['Site Name'].eq('Kyoto')].dropna(
        subset=['Mar_Temp', 'Full_DOY']
    ).copy()
    if len(kyoto) < 3:
        raise ValueError(f"Expected eligible Kyoto JMA observations; found n={len(kyoto)}")
    X = sm.add_constant(kyoto['Mar_Temp'])
    fit = sm.OLS(kyoto['Full_DOY'], X).fit()
    xgrid = np.linspace(kyoto['Mar_Temp'].min(), kyoto['Mar_Temp'].max(), 200)
    band = fit.get_prediction(sm.add_constant(xgrid)).summary_frame(alpha=.05)

    nested_path = Path(__file__).resolve().parents[1] / 'data/kyoto_jma_nested_window_cv.csv'
    nested = pd.read_csv(nested_path)
    nested_rmse = np.sqrt(np.mean((nested['Observed_Full_DOY'] - nested['March_Prediction']) ** 2))

    fig, ax = plt.subplots(figsize=(7.4, 5.4), constrained_layout=True)
    ax.scatter(kyoto['Mar_Temp'], kyoto['Full_DOY'], s=24, alpha=.62,
               color='#176b87', edgecolor='white', linewidth=.35)
    ax.plot(xgrid, fit.predict(sm.add_constant(xgrid)), color='#b23a48', lw=2,
            label='OLS fit')
    ax.fill_between(xgrid, band['mean_ci_lower'].to_numpy(), band['mean_ci_upper'].to_numpy(),
                    color='#b23a48', alpha=.16, label='95% mean-fit CI')
    lo, hi = fit.conf_int().iloc[1]
    ax.text(.03, .97,
            f"n = {len(kyoto)}\nSlope = {fit.params.iloc[1]:.2f} days/°C "
            f"(95% CI {lo:.2f}, {hi:.2f})\nR² = {fit.rsquared:.2f}\n"
            f"Nested March RMSE = {nested_rmse:.2f} days (47 holdouts)",
            transform=ax.transAxes, ha='left', va='top', fontsize=9,
            bbox={'boxstyle': 'round,pad=.4', 'facecolor': 'white', 'alpha': .9, 'edgecolor': '.8'})
    ax.set(xlabel='March mean temperature (°C)', ylabel='Full-bloom day of year',
           title='Kyoto: JMA March temperature and full bloom')
    ax.grid(alpha=.2)
    ax.legend(frameon=False, loc='lower left')
    fig.savefig('plots/kyoto_jma_march_fit.png', dpi=300)
    plt.close(fig)
    print('Kyoto JMA fit saved to plots/kyoto_jma_march_fit.png')
