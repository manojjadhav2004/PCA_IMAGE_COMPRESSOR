from flask import Flask, jsonify, render_template, request, send_from_directory, url_for
from sklearn.decomposition import PCA
from werkzeug.utils import secure_filename
import cv2
import numpy as np
import os
import time
from uuid import uuid4

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

UPLOAD_FOLDER = os.path.join(app.root_path, 'uploads')
OUTPUT_FOLDER = os.path.join(app.root_path, 'outputs')
ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff', '.webp'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Keep temporary files for 30 minutes, then clean them up.
TEMP_FILE_TTL_SECONDS = 30 * 60


def allowed_file(filename):
    _, ext = os.path.splitext(filename.lower())
    return ext in ALLOWED_EXTENSIONS


def parse_variance(raw_value):
    try:
        variance = float(raw_value)
    except (TypeError, ValueError):
        return None

    if 0.90 <= variance <= 0.99:
        return variance
    return None


def cleanup_old_files(folder_path, ttl_seconds):
    now = time.time()
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        if not os.path.isfile(file_path):
            continue
        try:
            file_age = now - os.path.getmtime(file_path)
            if file_age > ttl_seconds:
                os.remove(file_path)
        except OSError:
            # Ignore cleanup errors so API requests are not blocked.
            continue


def run_pca_compression(image_gray, variance):
    start_time = time.perf_counter()

    # PCA is applied row-wise, where each row is a feature vector.
    image_normalized = image_gray.astype(np.float32) / 255.0
    pca = PCA(n_components=variance, svd_solver='full')
    compressed = pca.fit_transform(image_normalized)
    reconstructed = pca.inverse_transform(compressed)
    reconstructed = np.clip(reconstructed, 0.0, 1.0)

    mse = float(np.mean((image_normalized - reconstructed) ** 2))
    retained_variance = float(np.sum(pca.explained_variance_ratio_))
    component_count = int(pca.n_components_)

    # Compression ratio is approximated by feature reduction per row.
    row_features = image_gray.shape[1]
    compression_ratio = float(row_features / max(component_count, 1))
    duration_ms = float((time.perf_counter() - start_time) * 1000.0)

    reconstructed_u8 = (reconstructed * 255).astype(np.uint8)

    return {
        'reconstructed_u8': reconstructed_u8,
        'mse': mse,
        'retained_variance': retained_variance,
        'component_count': component_count,
        'compression_ratio': compression_ratio,
        'processing_ms': duration_ms,
    }


def compute_variance_curve(image_gray):
    image_normalized = image_gray.astype(np.float32) / 255.0
    pca_full = PCA(svd_solver='full')
    pca_full.fit(image_normalized)
    cumulative_variance = np.cumsum(pca_full.explained_variance_ratio_)
    components = np.arange(1, len(cumulative_variance) + 1)
    return components.tolist(), cumulative_variance.tolist()


def build_performance_insights(results):
    best_quality = min(results, key=lambda item: item['mse'])
    best_compression = max(results, key=lambda item: item['compressionRatio'])
    fastest = min(results, key=lambda item: item['processingMs'])

    return [
        f"Best visual quality: {int(best_quality['level'] * 100)}% variance (MSE {best_quality['mse']:.6f}).",
        f"Best compression ratio: {best_compression['compressionRatio']:.2f}x at {int(best_compression['level'] * 100)}% variance.",
        f"Fastest processing: {fastest['processingMs']:.2f} ms at {int(fastest['level'] * 100)}% variance.",
    ]

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/compress', methods=['POST'])
def compress_image():
    image_file = request.files.get('image')
    variance = parse_variance(request.form.get('variance'))

    cleanup_old_files(UPLOAD_FOLDER, TEMP_FILE_TTL_SECONDS)
    cleanup_old_files(OUTPUT_FOLDER, TEMP_FILE_TTL_SECONDS)

    if image_file is None or image_file.filename.strip() == '':
        return jsonify({'error': 'Please upload an image file.'}), 400

    if variance is None:
        return jsonify({'error': 'Variance must be a number between 0.90 and 0.99.'}), 400

    safe_name = secure_filename(image_file.filename)
    if not safe_name or not allowed_file(safe_name):
        return jsonify({'error': 'Unsupported file type. Upload PNG, JPG, JPEG, BMP, TIFF, or WEBP.'}), 400

    file_bytes = np.frombuffer(image_file.read(), dtype=np.uint8)
    image_gray = cv2.imdecode(file_bytes, cv2.IMREAD_GRAYSCALE)
    if image_gray is None:
        return jsonify({'error': 'Could not decode the uploaded image.'}), 400

    if image_gray.ndim != 2:
        return jsonify({'error': 'Image processing failed. Please upload a valid grayscale or RGB image.'}), 400

    # Save original grayscale upload for side-by-side preview.
    token = uuid4().hex
    original_filename = f"original_{token}.png"
    original_path = os.path.join(UPLOAD_FOLDER, original_filename)
    cv2.imwrite(original_path, image_gray)

    pca_result = run_pca_compression(image_gray, variance)
    compressed_filename = f"compressed_{token}.png"
    compressed_path = os.path.join(OUTPUT_FOLDER, compressed_filename)
    cv2.imwrite(compressed_path, pca_result['reconstructed_u8'])

    response = {
        'originalImageUrl': url_for('serve_upload', filename=original_filename),
        'compressedImageUrl': url_for('serve_output', filename=compressed_filename),
        'downloadUrl': url_for('download_output', filename=compressed_filename),
        'imageWidth': int(image_gray.shape[1]),
        'imageHeight': int(image_gray.shape[0]),
        'retainedVariance': pca_result['retained_variance'],
        'selectedVariance': variance,
        'principalComponents': pca_result['component_count'],
        'compressionRatio': pca_result['compression_ratio'],
        'mse': pca_result['mse'],
        'processingMs': pca_result['processing_ms'],
    }

    return jsonify(response)


