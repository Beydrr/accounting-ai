# drive_handler.py

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from drive_auth import get_drive_credentials
from config import DRIVE_FOLDER_ID


creds = get_drive_credentials()

drive_service = build(
    "drive",
    "v3",
    credentials=creds
)


def upload_file_to_drive(file_path, filename):

    metadata = {
        "name": filename,
        "parents": [DRIVE_FOLDER_ID]
    }

    media = MediaFileUpload(
        file_path,
        resumable=True
    )

    file = drive_service.files().create(
        body=metadata,
        media_body=media,
        fields="id, webViewLink"
    ).execute()

    file_id = file.get("id")

    drive_service.permissions().create(
        fileId=file_id,
        body={
            "type": "anyone",
            "role": "reader"
        }
    ).execute()

    return file.get("webViewLink")