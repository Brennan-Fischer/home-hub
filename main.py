import hashlib
import os.path

from fastapi import FastAPI, HTTPException, File, Depends, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from database import get_db
from models import Photo
from pathlib import Path
import shutil
from PIL import Image
from PIL.ExifTags import TAGS
from pillow_heif import register_heif_opener
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from datetime import datetime, timedelta

ORIGINALS_PATH = Path('uploads/originals')
THUMBNAILS_PATH = Path('uploads/thumbnails')
WEB_PATH = Path('uploads/web')
CONVERTED_PATH = Path('uploads/converted')
THUMBNAIL_SIZE = (600, 600)
THUMBNAIL_QUALITY = 85

register_heif_opener()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

dummy_photos = [
    {
        "id": 1,
        "filename": "image_1.jpg",
        "date_taken": "2024-07-15T14:23:45",
        "thumbnail_url": "/api/photos/1/thumbnail",
        "people" : ["India", "Layla"]
    },
    {
        "id": 2,
        "filename": "image_2.jpg",
        "date_taken": "2025-08-15T14:22:45",
        "thumbnail_url": "/api/photos/2/thumbnail",
        "people" : ["Brennan","Rachel","India", "Layla"]
    },
    {
        "id": 3,
        "filename": "image_3.jpg",
        "date_taken": "2024-05-15T14:21:45",
        "thumbnail_url": "/api/photos/3/thumbnail",
        "people" : ["India", "Layla"]
    },
    {
        "id": 4,
        "filename": "image_4.jpg",
        "date_taken": "2025-09-15T14:22:45",
        "thumbnail_url": "/api/photos/4/thumbnail",
        "people" : ["Brennan","Rachel","India", "Layla"]
    }
]

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "Home Hub API is running"
    }

@app.get("/api/photos")
async def get_photos(
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        people: Optional[str] = None

):
    date_from_dt = datetime.fromisoformat(date_from) if date_from else None
    date_to_dt = datetime.fromisoformat(date_to) if date_to else None
    people_list = [p.strip() for p in people.split(',') if p.strip()] if people else None
    if date_to_dt:
        date_to_dt = date_to_dt + timedelta(days=1)

    filtered_photos = []
    for photo in dummy_photos:
        date_taken_dt = datetime.fromisoformat(photo["date_taken"]) if photo["date_taken"] else None
        if not date_taken_dt:
            continue
        elif date_from_dt and date_taken_dt < date_from_dt:
            continue
        elif date_to_dt and date_taken_dt >= date_to_dt:
            continue
        elif people_list and not all(person in photo["people"] for person in people_list):
            continue
        else:
            filtered_photos.append(photo)

    return {
        "photos": filtered_photos,
        "total": len(filtered_photos),
        "filters": {
            "date_from": date_from,
            "date_to": date_to,
            "people": people_list
        }
    }
@app.get("/api/photos/{photo_id}")
async def get_photos(photo_id:int):
    for photo in dummy_photos:
        if photo["id"] == photo_id:
            return photo
    raise HTTPException(status_code=404, detail="Photo not found")

@app.get("/api/photos/{photo_id}/thumbnail")
async def get_photos(photo_id:int):
    photo = next((p for p in dummy_photos if p["id"]== photo_id), None)
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    thumbnail_path = f"uploads/thumbnails/thumbnail_{photo_id}.jpg"
    if not os.path.exists(thumbnail_path):
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    return FileResponse(thumbnail_path, media_type="image/jpeg")

