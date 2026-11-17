import hashlib
from io import BytesIO

import pytest

from pipeline import source


def test_read_rows_preserves_text_and_nulls(tmp_path):
    path = tmp_path / "quoted.csv"
    path.write_bytes('001\t\t  a "quote"  \n002\t雪\t\n'.encode("utf-8"))

    assert source.read_rows(path, 3) == [
        ("001", None, '  a "quote"  '),
        ("002", "雪", None),
    ]


@pytest.mark.parametrize("content", [b"one\ttwo\n", b"one\ttwo\tthree\tfour\n"])
def test_read_rows_rejects_wrong_field_count(tmp_path, content):
    path = tmp_path / "wrong.csv"
    path.write_bytes(content)

    with pytest.raises(ValueError, match=r"wrong.csv:1: expected 3 fields, got [24]"):
        source.read_rows(path, 3)


def test_matching_checksum(tmp_path):
    content = b'01\t"quoted"\t\n'
    path = tmp_path / "matching.csv"
    path.write_bytes(content)

    assert source.verify_checksum(path, hashlib.sha256(content).hexdigest()) is None


def test_mismatching_checksum(tmp_path):
    path = tmp_path / "mismatch.csv"
    path.write_bytes(b"changed\n")

    with pytest.raises(ValueError, match=r"SHA-256 mismatch.*expected.*got"):
        source.verify_checksum(path, hashlib.sha256(b"original\n").hexdigest())


def test_download_missing_file_and_verify_cached_file(tmp_path, monkeypatch):
    content = b"001\tvalue\n"
    monkeypatch.setitem(source.FILES, "Tiny", (hashlib.sha256(content).hexdigest(), ["ID", "Name"]))
    requests = []

    def download(url, timeout):
        requests.append((url, timeout))
        return BytesIO(content)

    monkeypatch.setattr(source, "urlopen", download)
    directory = tmp_path / "raw"
    path = source.download_file("Tiny", directory)
    assert path.read_bytes() == content
    assert source.download_file("Tiny", directory) == path
    assert requests == [(f"{source.BASE_URL}/Tiny.csv", 60)]

    path.write_bytes(b"corrupted\n")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        source.download_file("Tiny", directory)
    assert len(requests) == 1
