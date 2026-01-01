from PIL import Image
from pathlib import Path

ORIGINALS_PATH = Path('./uploads/originals')
THUMBNAILS_PATH = Path('./uploads/thumbnails')
THUMBNAIL_SIZE = (600, 600)
THUMBNAIL_QUALITY = 85

THUMBNAILS_PATH.mkdir(exist_ok=True)

for img_file in ORIGINALS_PATH.glob('*.jpg'):
    photo_num = img_file.stem.split('_')[1]

    img = Image.open(img_file)
    img.thumbnail(THUMBNAIL_SIZE)
    output_path = THUMBNAILS_PATH / f'thumbnail_{photo_num}.jpg'
    img.save(
    output_path,
    'JPEG',
    quality=THUMBNAIL_QUALITY,
    optimize=True
)