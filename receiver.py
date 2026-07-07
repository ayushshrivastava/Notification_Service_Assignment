from fastapi import FastAPI, Request, HTTPException
import random
from collections import defaultdict
from threading import Lock
from datetime import datetime

app = FastAPI()

channel_counts = defaultdict(int)
total_count = 0

lock = Lock()


@app.post("/send/{channel}")
async def receive_notification(channel: str, request: Request):
    global total_count

    data = await request.json()

    with lock:
        channel_counts[channel] += 1
        total_count += 1

        current_channel_count = channel_counts[channel]
        current_total = total_count

    log = {
        "timestamp": datetime.utcnow().isoformat(),
        "channel": channel,
        "channel_count": current_channel_count,
        "total_count": current_total,
        "payload": data,
    }

    print(
        f"\n{log['total_count']} {log['timestamp']} {log['channel']}-{log['channel_count']}"
    )
    print(data)

    if random.random() < 0.2:
        raise HTTPException(status_code=500, detail="Simulated provider failure")

    return {
        "provider_id": f"{channel}-{current_channel_count}",
        "channel_count": current_channel_count,
        "total_count": current_total,
    }
