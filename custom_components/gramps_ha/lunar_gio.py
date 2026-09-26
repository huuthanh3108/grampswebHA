"""Nhận diện & tính ngày giỗ Âm lịch từ dữ liệu Gramps Web.

Quy tắc nghiệp vụ (theo yêu cầu người dùng):
  1. Nếu Gramps có sẵn ngày giỗ âm lịch (sự kiện "Ngày giỗ (Âm lịch)", mô tả
     kiểu "Giỗ ngày 09/05 (Âm lịch)", ghi chú "Ngày giỗ: 09/05 AL", hoặc mô tả
     sự kiện Death có "09/05 ÂL") → DÙNG TRỰC TIẾP con số đó, KHÔNG trừ.
  2. Nếu chỉ có ngày mất DƯƠNG lịch → đổi sang âm lịch để lấy ngày mất âm lịch,
     rồi TRỪ 1 NGÀY để ra ngày giỗ (áp dụng cho mọi người).
"""
from __future__ import annotations

import logging
import re
from datetime import date

from .lunar import next_lunar_occurrence, previous_lunar_day, solar_to_lunar

_LOGGER = logging.getLogger(__name__)

# Có ký hiệu âm lịch rõ ràng: "09/05 AL", "09/05 ÂL", "09/05 âm lịch"
_RE_LUNAR_MARKED = re.compile(
    r"(\d{1,2})\s*[/\-.]\s*(\d{1,2})\s*[(\[]?\s*"
    r"(?:[aA][lL]\b|[âÂ][mM]\s*[lL][iI][cC][hH]|[aA][mM]\s*[lL][iI][cC][hH]"
    r"|[âÂ][mM]\b|[âÂ][lL]\b)"
)
# "giỗ ngày 09/05", "ngày giỗ: 09/05", "cúng ngày 09/05"
_RE_GIO_TEXT = re.compile(
    r"(?:giỗ|kỵ|ngày\s+mất)\D{0,15}?(\d{1,2})\s*[/\-.]\s*(\d{1,2})",
    re.IGNORECASE,
)
# Dự phòng: lấy cặp số đầu tiên có dạng dd/mm
_RE_LOOSE = re.compile(r"(\d{1,2})\s*[/\-.]\s*(\d{1,2})")

# Từ khoá chỉ ngày giỗ (KHÔNG dùng "al"/"ky" dạng chuỗi con để tránh
# khớp nhầm, ví dụ "Burial" có chứa "al").
_RE_GIO_WORD = re.compile(r"\b(giỗ|kỵ|gio|ky)\b", re.IGNORECASE)


def _text_of(value) -> str:
    """Gramps Web trả về chuỗi dạng str hoặc dict {'string': ...}."""
    if value is None:
        return ""
    if isinstance(value, dict):
        return str(value.get("string") or value.get("text") or "")
    return str(value)


def parse_lunar_day_month(text: str, allow_loose: bool = False) -> tuple[int, int] | None:
    """Trích (ngày, tháng) âm lịch từ một đoạn text.

    allow_loose=False: chỉ chấp nhận khi có ký hiệu âm lịch rõ ràng (AL/ÂL/âm lịch).
    allow_loose=True : cho phép dạng "giỗ ngày dd/mm" hoặc cặp số dd/mm đầu tiên.
    """
    if not text:
        return None

    patterns = [_RE_LUNAR_MARKED]
    if allow_loose:
        patterns += [_RE_GIO_TEXT, _RE_LOOSE]

    for pattern in patterns:
        for match in pattern.finditer(text):
            day, month = int(match.group(1)), int(match.group(2))
            if 1 <= day <= 30 and 1 <= month <= 12:
                return day, month
    return None


def _has_gio_marker(*texts: str) -> bool:
    """Có từ khoá chỉ ngày giỗ hay không (khớp theo ranh giới từ)."""
    return any(_RE_GIO_WORD.search(t) for t in texts if t)


