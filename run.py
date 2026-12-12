import argparse
import os

import uvicorn

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PicTech 编辑器测试示例")
    parser.add_argument("--demo", action="store_true", help="仅在内存中演示模板，不访问 PicTech")
    args = parser.parse_args()
    os.environ["PICTECH_LOCAL_DEMO"] = "1" if args.demo else "0"
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=not args.demo)
