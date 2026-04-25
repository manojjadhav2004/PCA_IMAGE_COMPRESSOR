const form = document.getElementById('compress-form');
const dropZone = document.getElementById('drop-zone');
const imageInput = document.getElementById('image-input');
const fileLabel = document.getElementById('file-label');
const varianceSlider = document.getElementById('variance-slider');
const varianceValue = document.getElementById('variance-value');
const submitButton = document.getElementById('submit-btn');
const statusEl = document.getElementById('status');
const resultsEl = document.getElementById('results');
const originalPreview = document.getElementById('original-preview');
const compressedPreview = document.getElementById('compressed-preview');
const ratioEl = document.getElementById('metric-ratio');
const mseEl = document.getElementById('metric-mse');
const downloadLink = document.getElementById('download-link');
const compareGrid = document.getElementById('compare-grid');
const insightsList = document.getElementById('insights-list');
const chartCanvas = document.getElementById('variance-chart');

let varianceChart = null;

function setStatus(message, level = 'info') {
    statusEl.textContent = message;
    statusEl.className = `status ${level}`;
}

async function parseResponseSafely(response) {
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
        return response.json();
    }

    const textBody = await response.text();
    return { error: textBody || 'Unexpected server response.' };
}

function renderVarianceChart(varianceCurve) {
    if (!varianceCurve || !Array.isArray(varianceCurve.components) || !Array.isArray(varianceCurve.cumulativeVariance)) {
        return;
    }

    if (varianceChart) {
        varianceChart.destroy();
    }

    varianceChart = new Chart(chartCanvas, {
        type: 'line',
        data: {
            labels: varianceCurve.components,
            datasets: [
                {
                    label: 'Retained variance (%)',
                    data: varianceCurve.cumulativeVariance.map((value) => Number((value * 100).toFixed(4))),
                    borderColor: '#4bd1ff',
                    backgroundColor: 'rgba(75, 209, 255, 0.15)',
                    fill: true,
                    pointRadius: 0,
                    tension: 0.2,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    title: {
                        display: true,
                        text: 'Number of components',
                        color: '#a7b7d9',
                    },
                    ticks: { color: '#a7b7d9' },
                    grid: { color: 'rgba(166, 191, 255, 0.14)' },
                },
                y: {
                    min: 0,
                    max: 100,
                    title: {
                        display: true,
                        text: 'Cumulative variance (%)',
                        color: '#a7b7d9',
                    },
                    ticks: { color: '#a7b7d9' },
                    grid: { color: 'rgba(166, 191, 255, 0.14)' },
                },
            },
            plugins: {
                legend: {
                    labels: { color: '#eef4ff' },
                },
            },
        },
    });
}

function renderComparisonCards(comparisonResults) {
    compareGrid.innerHTML = '';

    comparisonResults
        .filter((result) => [0.90, 0.95, 0.99].includes(Number(result.level.toFixed(2))))
        .sort((a, b) => a.level - b.level)
        .forEach((result) => {
            const card = document.createElement('article');
            card.className = 'compare-card';
            card.innerHTML = `
                <h4>${Math.round(result.level * 100)}% Variance</h4>
                <img src="${result.compressedImageUrl}" alt="Compressed image at ${Math.round(result.level * 100)} percent variance">
                <p>Ratio: <strong>${result.compressionRatio.toFixed(2)}x</strong></p>
                <p>MSE: <strong>${result.mse.toFixed(6)}</strong></p>
                <p>Time: <strong>${result.processingMs.toFixed(2)} ms</strong></p>
            `;
            compareGrid.appendChild(card);
        });
}

function renderInsights(insights) {
    insightsList.innerHTML = '';
    insights.forEach((insight) => {
        const item = document.createElement('li');
        item.textContent = insight;
        insightsList.appendChild(item);
    });
}

function updateVarianceLabel() {
    varianceValue.textContent = `${varianceSlider.value}%`;
}

function previewLocalImage(file) {
    const objectUrl = URL.createObjectURL(file);
    originalPreview.src = objectUrl;
}

function updateSelectedFile(file) {
    if (!file) {
        fileLabel.textContent = 'PNG, JPG, JPEG, BMP, TIFF, WEBP';
        return;
    }

    fileLabel.textContent = file.name;
    previewLocalImage(file);
}

function bindDropZone() {
    ['dragenter', 'dragover'].forEach((eventName) => {
        dropZone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropZone.classList.add('dragover');
        });
    });

    ['dragleave', 'drop'].forEach((eventName) => {
        dropZone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropZone.classList.remove('dragover');
        });
    });

    dropZone.addEventListener('drop', (event) => {
        const file = event.dataTransfer.files && event.dataTransfer.files[0];
        if (!file) {
            return;
        }

        imageInput.files = event.dataTransfer.files;
        updateSelectedFile(file);
    });
}

async function compressImage(event) {
    event.preventDefault();

    const file = imageInput.files && imageInput.files[0];
    if (!file) {
        setStatus('Please select an image first.', 'error');
        return;
    }

    const formData = new FormData();
    formData.append('image', file);
    formData.append('variance', (Number(varianceSlider.value) / 100).toFixed(2));

    submitButton.disabled = true;
    setStatus('Processing...', 'info');

    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            body: formData,
        });

        const payload = await parseResponseSafely(response);
        if (!response.ok) {
            throw new Error(payload.error || 'Compression failed.');
        }

        if (!payload.selectedResult) {
            throw new Error('Selected compression result is missing from server response.');
        }

        originalPreview.src = payload.originalImageUrl;
        compressedPreview.src = payload.selectedResult.compressedImageUrl;
        ratioEl.textContent = `${payload.selectedResult.compressionRatio.toFixed(2)}x`;
        mseEl.textContent = payload.selectedResult.mse.toFixed(6);
        downloadLink.href = payload.selectedResult.downloadUrl;

        renderVarianceChart(payload.varianceCurve);
        renderComparisonCards(payload.comparisonResults || []);
        renderInsights(payload.performanceInsights || []);

        resultsEl.classList.remove('hidden');
        setStatus('Compression completed successfully.', 'success');
    } catch (error) {
        resultsEl.classList.add('hidden');
        setStatus(error.message, 'error');
    } finally {
        submitButton.disabled = false;
    }
}

varianceSlider.addEventListener('input', updateVarianceLabel);
imageInput.addEventListener('change', () => {
    const file = imageInput.files && imageInput.files[0];
    updateSelectedFile(file);
});
form.addEventListener('submit', compressImage);

updateVarianceLabel();
bindDropZone();
