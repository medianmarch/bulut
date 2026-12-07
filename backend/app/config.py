import os
import socket
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    """Merkezi uygulama yapilandirmasi."""

    def __init__(self) -> None:
        default_db_path = (BASE_DIR / "telemetry.db").as_posix()
        self.DATABASE_URL: str = os.getenv(
            "DATABASE_URL", f"sqlite:///{default_db_path}"
        )
        self.JWT_SECRET: str = os.getenv(
            "JWT_SECRET", "dev-telemetry-secret-change-in-prod"
        )
        self.JWT_ALGORITHM: str = "HS256"
        self.JWT_EXPIRE_HOURS: int = int(os.getenv("JWT_EXPIRE_HOURS", "24"))
        upload_dir_env = os.getenv("UPLOAD_DIR")
        self.UPLOAD_DIR: Path = (
            Path(upload_dir_env) if upload_dir_env else (BASE_DIR / "uploads")
        )
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.CONTAINER_ID: str = os.getenv("HOSTNAME", socket.gethostname())


settings = Settings()
