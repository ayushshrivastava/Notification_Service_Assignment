from fastapi import Request
from src.utils.logger import get_logger

logger = get_logger("api")


# log incoming requests and outgoing responses
async def log_requests(request: Request, call_next):
    logger.info(
        "request_received",
        extra={"extra_data": {"method": request.method, "path": request.url.path}},
    )

    response = await call_next(request)

    logger.info(
        "request_completed",
        extra={
            "extra_data": {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
            }
        },
    )

    return response
