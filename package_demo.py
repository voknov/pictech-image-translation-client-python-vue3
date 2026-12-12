"""生成可在没有 Node.js 的电脑上运行的分享包。"""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
TEMPLATE_DOCS = (
    "docs/self-hosted-templates.md",
    "docs/editor_annotation_template.mysql.sql",
    "docs/watermark-templates.openapi.yaml",
)


def package(without_demo_images=False, templates_only=False):
    manifest = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))
    version = manifest["dependencies"]["vue-pic-tech-editor"]
    if templates_only:
        name = f"pictech-watermark-templates-{version}"
        archive = ROOT / "releases" / (name + ".zip")
        archive.parent.mkdir(exist_ok=True)
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as output:
            for relative in TEMPLATE_DOCS:
                output.write(ROOT / relative, name + "/" + Path(relative).name)
        print(archive)
        return

    name = f"pictech-editor-vue3-{version}"
    if without_demo_images:
        name += "-no-samples"
    if not all((ROOT / "frontend/dist" / file).is_file() for file in ("index.html", "editor-config.json")):
        raise SystemExit("请先在 frontend 目录运行 npm run build")

    # 只选取示例使用的文件，避免把本地账号、日志及上传内容放进压缩包。
    patterns = [
        "README.md", ".gitignore", "run.py", "check_templates.py", "package_demo.py",
        "docs/configuration.md", "docs/watermark-templates.md", *TEMPLATE_DOCS,
        "backend/.env.example", "backend/requirements*.txt", "backend/app/**/*.py", "backend/tests/*.py",
        "frontend/package*.json", "frontend/vue.config.js", "frontend/src/*.js", "frontend/src/*.vue",
        "frontend/public/index.html", "frontend/public/editor-config.json",
        "frontend/dist/index.html", "frontend/dist/editor-config.json", "frontend/dist/js/*.js", "frontend/dist/css/*.css",
    ]
    if not without_demo_images:
        patterns.append("docs/demo.png")
        for folder in ("frontend/public", "frontend/dist"):
            patterns.extend([folder + "/landscape.png", folder + "/portrait.png"])
    files = sorted({path for pattern in patterns for path in ROOT.glob(pattern) if path.is_file()})
    archive = ROOT / "releases" / (name + ".zip")
    archive.parent.mkdir(exist_ok=True)
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as output:
        for path in files:
            target = name + "/" + path.relative_to(ROOT).as_posix()
            if without_demo_images and path.name == "editor-config.json":
                config = json.loads(path.read_text(encoding="utf-8"))
                config["showDemoImages"] = False
                output.writestr(target, json.dumps(config, ensure_ascii=False, indent=2) + "\n")
            elif without_demo_images and path.name == "README.md":
                lines = path.read_text(encoding="utf-8").splitlines()
                output.writestr(target, "\n".join(
                    "**当前为无样图版。** 请使用自己的图片，跳过横图和竖图的演示步骤。"
                    if "(docs/demo.png)" in line else line for line in lines
                ) + "\n")
            else:
                output.write(path, target)
    print(archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--without-demo-images", action="store_true", help="生成关闭样图且不含示例图片的独立分享包")
    variants.add_argument("--templates-only", action="store_true", help="仅打包客户自存模板的接口说明、OpenAPI 和 MySQL 建表脚本")
    package(**vars(parser.parse_args()))
