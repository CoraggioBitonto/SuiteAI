from .storage import Archive
from .sync import SyncService

archive = Archive()
sync = SyncService(archive)
