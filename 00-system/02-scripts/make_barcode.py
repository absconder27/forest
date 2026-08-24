"""EAN-13 바코드 SVG/PNG 생성기.

사용법:
    python3 make_barcode.py 8801234567890 "1구 쇼핑백"
    python3 make_barcode.py 880123456789        # 12자리 입력 시 체크디지트 자동 계산
    python3 make_barcode.py --png 8801234567890 "선물세트 4박스"

출력: 04-outputs/barcodes/<이름>(<번호>).svg
"""

import sys
from pathlib import Path

from barcode import EAN13
from barcode.writer import ImageWriter, SVGWriter

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "04-outputs" / "barcodes"

WRITER_OPTIONS = {
    "module_width": 0.33,   # 바 1개 폭(mm) — 인쇄 시 0.264~0.66 범위 권장
    "module_height": 22.0,  # 바 높이(mm)
    "font_size": 10,
    "text_distance": 3.0,
    "quiet_zone": 6.5,      # 좌우 여백(mm) — 스캐너 인식에 필수
}


def check_digit(code12: str) -> str:
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(code12))
    return str((10 - total % 10) % 10)


def make_barcode(number: str, name: str = "barcode", png: bool = False) -> Path:
    number = "".join(c for c in number if c.isdigit())

    if len(number) == 12:
        number += check_digit(number)
        print(f"체크디지트 자동 추가 → {number}")
    elif len(number) == 13:
        if number[-1] != check_digit(number[:12]):
            raise ValueError(
                f"체크디지트 불일치: 입력 {number[-1]}, 정답 {check_digit(number[:12])}"
            )
    else:
        raise ValueError(f"EAN-13은 12 또는 13자리여야 합니다 (입력: {len(number)}자리)")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    writer = ImageWriter() if png else SVGWriter()
    stem = OUTPUT_DIR / f"{name}({number})"
    saved = EAN13(number, writer=writer).save(str(stem), WRITER_OPTIONS)
    return Path(saved)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--png"]
    if not args:
        print(__doc__)
        sys.exit(1)

    path = make_barcode(
        number=args[0],
        name=args[1] if len(args) > 1 else "barcode",
        png="--png" in sys.argv,
    )
    print(f"생성 완료: {path}")
