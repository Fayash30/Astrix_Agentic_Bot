
import os
import uvicorn

from app.core.config import get_settings


if __name__ == "__main__":

    settings = get_settings()

    production = settings.app_env == "production"

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0" if production else "127.0.0.1",
        port=int(os.getenv("PORT", "8000")),
        reload=not production,
        workers=1,
    )