class LunarGioResolver:
    """Tìm ngày giỗ âm lịch cho một người, có cache theo handle."""

    def __init__(self, api) -> None:
        self._api = api
        self._cache: dict[str, tuple[int, int, str] | None] = {}

    # ------------------------------------------------------------------
    # Nguồn 1: dữ liệu có sẵn trong Gramps
    # ------------------------------------------------------------------
    def find_explicit(self, person: dict) -> tuple[int, int, str] | None:
        """Tìm ngày giỗ âm lịch ghi sẵn trong Gramps.

        Trả về (ngày, tháng, nguồn) hoặc None.
        """
        handle = person.get("handle") or ""
        if handle in self._cache:
            return self._cache[handle]

        found = self._scan_events(person) or self._scan_notes(person)
        self._cache[handle] = found
        if found:
            _LOGGER.info(
                "Ngày giỗ âm lịch có sẵn cho %s: %02d/%02d (nguồn: %s)",
                self._api._get_person_name(person),
                found[0],
                found[1],
                found[2],
            )
        return found

    def _scan_events(self, person: dict) -> tuple[int, int, str] | None:
        for event_ref in person.get("event_ref_list") or []:
            ref_handle = (
                event_ref.get("ref")
                or event_ref.get("handle")
                or event_ref.get("hlink")
            )
            if not ref_handle:
                continue
            event = self._api._get_event(ref_handle)
            if not event:
                continue

            type_text = _text_of(event.get("type"))
            description = _text_of(event.get("description"))

            # Ưu tiên mô tả có ký hiệu âm lịch rõ ràng
            parsed = parse_lunar_day_month(description)
            if parsed is None and _has_gio_marker(type_text, description):
                parsed = parse_lunar_day_month(description, allow_loose=True)
            if parsed is None:
                continue

            _LOGGER.debug(
                "Sự kiện giỗ âm lịch: type=%r description=%r dateval=%r handle=%s",
                type_text,
                description,
                (event.get("date") or {}).get("dateval")
                if isinstance(event.get("date"), dict)
                else event.get("date"),
                ref_handle,
            )
            return parsed[0], parsed[1], f"sự kiện '{type_text or 'không tên'}'"
        return None

    def _scan_notes(self, person: dict) -> tuple[int, int, str] | None:
        for note_ref in person.get("note_list") or []:
            note_handle = (
                note_ref.get("ref")
                if isinstance(note_ref, dict)
                else note_ref
            )
            if not note_handle:
                continue
            try:
                note = self._api._get(f"notes/{note_handle}")
            except Exception as err:  # pragma: no cover - phụ thuộc API
                _LOGGER.debug("Không đọc được note %s: %s", note_handle, err)
                continue
            if not note:
                continue
            text = _text_of(note.get("text"))

            parsed = parse_lunar_day_month(text)
            if parsed is None and _has_gio_marker(text):
                parsed = parse_lunar_day_month(text, allow_loose=True)
            if parsed:
                return parsed[0], parsed[1], "ghi chú"
        return None

    # ------------------------------------------------------------------
    # Nguồn 2: suy ra từ ngày mất dương lịch
    # ------------------------------------------------------------------
    @staticmethod
    def derive_from_solar_death(death_date: date) -> tuple[int, int, str]:
        """Ngày mất dương lịch → (ngày giỗ âm lịch) = ngày mất âm lịch − 1 ngày."""
        lunar_day, lunar_month, lunar_year, _leap = solar_to_lunar(
            death_date.day, death_date.month, death_date.year
        )
        gio_day, gio_month = previous_lunar_day(lunar_day, lunar_month, lunar_year)
        return gio_day, gio_month, "suy ra từ ngày mất dương lịch"

    # ------------------------------------------------------------------
    # Kết quả cuối
    # ------------------------------------------------------------------
    def resolve(self, person: dict, death_date: date | None):
        """Trả về (ngày giỗ, tháng giỗ, nguồn, ngày mất âm lịch dạng chuỗi)."""
        explicit = self.find_explicit(person)
        if explicit:
            return explicit[0], explicit[1], explicit[2], None

        if death_date:
            gio_day, gio_month, source = self.derive_from_solar_death(death_date)
            ld, lm, _ly, _lp = solar_to_lunar(
                death_date.day, death_date.month, death_date.year
            )
            return gio_day, gio_month, source, f"{ld:02d}/{lm:02d}"

        return None

    @staticmethod
    def next_occurrence(gio_day: int, gio_month: int, today: date | None = None):
        return next_lunar_occurrence(gio_day, gio_month, today)
