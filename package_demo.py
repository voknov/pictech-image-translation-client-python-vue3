"""生成可在没有 Node.js 的电脑上运行的分享包。"""
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent


def package():
    manifest = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))
    version = manifest["dependencies"]["vue-pic-tech-editor"]
    name = f"pictech-editor-vue3-{version}"
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise SystemExit("请先在 frontend 目录运行 npm run build")

    # 只选取示例使用的文件，避免把本地账号、日志及上传内容放进压缩包。
    patterns = [
        "README.md", ".gitignore", "run.py", "check_templates.py", "package_demo.py",
        "docs/demo.png", "docs/watermark-templates.md",
        "backend/.env.example", "backend/requirements*.txt", "backend/app/**/*.py", "backend/tests/*.py",
        "frontend/package*.json", "frontend/vue.config.js", "frontend/src/*.js", "frontend/src/*.vue",
        "frontend/public/index.html", "frontend/public/*.png",
        "frontend/dist/index.html", "frontend/dist/*.png", "frontend/dist/js/*.js", "frontend/dist/css/*.css",
    ]
    files = sorted({path for pattern in patterns for path in ROOT.glob(pattern) if path.is_file()})
    archive = ROOT / "releases" / (name + ".zip")
    archive.parent.mkdir(exist_ok=True)
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as output:
        for path in files:
            output.write(path, name + "/" + path.relative_to(ROOT).as_posix())
    print(archive)


if __name__ == "__main__":
    package()
