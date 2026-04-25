import io
import numpy as np
from PIL import Image
from app import app

client = app.test_client()

# Generate a dummy PNG image
img = Image.fromarray(np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8))
img_byte_arr = io.BytesIO()
img.save(img_byte_arr, format='PNG')
img_bytes = img_byte_arr.getvalue()

def test_compress(variance):
    data = {
        'image': (io.BytesIO(img_bytes), 'test.png'),
        'variance': str(variance)
    }
    response = client.post('/api/compress', data=data, content_type='multipart/form-data')
    print(f'Variance: {variance}')
    print(f'Status: {response.status_code}')
    if response.status_code == 200:
        print(f'Keys: {list(response.get_json().keys())}')
    else:
        json_data = response.get_json()
        error = json_data.get('error') if json_data else 'No JSON'
        print(f'Error: {error}')
    print('-' * 20)

test_compress(0.95)
test_compress(0.5)