@app.post("/api/photos/upload")
async def post_photo(file: UploadFile = File(...),
                     db: Session = Depends(get_db)):
    original_path= None
    web_path = None
    thumb_path = None
    try:
        format= validate_upload_file(file)
        photo = Photo(
            original_path = 'pending',
            web_path = 'pending',
            thumbnail_path = 'pending',
            width=0,
            height=0,
            file_size=0,
            original_format=format
        )
        db.add(photo)
        db.flush()

        filename= f"photo_{photo.id}.{format}"
        upload_dir = Path("uploads/originals")
        upload_dir.mkdir(parents=True, exist_ok=True)
        original_path=upload_dir / filename
        with original_path.open('wb') as buffer:
            await file.seek(0)
            shutil.copyfileobj(file.file, buffer)
        if not original_path:
            raise Exception("File was not saved")
        if original_path.stat().st_size == 0:
            raise Exception("File is empty (0 bytes)")
        await file.close()

        file_hash = calculate_file_hash(original_path)

        existing = db.query(Photo).filter(
            Photo.file_hash == file_hash,
            Photo.id != photo.id
        ).first()

        if existing:
            original_path.unlink()
            db.rollback()
            raise HTTPException(
                409,
                detail=f"Duplicate photo detected. Already exists as ID {existing.id}"
            )



        img = Image.open(original_path)
        web_path = convert_to_web_format(img, photo.id)
        thumb_path = create_thumbnail(img, photo.id)
        make, model = extract_make_and_model(img)

        photo.original_path = str(original_path)
        photo.web_path = str(web_path)
        photo.thumbnail_path = str(thumb_path)
        photo.width = img.width
        photo.height = img.height
        photo.file_size = original_path.stat().st_size
        photo.file_hash = file_hash
        photo.date_taken = extract_date_take(img)
        photo.camera_make = make
        photo.camera_model = model


        db.commit()

        return {
            "id": photo.id,
            "filename": filename,
            "status": "uploaded",
            "width": photo.width,
            "height": photo.height,
            "size": photo.file_size

        }

    except Exception as e:
        db.rollback()
        if original_path and original_path.exists():
            original_path.unlink()
        if  thumb_path and thumb_path.exists():
            thumb_path.unlink()
        if  web_path and web_path.exists():
            web_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"Upload failed: {str(e)}"
        )

def calculate_file_hash(filepath: Path) -> str:
    sha256 = hashlib.sha256()
    with filepath.open("rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
        return sha256.hexdigest()

def extract_date_take(img:Image.Image) -> Optional[datetime]:
    try:
        exif = img.getexif()
        if not exif:
            return None
        for tag_id, value in exif.items():
            tag_name = TAGS.get(tag_id)
            if tag_name == 'DateTime':
                return datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
        return None
    except:
        return None

def extract_make_and_model(img:Image.Image) -> tuple[Optional[str], Optional[str]]:
    try:
        exif = img.getexif()
        if not exif:
            return None, None
        make = None
        model = None
        for tag_id, value in exif.items():
            tag_name = TAGS.get(tag_id)
            if tag_name == 'Make':
                make = value
            elif tag_name == 'Model':
                model = value
        return make, model
    except:
        return None, None

def convert_to_web_format(img:Image.Image, id: int) -> Path:
    """Handles HEIC conversion or returns original path"""
    web_path = None
    if img.format.lower() in ['heic', 'heif']:
        CONVERTED_PATH.mkdir(parents=True, exist_ok=True)
        converted_path = CONVERTED_PATH / f'photo_{id}.jpg'
        if img.mode != 'RGB':
            img = img.convert('RGB')
        img.save(converted_path, 'JPEG', quality=95, optimize=True)
        web_path = converted_path
    elif img.format.lower() in ['jpg', 'jpeg']:
        web_path = ORIGINALS_PATH / f'photo_{id}.jpg'
    else:
        raise HTTPException(status_code=500, detail=f'invalid file type of {img.format}')
    return web_path

def create_thumbnail(img: Image.Image, id: int) -> Path:
    THUMBNAILS_PATH.mkdir(parents=True, exist_ok=True)
    thumbnail_path = THUMBNAILS_PATH / f'thumbnail_{id}.jpg'
    thumb = img.copy()
    thumb.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
    if thumb.mode != 'RGB':
        thumb = thumb.convert('RGB')
    thumb.save(thumbnail_path, 'JPEG', quality=THUMBNAIL_QUALITY, optimize=True)
    return thumbnail_path



def validate_upload_file(file: UploadFile) -> str:
    """Validates file type and returns format"""
    format = file.filename.split('.')[-1].lower()
    allowed_formats = ['jpg', 'jpeg', 'heic', 'heif']
    if format not in allowed_formats:
        raise HTTPException(400, f"Unsupported format: {format}")
    return format


if __name__ == "__main__":

    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)