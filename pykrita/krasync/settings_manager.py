import os
from krita import Krita

class SettingsManager:
    GROUP_NAME = "KraSync"

    def get_setting(self, key, default=""):
        return Krita.instance().readSetting(self.GROUP_NAME, key, default)

    def set_setting(self, key, value):
        Krita.instance().writeSetting(self.GROUP_NAME, key, value)

    @property
    def aws_access_key(self):
        return self.get_setting("aws_access_key")

    @property
    def aws_secret_key(self):
        return self.get_setting("aws_secret_key")

    @property
    def bucket_name(self):
        return self.get_setting("bucket_name")

    @property
    def region(self):
        return self.get_setting("region", "us-east-1")

    @property
    def endpoint_url(self):
        return self.get_setting("endpoint_url", "")

    @property
    def prefix(self):
        return self.get_setting("prefix", "")

    @property
    def local_sync_dir(self):
        default_dir = os.path.join(os.path.expanduser("~"), "KritaS3Sync")
        return self.get_setting("local_sync_dir", default_dir)

    @property
    def enabled(self):
        val = self.get_setting("enabled", "true")
        if isinstance(val, bool):
            return val
        return str(val).lower() == "true"
