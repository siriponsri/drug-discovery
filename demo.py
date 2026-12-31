"""Start loopback-only demonstration with an isolated store."""
import os
from pathlib import Path

if __name__=="__main__":
    os.environ["DESK_DEMO"]="1"
    os.environ["DESK_DB"]=str(Path(__file__).resolve().parent/".local"/"synthetic-demo.sqlite")
    os.environ.pop("DESK_TEST_FAILURE",None)
    import uvicorn
    from app import app
    uvicorn.run(app,host="127.0.0.1",port=8766,access_log=False)
