"""Vibecoding GPT Sol 5.2. Audit and remove recognized geolocation tags from smartphone photos.

Python 3.9+. Put ExifTool beside this script or on PATH.
Run: py -3 photo_geo_cleaner.py
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


EXTENSIONS = {
    ".jpg": {"JPEG"}, ".jpeg": {"JPEG"}, ".jpe": {"JPEG"},
    ".heic": {"HEIC", "HEIF"}, ".heif": {"HEIC", "HEIF"},
    ".png": {"PNG"}, ".webp": {"WEBP"}, ".avif": {"AVIF"},
}
LOCATION = re.compile(
    r"^(?:gps\w*|geo(?:location|tag|tiff)\w*|(?:location|sublocation)\w*|"
    r"(?:(?:source|dest|destination)?(?:latitude|longitude))|"
    r"(?:city|country(?:name|code|primarylocation(?:name|code))?|"
    r"state|province|provincestate|worldregion|streetaddress|"
    r"administrativearea|postalcode|iso6709))(?:-.*)?$",
    re.IGNORECASE,
)
TAG_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]*\Z")


def exiftool_path(directory):
    for name in ("exiftool.exe", "exiftool"):
        candidate = directory / name
        if candidate.is_file():
            return str(candidate)
    return shutil.which("exiftool")


def run_tool(tool, *args):
    # A UTF-8 argument stream avoids Windows code-page issues with filenames.
    process = subprocess.run(
        [tool, "-charset", "filename=UTF8", "-@", "-"],
        input="".join(f"{arg}\n" for arg in args).encode("utf-8"),
        capture_output=True,
        timeout=120,
        check=False,
    )
    output = process.stdout.decode("utf-8")
    diagnostic = process.stderr.decode("utf-8", errors="replace").strip()
    if process.returncode or diagnostic:
        raise ValueError(diagnostic or output.strip() or f"ExifTool exit {process.returncode}")
    return output


def inspect(tool, path):
    result = json.loads(run_tool(
        tool, "-j", "-G1:3:4", "-a", "-u", "-ee", "-e", "-n",
        "-all", "-ImageDataHash", str(path),
    ))[0]
    return result


def entries(metadata, name):
    return [value for key, value in metadata.items() if key.split(":")[-1] == name]


def primary(metadata, group, name):
    return metadata.get(f"{group}:Main:{name}", metadata.get(f"{group}:{name}"))


def image_signature(metadata):
    file_type = primary(metadata, "File", "FileType")
    if file_type == "Extended WEBP":
        file_type = "WEBP"
    widths = entries(metadata, "ImageWidth")
    heights = entries(metadata, "ImageHeight")
    if not file_type or not widths or not heights:
        raise ValueError("Не вдалося визначити формат або роздільну здатність.")
    orientation = primary(metadata, "IFD0", "Orientation") or 1
    return (file_type, widths[0], heights[0], orientation)


def location_tags(metadata):
    found = {}
    for key, value in metadata.items():
        parts = key.split(":")
        if len(parts) < 2:
            continue
        group, name = parts[0], parts[-1]
        normalized = name.replace("_", "").replace("-", "")
        if group == "GPS" or LOCATION.fullmatch(normalized):
            found[key] = value
    return found


def delete_arguments(found):
    arguments = set()
    for key in found:
        parts = key.split(":")
        group, name = parts[0], parts[-1]
        if not (TAG_PART.fullmatch(group) and TAG_PART.fullmatch(name)):
            raise ValueError(f"Недопустиме ім’я тегу: {key}")
        arguments.add("-GPS:all=" if group == "GPS" else f"-{group}:{name}=")
        # ExifTool writes structured IPTC Extension locations as whole records.
        if group == "XMP-iptcExt":
            for structure in ("LocationCreated", "LocationShown"):
                if name.startswith(structure):
                    arguments.add(f"-{group}:{structure}=")
    return sorted(arguments)


def check_read(metadata):
    diagnostics = entries(metadata, "Error") + entries(metadata, "Warning")
    if diagnostics:
        raise ValueError("; ".join(str(item) for item in diagnostics))


def process_photo(tool, source, output, report):
    # The temporary file lives on the same volume as the verified result.
    with tempfile.TemporaryDirectory(prefix="photo_", dir=output) as temp:
        working = Path(temp) / ("image" + source.suffix.lower())
        shutil.copyfile(source, working)
        before = inspect(tool, working)
        found = location_tags(before)
        report["геодані"] = found
        check_read(before)
        signature = image_signature(before)
        file_type, width, height, _ = signature
        if file_type not in EXTENSIONS[source.suffix.lower()]:
            raise ValueError(f"Формат {file_type} не відповідає розширенню файла.")

        report.update(формат=file_type, ширина=width, висота=height)
        if found:
            run_tool(tool, "-overwrite_original", *delete_arguments(found), str(working))
            after = inspect(tool, working)
            check_read(after)
            remaining = location_tags(after)
            if remaining:
                report["залишкові_теги"] = list(remaining)
                raise ValueError("Після очищення залишилися геодані.")
            if image_signature(after) != signature:
                raise ValueError("Змінився формат, роздільна здатність або орієнтація.")
            before_hash = entries(before, "ImageDataHash")
            if before_hash != entries(after, "ImageDataHash"):
                raise ValueError("Змінилася контрольна сума даних зображення.")
            report["хеш_даних_зображення_перевірено"] = bool(before_hash)
        working.replace(output / source.name)

    report["результат"] = "очищено" if found else "скопійовано, геотегів не виявлено"


def output_folder(directory):
    index = 1
    while True:
        name = "cleaned_photos" if index == 1 else f"cleaned_photos_{index:03d}"
        folder = directory / name
        try:
            folder.mkdir()
            return folder
        except FileExistsError:
            index += 1


def main():
    directory = Path(__file__).resolve().parent
    tool = exiftool_path(directory)
    if tool is None:
        if (directory / "exiftool(-k).exe").is_file():
            print("Перейменуйте exiftool(-k).exe на exiftool.exe та запустіть скрипт знову.")
        else:
            print("Потрібен ExifTool: https://exiftool.org/install.html")
        return 2

    output = output_folder(directory)
    photos = sorted(
        (path for path in directory.iterdir()
         if path.is_file() and path.suffix.lower() in EXTENSIONS),
        key=lambda path: path.name.casefold(),
    )
    failures = 0
    reports = []
    for source in photos:
        report = {"файл": source.name}
        try:
            process_photo(tool, source, output, report)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            report.update(результат="помилка", причина=str(error))
            failures += 1
        reports.append(report)
        print(f"{source.name} — {report['результат']}")

    report_path = output / "geolocation_report.json"
    summary = {
        "примітка": "Звіт містить вихідні координати. Передавайте лише очищені фото.",
        "перевірено": len(photos),
        "з_геоданими": sum(bool(item.get("геодані")) for item in reports),
        "помилок": failures,
        "файли": reports,
    }
    report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(f"Перевірено {len(photos)}. Помилок {failures}. Звіт: {report_path}")
    return int(bool(failures))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
