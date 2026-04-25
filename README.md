# Image Compression using PCA

Complete Flask web application for image compression using Principal Component Analysis (PCA).

## Features
- Upload image files from browser
- Convert uploaded image to grayscale automatically
- Select retained variance (90%, 95%, 99%)
- Reconstruct image from PCA components
- Show original and compressed images side by side
- Interactive chart: variance retained vs number of components
- Multi-level comparison cards for 90%, 95%, and 99%
- Performance insights (best quality, best compression, fastest processing)
- Show quality/compression metrics:
  - Compression ratio
  - Mean Squared Error (MSE)
  - Principal component count
  - Actual retained variance
- Download reconstructed image
- Error handling for invalid files and file size limits

## Tech Stack
- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask
- ML: scikit-learn PCA
- Image processing: OpenCV

## Folder Structure
```text
pca-web-app/
|-- app.py
|-- requirements.txt
|-- README.md
|-- static/
|   |-- style.css
|   `-- script.js
|-- templates/
|   `-- index.html
|-- uploads/
`-- outputs/
```

## Local Setup
1. Create and activate a virtual environment (recommended).
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python app.py
```

4. Open browser at: http://127.0.0.1:5000

## How It Works
1. User uploads an image.
2. Server validates variance input (0.90 to 0.99).
3. Server converts image to grayscale.
4. Server reconstructs image from top principal components.
5. App shows original vs reconstructed image and metrics.
6. User downloads reconstructed image if desired.

## Metrics
- Compression ratio: approximated as width divided by selected PCA components per row
- MSE: average squared difference between original grayscale and reconstructed image

## Error Handling
- Missing file upload
- Unsupported file extensions
- Undecodable/corrupted image files
- 10 MB upload size limit
- Invalid variance values (outside 0.90 to 0.99)

## Notes
- Supported formats: PNG, JPG, JPEG, BMP, TIFF, WEBP
- Temporary files are saved in uploads and outputs folders and auto-cleaned periodically

## Backend API
Endpoint: POST /api/compress

Form fields:
- image: image file
- variance: float between 0.90 and 0.99

Returns JSON:
- compressedImageUrl
- originalImageUrl
- downloadUrl
- compressionRatio
- mse
- retainedVariance
- principalComponents

Endpoint: POST /api/analyze

Form fields:
- image: image file
- variance: float between 0.90 and 0.99

Returns JSON:
- selectedResult (for selected variance)
- comparisonResults (90%, 95%, 99%)
- varianceCurve (components and cumulative variance)
- performanceInsights
