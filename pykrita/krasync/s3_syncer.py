import boto3
import os
import threading
from .settings_manager import SettingsManager
from PyQt5.QtCore import QObject, pyqtSignal

class S3ProgressCallback:
    def __init__(self, filename, total_size, syncer):
        self._filename = filename
        self._size = total_size
        self._syncer = syncer
        self._seen_so_far = 0
        self._lock = threading.Lock()

    def __call__(self, bytes_amount):
        with self._lock:
            self._seen_so_far += bytes_amount
            percentage = (self._seen_so_far / self._size) * 100
            self._syncer.syncProgress.emit(self._filename, int(percentage))

class S3Syncer(QObject):
    syncStarted = pyqtSignal(str) # filename
    syncFinished = pyqtSignal(str) # filename
    syncProgress = pyqtSignal(str, int) # filename, percentage
    syncFailed = pyqtSignal(str, str) # filename, error

    def __init__(self):
        super().__init__()
        self.settings = SettingsManager()

    def sync_file_async(self, file_path):
        if not self.settings.enabled:
            return

        # Run in a separate thread to avoid freezing Krita
        thread = threading.Thread(target=self._sync_file, args=(file_path,))
        thread.daemon = True
        thread.start()

    def _sync_file(self, file_path):
        if not os.path.exists(file_path):
            return

        file_name = os.path.basename(file_path)
        self.syncStarted.emit(file_name)

        aws_key = self.settings.aws_access_key
        aws_secret = self.settings.aws_secret_key
        bucket = self.settings.bucket_name
        region = self.settings.region
        endpoint_url = self.settings.endpoint_url
        prefix = self.settings.prefix

        if not aws_key or not aws_secret or not bucket:
            self.syncFailed.emit(file_name, "S3 configuration incomplete")
            return

        try:
            client_kwargs = {
                'aws_access_key_id': aws_key,
                'aws_secret_access_key': aws_secret,
                'region_name': region
            }
            
            if endpoint_url:
                client_kwargs['endpoint_url'] = endpoint_url

            s3 = boto3.client('s3', **client_kwargs)
            
            object_key = os.path.join(prefix, file_name).lstrip('/')
            file_size = os.path.getsize(file_path)
            
            callback = S3ProgressCallback(file_name, file_size, self)

            s3.upload_file(
                file_path, 
                bucket, 
                object_key,
                Callback=callback
            )
            
            print(f"KraSync: Successfully uploaded {file_name}")
            self.syncFinished.emit(file_name)
            
        except Exception as e:
            error_msg = str(e)
            print(f"KraSync Upload Exception: {error_msg}")
            self.syncFailed.emit(file_name, error_msg)

    def list_files(self):
        """Fetches a list of .kra files from S3. Returns list of keys."""
        aws_key = self.settings.aws_access_key
        aws_secret = self.settings.aws_secret_key
        bucket = self.settings.bucket_name
        region = self.settings.region
        endpoint_url = self.settings.endpoint_url
        prefix = self.settings.prefix

        if not aws_key or not aws_secret or not bucket:
            raise ValueError("S3 configuration is incomplete.")

        try:
            client_kwargs = {
                'aws_access_key_id': aws_key,
                'aws_secret_access_key': aws_secret,
                'region_name': region
            }
            if endpoint_url:
                client_kwargs['endpoint_url'] = endpoint_url

            s3 = boto3.client('s3', **client_kwargs)
            
            paginator = s3.get_paginator('list_objects_v2')
            kra_files = []
            
            for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
                if 'Contents' in page:
                    for obj in page['Contents']:
                        key = obj['Key']
                        if key.endswith('.kra'):
                            # Strip prefix for cleaner display if needed, but keeping full key for now
                            kra_files.append(key)
            
            return sorted(kra_files)
        except Exception as e:
            print(f"KraSync List Error: {str(e)}")
            raise e

    def download_file(self, object_key, local_path):
        """Downloads a file from S3 to local_path."""
        aws_key = self.settings.aws_access_key
        aws_secret = self.settings.aws_secret_key
        bucket = self.settings.bucket_name
        region = self.settings.region
        endpoint_url = self.settings.endpoint_url

        try:
            client_kwargs = {
                'aws_access_key_id': aws_key,
                'aws_secret_access_key': aws_secret,
                'region_name': region
            }
            if endpoint_url:
                client_kwargs['endpoint_url'] = endpoint_url

            s3 = boto3.client('s3', **client_kwargs)
            s3.download_file(bucket, object_key, local_path)
            return True
        except Exception as e:
            print(f"KraSync Download Error: {str(e)}")
            raise e
