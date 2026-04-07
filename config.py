from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DOWNLOADS_DIR = DATA_DIR / "downloads"
DB_PATH = DATA_DIR / "cnpj.duckdb"

# WebDAV
WEBDAV_BASE = "https://arquivos.receitafederal.gov.br"
SHARE_TOKEN = "YggdBLfdninEJX9"
WEBDAV_ROOT = f"{WEBDAV_BASE}/public.php/dav/files/{SHARE_TOKEN}/"

# Download
DOWNLOAD_TIMEOUT = 60
DOWNLOAD_RETRIES = 3
DOWNLOAD_CHUNK_SIZE = 8192
