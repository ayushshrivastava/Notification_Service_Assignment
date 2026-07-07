from typing import Annotated

from fastapi import FastAPI, Header

from src.middleware.logging import log_requests
from src.routes.users import router as pref_router
from src.routes.notifications import router as notification_router

app = FastAPI()

app.middleware("http")(log_requests)
app.include_router(pref_router)
app.include_router(notification_router)
