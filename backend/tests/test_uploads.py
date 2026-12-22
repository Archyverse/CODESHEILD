import io
import stat
import zipfile

import pytest

from app import uploads
from app.uploads import InputError, validate_files


def zip_bytes(name, content=b"eval(input())", symlink=False):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        info = zipfile.ZipInfo(name)
        if symlink:
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, content)
    return stream.getvalue()


@pytest.mark.parametrize("path", ["../x.py", "/tmp/x.py", "C:\\x.py", "a/../../x.py", "..\\x.py"])
def test_zip_slip(path):
    with pytest.raises(InputError, match="unsafe path"):
        validate_files([("p.zip", zip_bytes(path))])


def test_symlink():
    with pytest.raises(InputError) as error:
        validate_files([("p.zip", zip_bytes("x.py", symlink=True))])
    assert error.value.code == "SYMLINK"


@pytest.mark.parametrize(
    "name,body,code",
    [
        ("x.exe", b"abc", "UNSUPPORTED_FILE_TYPE"),
        ("x.py", b"\x00", "BINARY_FILE"),
        ("x.py", b"\xff", "BINARY_FILE"),
        ("p.zip", b"not zip", "CORRUPT_ZIP"),
        ("x.py", b" ", "EMPTY_UPLOAD"),
    ],
)
def test_invalid_content(name, body, code):
    with pytest.raises(InputError) as error:
        validate_files([(name, body)])
    assert error.value.code == code


def test_limits(monkeypatch):
    monkeypatch.setattr(uploads, "MAX_FILE", 5)
    with pytest.raises(InputError) as error:
        validate_files([("x.py", b"012345")])
    assert error.value.code == "FILE_LIMIT"


def test_safe_zip_and_duplicate():
    assert validate_files([("p.zip", zip_bytes("src/x.py"))])[0]["relative_path"] == "src/x.py"
    with pytest.raises(InputError) as error:
        validate_files([("x.py", b"print(1)"), ("x.py", b"print(2)")])
    assert error.value.code == "DUPLICATE_PATH"


def test_ignored_directory():
    with pytest.raises(InputError) as error:
        validate_files([("p.zip", zip_bytes("node_modules/x.js"))])
    assert error.value.code == "EMPTY_UPLOAD"
