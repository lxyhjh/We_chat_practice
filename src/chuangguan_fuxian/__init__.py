def main() -> None:
    import uvicorn

    uvicorn.run("chuangguan_fuxian.api:app", host="127.0.0.1", port=8000)
