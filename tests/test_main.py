import pytest
from fastapi.testclient import TestClient
from main import app, calculate_file_hash, process_image
from pathlib import Path
from PIL import Image

JPG_IMAGE_PATH = Path('photos/test_image_1.jpg')
HEIC_IMAGE_PATH = Path('photos/test_image_2.HEIC')

client = TestClient(app)

@pytest.fixture
def test_image_jpg():
    """Provide a test image path"""
    image_path = Path(__file__).parent / 'photos' / 'test_image_1.jpg'
    if not image_path.exists():
        pytest.skip(f"Test image not found: {image_path}")
    return image_path

@pytest.fixture
def test_image_heic():
    """Provide a test image path"""
    image_path = Path(__file__).parent / 'photos' / 'test_image_2.heic'
    if not image_path.exists():
        pytest.skip(f"Test image not found: {image_path}")
    return image_path

def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_calculate_file_hash():
    # Create a test file
    test_file = Path("test_sample.txt")
    test_file.write_text("test content")

    hash1 = calculate_file_hash(test_file)
    hash2 = calculate_file_hash(test_file)

    assert hash1 == hash2  # Same file = same hash
    assert len(hash1) == 64  # SHA-256 is 64 hex chars

    test_file.unlink()  # Cleanup

def test_get_photos():
    response = client.get("/api/photos")
    assert response.status_code == 200
    assert "photos" in response.json()

def test_process_image(test_image_jpg):
    img = Image.open(test_image_jpg)
    path = process_image(img, 1)
    assert path == 'originals/photo_1.JPEG'
def test_process_image_heic(test_image_heic):
    img = Image.open(test_image_heic)
    path = process_image(img, 1)
    assert path == 'HEIC'