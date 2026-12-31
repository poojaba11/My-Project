import os
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import numpy as np

# Ensure directories exist
os.makedirs('datasets', exist_ok=True)
os.makedirs('models', exist_ok=True)

# Synthetic fertilizer recommendation dataset
# Features: N, P, K, crop (encoded), soil_ph, rainfall
crops = ['Wheat', 'Rice', 'Maize', 'Barley', 'Soybean']
num_samples = 500
np.random.seed(101)

N = np.random.randint(0, 200, size=num_samples)
P = np.random.randint(0, 200, size=num_samples)
K = np.random.randint(0, 200, size=num_samples)
soil_ph = np.random.uniform(4, 9, size=num_samples)
rainfall = np.random.uniform(0, 300, size=num_samples)
crop_choices = np.random.choice(crops, size=num_samples)

# Simple rule: fertilizer amount (kg/ha) depends on nutrient deficiency and crop type
# Base requirement per crop (kg/ha)
base_req = {
    'Wheat': 120,
    'Rice': 150,
    'Maize': 130,
    'Barley': 100,
    'Soybean': 90
}

fertilizer_amount = []
for i in range(num_samples):
    # deficiency factor: higher N,P,K deficiency => more fertilizer
    deficiency = (200 - (N[i] + P[i] + K[i]) / 3) / 200  # 0 to 1
    amount = base_req[crop_choices[i]] * (0.7 + 0.6 * deficiency)  # range ~0.7-1.3
    # Adjust for soil pH (acidic soils need more)
    if soil_ph[i] < 5.5:
        amount *= 1.1
    elif soil_ph[i] > 7.5:
        amount *= 0.9
    fertilizer_amount.append(amount)

data = pd.DataFrame({
    'N': N,
    'P': P,
    'K': K,
    'soil_ph': soil_ph,
    'rainfall': rainfall,
    'crop': crop_choices,
    'fertilizer_kg_per_ha': fertilizer_amount
})

# Save dataset
csv_path = os.path.join('datasets', 'fertilizer_data.csv')
data.to_csv(csv_path, index=False)
print(f'Dataset saved to {csv_path}')

# Encode crop categorical variable
from sklearn.preprocessing import OneHotEncoder
enc = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
crop_encoded = enc.fit_transform(data[['crop']])
crop_cols = enc.get_feature_names_out(['crop'])

X = pd.concat([
    data[['N', 'P', 'K', 'soil_ph', 'rainfall']].reset_index(drop=True),
    pd.DataFrame(crop_encoded, columns=crop_cols)
], axis=1)

y = data['fertilizer_kg_per_ha']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

model = RandomForestRegressor(n_estimators=200, random_state=42)
model.fit(X_train, y_train)

preds = model.predict(X_test)
mae = mean_absolute_error(y_test, preds)
r2 = r2_score(y_test, preds)
print(f'MAE: {mae:.2f}, R2: {r2:.2f}')

# Save model and encoder
model_path = os.path.join('models', 'fertilizer_model.pkl')
joblib.dump({'model': model, 'encoder': enc}, model_path)
print(f'Model saved to {model_path}')
