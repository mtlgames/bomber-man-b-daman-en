"""The build starts from the supported dump and gives a ROM with a valid HiROM header and checksum."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

import build  # noqa: E402

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="needs the ROM dump in rom/")


@pytest.fixture(scope="module")
def image(tmp_path_factory):
    return build.build(tmp_path_factory.mktemp("build") / "out.sfc").read_bytes()


def test_header(image):
    assert image[0xFFC0:0xFFD5] == b"BOMBERMAN B-DAMAN    "
    assert image[0xFFD5] == 0x31  # HiROM, FastROM


def test_checksum(image):
    complement, checksum = (int.from_bytes(image[o:o + 2], "little") for o in (0xFFDC, 0xFFDE))
    assert checksum ^ complement == 0xFFFF
    assert sum(image) & 0xFFFF == checksum
