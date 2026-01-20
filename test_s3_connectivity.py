import sys
import os
from unittest.mock import MagicMock

# Mock Krita module before importing our syncer
sys.modules['krita'] = MagicMock()

from pykrita.krasync.s3_syncer import S3Syncer
from pykrita.krasync.settings_manager import SettingsManager

def test_s3_upload():
    print("--- KraSync S3 Test ---")
    
    # Manually configure settings for test
    # Usage: python3 test_s3.py <key> <secret> <bucket> <region> <file_path>
    if len(sys.argv) < 6:
        print("Usage: python3 test_s3.py <key> <secret> <bucket> <region> <file_path>")
        return

    key, secret, bucket, region, file_path = sys.argv[1:6]

    # Mock settings manager
    mock_settings = MagicMock()
    mock_settings.enabled = True
    mock_settings.aws_access_key = key
    mock_settings.aws_secret_key = secret
    mock_settings.bucket_name = bucket
    mock_settings.region = region
    mock_settings.prefix = "test-uploads"

    syncer = S3Syncer()
    syncer.settings = mock_settings

    print(f"Uploading {file_path} to {bucket}...")
    # Using private method for synchronous test
    syncer._sync_file(file_path)
    print("Test finished. Check your S3 bucket and console output.")

if __name__ == "__main__":
    # Add project root to sys.path
    sys.path.append(os.getcwd())
    test_s3_upload()
