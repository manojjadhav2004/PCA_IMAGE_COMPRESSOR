import app
from sklearn.decomposition import PCA
import numpy as np

# Smoke test parameters
dataset_name = 'digits'
sample_count = 300

# Step 1: load_dataset
features, image_shape, dataset_used, source_note = app.load_dataset(dataset_name, sample_count)

# Step 2: run PCA
pca = PCA(n_components=0.95, svd_solver='full')
compressed = pca.fit_transform(features)

# Step 3: inverse_transform
reconstructed = pca.inverse_transform(compressed)

# Step 4: compute mse
mse = float(np.mean((features - reconstructed) ** 2))

# Step 5: build_comparison_grid
grid = app.build_comparison_grid(features, reconstructed, image_shape)

# Step 6: print results
print(f"Features shape: {features.shape}")
print(f"Components retained: {pca.n_components_}")
print(f"MSE: {mse:.6f}")
print(f"Grid shape: {grid.shape}")
