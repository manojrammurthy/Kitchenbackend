from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import os
import json
from datetime import datetime
import zipfile
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2 import service_account
from googleapiclient.errors import HttpError
from django.conf import settings
from io import BytesIO
import logging
from django.template.loader import render_to_string
logger = logging.getLogger('django')
from google.auth.exceptions import GoogleAuthError
import tempfile
import io, re, random, time, base64
import pandas as pd
from django.http import HttpResponse
from .models import *
import subprocess
from google.auth import exceptions

# Postgres backup
def remove_bidi_chars(text):
    bidi_chars = [
        '\u202A', '\u202B', '\u202C',
        '\u202D', '\u202E',
        '\u2066', '\u2067', '\u2068', '\u2069'
    ]
    return re.sub(f"[{''.join(bidi_chars)}]", '', text)

def backup_db():
    backup_drive_folder = settings.BACK_UP_DRIVE_FOLDER
    credentials_file_path = settings.CREDENTIALS_FILE_PATH
    # Load credentials from the file
    with open(credentials_file_path, "r") as json_file:
        credentials_data = json.load(json_file)
    credentials = service_account.Credentials.from_service_account_info(credentials_data)
    service = build('drive', 'v3', credentials=credentials)

    # Creating timestamp for the backup file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    formatted_timestamp = f"{timestamp[:4]}_{timestamp[4:6]}_{timestamp[6:8]}_{timestamp[9:11]}_{timestamp[11:13]}_{timestamp[13:]}"

    with tempfile.NamedTemporaryFile(delete=False) as temp_zip_file:
        temp_zip_path = temp_zip_file.name
        try:
            with zipfile.ZipFile(temp_zip_path, 'w') as zipf:
                # Backup PostgreSQL database using pg_dump
                db_backup_file_name = f'db_{formatted_timestamp}.sql'
                os.environ["PGPASSWORD"] = settings.DATABASES['default']['PASSWORD']

                # Command to dump the PostgreSQL database
                db_dump_command = [
                    "pg_dump", 
                    "-U", settings.DATABASES['default']['USER'],
                    "-h", settings.DATABASES['default']['HOST'],
                    "-p", str(settings.DATABASES['default']['PORT']),
                    "-d", settings.DATABASES['default']['NAME']
                ]

                try:
                    # db_dump_output = subprocess.check_output(db_dump_command, stderr=subprocess.STDOUT)
                    # Write the database dump to the zip file in memory
                    # zipf.writestr(db_backup_file_name, db_dump_output)
                    db_dump_output = subprocess.check_output(db_dump_command, stderr=subprocess.STDOUT)
                    # Decode bytes to string
                    decoded_output = db_dump_output.decode('utf-8', errors='replace')
                    # Remove invisible bidi characters
                    sanitized_output = remove_bidi_chars(decoded_output)
                    # Write the sanitized dump back into the ZIP file
                    zipf.writestr(db_backup_file_name, sanitized_output.encode('utf-8'))
                except subprocess.CalledProcessError as e:
                    logger.error(f"pg_dump failed: {e.output}")
                    print(f"pg_dump failed: {e.output}")
                    return

                # Backup media files
               # if os.path.exists(settings.MEDIA_ROOT) and os.path.isdir(settings.MEDIA_ROOT):
               #     print(f"Backing up all media from: {settings.MEDIA_ROOT}")
               #     for root, dirs, files in os.walk(settings.MEDIA_ROOT):
               #         for file in files:
               #             file_path = os.path.join(root, file)

               #             arcname = os.path.relpath(file_path, settings.MEDIA_ROOT)
               #             arcname = os.path.join('media', arcname)

               #             try:
               #                 zipf.write(file_path, arcname=arcname)
               #             except Exception as e:
               #                 logging.error(f"Failed to add {file} to the zip: {e}")
               #                 print(f"Failed to add {file} to the zip: {e}")

                # Backup all log files inside the logs directory
                logs_dir = os.path.join(settings.BASE_DIR, 'logs')
                if os.path.isdir(logs_dir):
                    for root, dirs, files in os.walk(logs_dir):
                        for file in files:
                            file_path = os.path.join(root, file)
                            # Create archive name relative to logs directory
                            arcname = os.path.relpath(file_path, settings.BASE_DIR)
                            try:
                                zipf.write(file_path, arcname=arcname)
                            except Exception as e:
                                logger.error(f"Failed to add log file {file_path} to the zip: {e}")
                                print(f"Failed to add log file {file_path} to the zip: {e}")

            print(f"Backup zip file created successfully at {temp_zip_path}")
        except Exception as e:
            print(f"Error creating backup zip: {e}")
            logger.error(f"Error creating backup zip: {e}")
            return

    # Upload the zip file buffer to Google Drive
    zip_backup_metadata = {'name': f'backup_{formatted_timestamp}.zip', 'parents': [backup_drive_folder]}
    zip_media = MediaFileUpload(temp_zip_path, mimetype='application/zip')
    try:
        service.files().create(body=zip_backup_metadata, media_body=zip_media, fields='id').execute()
        logger.info("Backup uploaded to Google Drive successfully")
        print("Backup uploaded to Google Drive successfully")
    except HttpError as error:
        if error.resp.status == 401:
            print("Authentication Error: Invalid or expired credentials.")
        else:
            print(f"An error occurred: {error}")
    except exceptions.GoogleAuthError as auth_error:
        print(f"Authentication Error: {auth_error}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


scheduler_started = False

def start_schedulers():
    global scheduler_started
    if not scheduler_started:
        scheduler = BackgroundScheduler()
        # scheduler.add_job(backup_db, CronTrigger( hour=12, minute=43))
        scheduler.start()
        print("Scheduler started with the following jobs:")
        scheduler.print_jobs()
        scheduler_started = True
        print("Scheduler started.")