@app.route('/api/analyze', methods=['POST'])
def analyze_image():
    image_file = request.files.get('image')
    variance = parse_variance(request.form.get('variance'))

    cleanup_old_files(UPLOAD_FOLDER, TEMP_FILE_TTL_SECONDS)
    cleanup_old_files(OUTPUT_FOLDER, TEMP_FILE_TTL_SECONDS)

    if image_file is None or image_file.filename.strip() == '':
        return jsonify({'error': 'Please upload an image file.'}), 400

    if variance is None:
        return jsonify({'error': 'Variance must be a number between 0.90 and 0.99.'}), 400

    safe_name = secure_filename(image_file.filename)
    if not safe_name or not allowed_file(safe_name):
        return jsonify({'error': 'Unsupported file type. Upload PNG, JPG, JPEG, BMP, TIFF, or WEBP.'}), 400

    file_bytes = np.frombuffer(image_file.read(), dtype=np.uint8)
    image_gray = cv2.imdecode(file_bytes, cv2.IMREAD_GRAYSCALE)
    if image_gray is None:
        return jsonify({'error': 'Could not decode the uploaded image.'}), 400

    token = uuid4().hex

    original_filename = f"original_{token}.png"
    original_path = os.path.join(UPLOAD_FOLDER, original_filename)
    cv2.imwrite(original_path, image_gray)

    comparison_levels = [0.90, 0.95, 0.99]
    if variance not in comparison_levels:
        comparison_levels.append(variance)
        comparison_levels = sorted(set(comparison_levels))

    comparison_results = []
    selected_result = None

    for level in comparison_levels:
        pca_result = run_pca_compression(image_gray, level)
        compressed_filename = f"compressed_{int(level * 100)}_{token}.png"
        compressed_path = os.path.join(OUTPUT_FOLDER, compressed_filename)
        cv2.imwrite(compressed_path, pca_result['reconstructed_u8'])

        item = {
            'level': level,
            'compressedImageUrl': url_for('serve_output', filename=compressed_filename),
            'downloadUrl': url_for('download_output', filename=compressed_filename),
            'retainedVariance': pca_result['retained_variance'],
            'principalComponents': pca_result['component_count'],
            'compressionRatio': pca_result['compression_ratio'],
            'mse': pca_result['mse'],
            'processingMs': pca_result['processing_ms'],
        }
        comparison_results.append(item)

        if abs(level - variance) < 1e-9:
            selected_result = item

    components, cumulative_variance = compute_variance_curve(image_gray)
    insights = build_performance_insights(comparison_results)

    response = {
        'originalImageUrl': url_for('serve_upload', filename=original_filename),
        'selectedVariance': variance,
        'selectedResult': selected_result,
        'comparisonResults': comparison_results,
        'varianceCurve': {
            'components': components,
            'cumulativeVariance': cumulative_variance,
        },
        'performanceInsights': insights,
    }

    return jsonify(response)


@app.errorhandler(413)
def file_too_large(_):
    return jsonify({'error': 'File is too large. Maximum allowed size is 10 MB.'}), 413


@app.errorhandler(500)
def internal_server_error(_):
    # Return JSON so frontend fetch handlers can display a clear message.
    return jsonify({'error': 'Internal server error. Please try again.'}), 500


@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route('/outputs/<path:filename>')
def serve_output(filename):
    return send_from_directory(OUTPUT_FOLDER, filename)


@app.route('/download/<path:filename>')
def download_output(filename):
    return send_from_directory(OUTPUT_FOLDER, filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)