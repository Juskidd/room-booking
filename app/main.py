from fastapi import FastAPI

app = FastAPI(title="Бронирование переговорных")


@app.get("/api/v1/health")
async def health():
    return {"status": "ok"}
