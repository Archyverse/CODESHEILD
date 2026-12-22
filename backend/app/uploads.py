"""Validate archive members in memory. Never extract ZIP paths onto the filesystem."""

import io
import re
import stat
import zipfile
from pathlib import PurePosixPath

from .config import EXTENSIONS, IGNORE, MAX_EXTRACTED, MAX_FILE, MAX_FILES, MAX_UPLOAD


class InputError(Exception):
    def __init__(self, code, message, status=400):
        self.code, self.message, self.status = code, message, status


def checked_path(name):
    name = name.replace("\\", "/")
    path = PurePosixPath(name)
    if (
        not name
        or name.startswith("/")
        or ".." in path.parts
        or re.match(r"^[A-Za-z]:", name)
        or any(ord(c) < 32 for c in name)
        or len(name) > 240
    ):
        raise InputError("UNSAFE_PATH", "A file has an unsafe path.")
    return path


def validate_files(uploads):
    """Return bounded UTF-8 text and metadata. Unsupported archive assets are skipped."""
    files, seen, total = [], set(), 0
    if sum(len(blob) for _, blob in uploads) > MAX_UPLOAD:
        raise InputError("UPLOAD_LIMIT", "Upload exceeds the configured size limit.", 413)

    def add(name, blob, archive=False):
        nonlocal total
        path = checked_path(name)
        if any(part in IGNORE for part in path.parts):
            return
        suffix = path.suffix.lower()
        if suffix not in EXTENSIONS:
            if archive and suffix in {
                ".md",
                ".txt",
                ".css",
                ".svg",
                ".png",
                ".jpg",
                ".lock",
                ".toml",
                ".yaml",
                ".yml",
            }:
                return
            raise InputError("UNSUPPORTED_FILE_TYPE", f"Unsupported file type: {suffix or '(none)'}")
        if len(blob) > MAX_FILE:
            raise InputError("FILE_LIMIT", "An individual source file is too large.", 413)
        total += len(blob)
        if total > MAX_EXTRACTED or len(files) >= MAX_FILES:
            raise InputError("EXTRACTED_LIMIT", "Project exceeds extracted size or file-count limits.", 413)
        try:
            content = blob.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise InputError("BINARY_FILE", "Only UTF-8 source files are supported.") from None
        if "\x00" in content or any(ord(c) < 9 for c in content):
            raise InputError("BINARY_FILE", "Binary content is not permitted.")
        if any(len(line) > 10000 for line in content.splitlines()):
            raise InputError(
                "LINE_LIMIT", "A source line exceeds 10,000 characters. Upload unminified source.", 413
            )
        normalized = str(path)
        if normalized.casefold() in seen:
            raise InputError("DUPLICATE_PATH", "The upload contains duplicate file paths.")
        seen.add(normalized.casefold())
        files.append({"relative_path": normalized, "language": EXTENSIONS[suffix], "content": content})

    for name, blob in uploads:
        if name.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(blob)) as archive:
                    entries = archive.infolist()
                    if len(entries) > MAX_FILES * 4 or sum(x.file_size for x in entries) > MAX_EXTRACTED:
                        raise InputError("ARCHIVE_LIMIT", "Archive exceeds extraction limits.", 413)
                    for entry in entries:
                        checked_path(entry.filename)
                        if entry.flag_bits & 1:
                            raise InputError(
                                "ENCRYPTED_ZIP", "Password-protected archives are not supported."
                            )
                        if stat.S_ISLNK(entry.external_attr >> 16):
                            raise InputError("SYMLINK", "Archive symlinks are not permitted.")
                        if entry.is_dir():
                            continue
                        if entry.file_size > MAX_FILE:
                            raise InputError("FILE_LIMIT", "An archive member is too large.", 413)
                        with archive.open(entry) as source:
                            content = source.read(MAX_FILE + 1)
                        add(entry.filename, content, True)
            except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
                raise InputError("CORRUPT_ZIP", "The ZIP could not be read.") from None
        else:
            add(name, blob)
    if not files or not any(x["content"].strip() for x in files):
        raise InputError("EMPTY_UPLOAD", "Provide at least one non-empty supported source file.")
    return files
