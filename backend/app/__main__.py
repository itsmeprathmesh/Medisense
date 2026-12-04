"""Run the local API using environment-configurable host and port."""

import os

from dotenv import load_dotenv
import uvicorn


if __name__ == "__main__":
    load_dotenv()
    uvicorn.run(
        "app.main:app",
        host=os.getenv("API_HOST", "127.0.0.1"),
        port=int(os.getenv("API_PORT", "8000")),
        reload=True,
    )
