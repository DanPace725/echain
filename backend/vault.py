import hashlib
import shutil
import os
import json
from pathlib import Path
from datetime import datetime
from fastapi import UploadFile
from config import settings

# Try to import Pillow for EXIF extraction
try:
    from PIL import Image
    from PIL.ExifTags import TAGS, GPSTAGS
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False


def calculate_hash(file_path: Path) -> str:
    """Calculate SHA-256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        # Read and update hash string value in blocks of 4K
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def extract_exif_metadata(file_path: Path, mime_type: str) -> dict:
    """
    Extract EXIF metadata from image files.
    Returns dict with GPS, capture time, device info, dimensions.
    """
    if not PILLOW_AVAILABLE:
        return {"error": "Pillow not installed"}
    
    if not mime_type or not mime_type.startswith("image/"):
        return {}
    
    try:
        with Image.open(file_path) as img:
            metadata = {
                "width": img.width,
                "height": img.height,
                "format": img.format,
                "mode": img.mode,
            }
            
            # Try to get EXIF data
            exif_data = img._getexif()
            if exif_data:
                # Parse common EXIF tags
                for tag_id, value in exif_data.items():
                    tag = TAGS.get(tag_id, tag_id)
                    
                    # Handle specific useful tags
                    if tag == "DateTimeOriginal":
                        metadata["capture_time"] = str(value)
                    elif tag == "DateTimeDigitized":
                        metadata["digitized_time"] = str(value)
                    elif tag == "Make":
                        metadata["device_make"] = str(value)
                    elif tag == "Model":
                        metadata["device_model"] = str(value)
                    elif tag == "Software":
                        metadata["software"] = str(value)
                    elif tag == "GPSInfo":
                        # Parse GPS data
                        gps_data = {}
                        for gps_tag_id, gps_value in value.items():
                            gps_tag = GPSTAGS.get(gps_tag_id, gps_tag_id)
                            gps_data[gps_tag] = str(gps_value)
                        
                        # Try to convert to decimal coordinates
                        try:
                            lat = gps_data.get("GPSLatitude")
                            lat_ref = gps_data.get("GPSLatitudeRef", "N")
                            lon = gps_data.get("GPSLongitude")
                            lon_ref = gps_data.get("GPSLongitudeRef", "E")
                            
                            if lat and lon:
                                # GPS coords are stored as tuple of (degrees, minutes, seconds)
                                metadata["gps_raw"] = {
                                    "latitude": lat,
                                    "latitude_ref": lat_ref,
                                    "longitude": lon,
                                    "longitude_ref": lon_ref
                                }
                        except Exception:
                            pass
                        
            return metadata
            
    except Exception as e:
        return {"error": f"Failed to extract metadata: {str(e)}"}


def extract_video_metadata(file_path: Path, mime_type: str) -> dict:
    """
    Extract basic metadata from video files.
    Note: Full video metadata requires ffprobe which we skip for MVP.
    """
    if not mime_type or not mime_type.startswith("video/"):
        return {}
    
    # Basic file stats for video
    stat = file_path.stat()
    return {
        "file_size_mb": round(stat.st_size / (1024 * 1024), 2),
        "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
    }


async def save_evidence_file(upload_file: UploadFile) -> dict:
    """
    Saves an uploaded file to the vault, calculating its hash and extracting metadata.
    Returns a dict with file details.
    """
    # Ensure vault directory exists
    vault_dir = settings.UPLOAD_DIR
    vault_dir.mkdir(parents=True, exist_ok=True)
    
    temp_path = vault_dir / f"temp_{upload_file.filename}"
    
    try:
        sha256_hash = hashlib.sha256()
        size_bytes = 0
        
        with open(temp_path, "wb") as buffer:
            while content := await upload_file.read(1024 * 1024):  # 1MB chunks
                buffer.write(content)
                sha256_hash.update(content)
                size_bytes += len(content)
                
        file_hash = sha256_hash.hexdigest()
        
        # Store file using hash as filename to avoid duplicates/collisions
        extension = Path(upload_file.filename).suffix
        final_filename = f"{file_hash}{extension}"
        final_path = vault_dir / final_filename
        
        if final_path.exists():
            os.remove(temp_path)
        else:
            os.rename(temp_path, final_path)
        
        # Extract metadata based on file type
        mime_type = upload_file.content_type
        metadata = {}
        
        if mime_type and mime_type.startswith("image/"):
            metadata = extract_exif_metadata(final_path, mime_type)
        elif mime_type and mime_type.startswith("video/"):
            metadata = extract_video_metadata(final_path, mime_type)
        
        return {
            "file_path": str(final_path),
            "file_hash": file_hash,
            "original_filename": upload_file.filename,
            "size_bytes": size_bytes,
            "mime_type": mime_type,
            "metadata_json": json.dumps(metadata) if metadata else None
        }

    except Exception as e:
        # Cleanup temp if something fails
        if temp_path.exists():
            os.remove(temp_path)
        raise e
    finally:
        await upload_file.close()

