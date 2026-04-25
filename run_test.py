import io
import numpy as np
import matplotlib.pyplot as plt
from app import app

def test_api():
    plt.figure()
    plt.plot([1, 2, 3], [4, 5, 6])
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    
    with app.test_client() as client:
        data = {
            'image': (buf, 'test.png'),
            'variance': '0.95'
        }
        response = client.post('/api/analyze', data=data, content_type='multipart/form-data')
        
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            res_data = response.get_json()
            print(f"selectedResult exists: {'selectedResult' in res_data}")
            print(f"comparisonResults length: {len(res_data.get('comparisonResults', []))}")
            insights = res_data.get('insights', [])
            print("First 3 insights:")
            for line in insights[:3]:
                print(f"  - {line}")
            vc = res_data.get('varianceCurve', {})
            print(f"varianceCurve sizes: x={len(vc.get('x', []))}, y={len(vc.get('y', []))}")
        else:
            print(response.data.decode())

if __name__ == '__main__':
    test_api()
