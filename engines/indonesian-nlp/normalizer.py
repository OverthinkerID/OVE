from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

_ONES = [
    "nol",
    "satu",
    "dua",
    "tiga",
    "empat",
    "lima",
    "enam",
    "tujuh",
    "delapan",
    "sembilan",
]

_MONTHS_ID = {
    1: "Januari",
    2: "Februari",
    3: "Maret",
    4: "April",
    5: "Mei",
    6: "Juni",
    7: "Juli",
    8: "Agustus",
    9: "September",
    10: "Oktober",
    11: "November",
    12: "Desember",
}

_MONTH_NAMES_RE = (
    r"Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|"
    r"September|Oktober|November|Desember"
)

DEFAULT_ABBREVIATIONS: dict[str, str] = {
    "dll.": "dan lain-lain",
    "dsb.": "dan sebagainya",
    "dst.": "dan seterusnya",
    "tgl.": "tanggal",
    "no.": "nomor",
    "jl.": "jalan",
    "jln.": "jalan",
    "kec.": "kecamatan",
    "kab.": "kabupaten",
    "prov.": "provinsi",
    "prof.": "profesor",
    "drg.": "dokter gigi",
    "yg": "yang",
    "dgn": "dengan",
    "utk": "untuk",
    "tsb.": "tersebut",
    "a.n.": "atas nama",
    "s.d.": "sampai dengan",
}

DEFAULT_ACRONYMS: dict[str, str] = {
    "DC": "de ce",
    "DCEU": "de ce e u",
    "JLA": "je el a",
    "GCPD": "ge ce pe de",
    "STAR": "star",
    "ARGUS": "argus",
    "WIB": "we i be",
    "WITA": "wita",
    "WIT": "we i te",
    "AI": "e ai",
    "API": "e pi ai",
    "PDF": "pe de ef",
    "USB": "u es be",
    "TTS": "te te es",
}

DEFAULT_FOREIGN_TERMS: dict[str, str] = {
    "software": "sofwer",
    "hardware": "hardwer",
    "streaming": "striming",
    "server": "server",
    "download": "daunlod",
    "upload": "aplod",
}

_PROTECTED_ABBR_FOR_SENTENCE_SPLIT = (
    "dr.",
    "drg.",
    "prof.",
    "jl.",
    "jln.",
    "no.",
    "tgl.",
    "kec.",
    "kab.",
    "prov.",
    "dll.",
    "dsb.",
    "dst.",
    "tsb.",
    "a.n.",
    "s.d.",
    "rp.",
)


@dataclass(frozen=True)
class NormalizationResult:
    original_text: str
    normalized_text: str
    paragraphs: list[str] = field(default_factory=list)
    sentences: list[str] = field(default_factory=list)
    applied_rules: list[str] = field(default_factory=list)
    detected_language: str = "id-ID"
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def number_to_indonesian(n: int) -> str:
    if n < 0:
        return f"minus {number_to_indonesian(-n)}"
    if n < 10:
        return _ONES[n]
    if n == 10:
        return "sepuluh"
    if n == 11:
        return "sebelas"
    if n < 20:
        return f"{_ONES[n - 10]} belas"
    if n < 100:
        tens, rem = divmod(n, 10)
        base = f"{_ONES[tens]} puluh"
        return f"{base} {_ONES[rem]}" if rem else base
    if n < 200:
        rem = n - 100
        return f"seratus {number_to_indonesian(rem)}" if rem else "seratus"
    if n < 1000:
        hundreds, rem = divmod(n, 100)
        base = f"{_ONES[hundreds]} ratus"
        return f"{base} {number_to_indonesian(rem)}" if rem else base
    if n < 2000:
        rem = n - 1000
        return f"seribu {number_to_indonesian(rem)}" if rem else "seribu"

    scales = [
        (1_000_000_000_000_000, "kuadriliun"),
        (1_000_000_000_000, "triliun"),
        (1_000_000_000, "miliar"),
        (1_000_000, "juta"),
        (1_000, "ribu"),
    ]
    for divisor, label in scales:
        if n >= divisor:
            major, rem = divmod(n, divisor)
            base = f"{number_to_indonesian(major)} {label}"
            return f"{base} {number_to_indonesian(rem)}" if rem else base
    return str(n)


def digits_to_indonesian(digits: str) -> str:
    return " ".join(_ONES[int(ch)] for ch in digits if ch.isdigit())


def decimal_to_indonesian(int_part: str, frac_part: str) -> str:
    int_words = number_to_indonesian(int(int_part))
    frac_words = digits_to_indonesian(frac_part)
    return f"{int_words} koma {frac_words}"


def _normalize_phone_numbers(text: str, applied: list[str]) -> str:
    phone_re = re.compile(r"(?<!\w)(\+62|08)\d[\d\s\-]{6,14}\d(?!\w)")

    def _repl(match: re.Match[str]) -> str:
        raw = match.group(0)
        applied.append("phone_number_preserved")
        if raw.startswith("+62"):
            rest = re.sub(r"\D", "", raw[3:])
            return f"plus enam dua {digits_to_indonesian(rest)}"
        digits = re.sub(r"\D", "", raw)
        return digits_to_indonesian(digits)

    return phone_re.sub(_repl, text)


def _normalize_id_numbers(text: str, applied: list[str]) -> str:
    labeled_re = re.compile(r"\b(NIK|NIP|NPWP|KTP|NIM)\s+([\d.\-]{6,25})\b")

    def _repl_labeled(match: re.Match[str]) -> str:
        label = match.group(1)
        digits = re.sub(r"\D", "", match.group(2))
        applied.append("id_number_digits")
        return f"{label} {digits_to_indonesian(digits)}"

    text = labeled_re.sub(_repl_labeled, text)

    long_digits_re = re.compile(r"(?<!\d)(\d{10,20})(?!\d)")

    def _repl_long(match: re.Match[str]) -> str:
        applied.append("long_id_digits")
        return digits_to_indonesian(match.group(1))

    return long_digits_re.sub(_repl_long, text)


def _normalize_currency(text: str, applied: list[str]) -> str:
    rp_scale_re = re.compile(
        r"\bRp\.?\s*(\d+(?:[.,]\d+)?)\s*(ribu|juta|miliar|triliun)\b",
        re.IGNORECASE,
    )

    def _repl_scale(match: re.Match[str]) -> str:
        raw_num = match.group(1).replace(",", ".")
        scale = match.group(2).lower()
        applied.append("currency_rp_scale")
        if "." in raw_num:
            whole, frac = raw_num.split(".", 1)
            return f"{decimal_to_indonesian(whole, frac)} {scale} rupiah"
        return f"{number_to_indonesian(int(raw_num))} {scale} rupiah"

    text = rp_scale_re.sub(_repl_scale, text)

    rp_re = re.compile(r"\bRp\.?\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}))?(?:,-)?(?!\d)")

    def _repl_rp(match: re.Match[str]) -> str:
        whole = int(match.group(1).replace(".", ""))
        cents = match.group(2)
        applied.append("currency_rp")
        words = f"{number_to_indonesian(whole)} rupiah"
        if cents and int(cents) > 0:
            words += f" {number_to_indonesian(int(cents))} sen"
        return words

    text = rp_re.sub(_repl_rp, text)

    usd_re = re.compile(r"(?<!\w)\$\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?(?!\d)")

    def _repl_usd(match: re.Match[str]) -> str:
        whole = int(match.group(1).replace(",", ""))
        cents = match.group(2)
        applied.append("currency_usd")
        words = f"{number_to_indonesian(whole)} dolar"
        if cents and int(cents) > 0:
            words += f" {number_to_indonesian(int(cents))} sen"
        return words

    return usd_re.sub(_repl_usd, text)


def _normalize_dates(text: str, applied: list[str]) -> str:
    text_date_re = re.compile(rf"\b(\d{{1,2}})\s+({_MONTH_NAMES_RE})\s+(\d{{4}})\b")

    def _repl_text_date(match: re.Match[str]) -> str:
        day = int(match.group(1))
        month = match.group(2)
        year = int(match.group(3))
        if not (1 <= day <= 31):
            return match.group(0)
        applied.append("date_text")
        return f"{number_to_indonesian(day)} {month} {number_to_indonesian(year)}"

    text = text_date_re.sub(_repl_text_date, text)

    numeric_date_re = re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b")

    def _repl_num_date(match: re.Match[str]) -> str:
        day = int(match.group(1))
        month_num = int(match.group(2))
        year = int(match.group(3))
        month_name = _MONTHS_ID.get(month_num)
        if not month_name or not (1 <= day <= 31):
            return match.group(0)
        applied.append("date_numeric")
        return f"{number_to_indonesian(day)} {month_name} {number_to_indonesian(year)}"

    return numeric_date_re.sub(_repl_num_date, text)


def _normalize_time(text: str, applied: list[str]) -> str:
    time_range_re = re.compile(
        r"\b(?:(pukul|jam)\s+)?(\d{1,2})[:.](\d{2})\s*[-–]\s*(\d{1,2})[:.](\d{2})(?:\s*(WIB|WITA|WIT))?\b",
        re.IGNORECASE,
    )

    def _repl_time_range(match: re.Match[str]) -> str:
        has_prefix = match.group(1) is not None
        has_tz = match.group(6) is not None
        if not has_prefix and not has_tz:
            return match.group(0)
        prefix = (match.group(1) or "pukul").lower()
        h1, m1 = int(match.group(2)), int(match.group(3))
        h2, m2 = int(match.group(4)), int(match.group(5))
        if h1 > 23 or m1 > 59 or h2 > 23 or m2 > 59:
            return match.group(0)
        tz = f" {match.group(6).upper()}" if has_tz else ""
        applied.append("time_range")
        p1 = (
            f"{prefix} {number_to_indonesian(h1)}"
            if m1 == 0
            else f"{prefix} {number_to_indonesian(h1)} lewat {number_to_indonesian(m1)} menit"
        )
        p2 = (
            f"{prefix} {number_to_indonesian(h2)}"
            if m2 == 0
            else f"{prefix} {number_to_indonesian(h2)} lewat {number_to_indonesian(m2)} menit"
        )
        return f"{p1} sampai {p2}{tz}"

    text = time_range_re.sub(_repl_time_range, text)

    time_re = re.compile(
        r"\b(?:(pukul|jam)\s+)?(\d{1,2})[:.](\d{2})(?:\s*(WIB|WITA|WIT))?\b",
        re.IGNORECASE,
    )

    def _repl_time(match: re.Match[str]) -> str:
        has_prefix = match.group(1) is not None
        has_tz = match.group(4) is not None
        if not has_prefix and not has_tz:
            return match.group(0)
        prefix = (match.group(1) or "pukul").lower()
        hour = int(match.group(2))
        minute = int(match.group(3))
        tz = f" {match.group(4).upper()}" if has_tz else ""
        if hour > 23 or minute > 59:
            return match.group(0)
        applied.append("time_tz")
        if minute == 0:
            return f"{prefix} {number_to_indonesian(hour)}{tz}"
        return (
            f"{prefix} {number_to_indonesian(hour)} lewat {number_to_indonesian(minute)} menit{tz}"
        )

    return time_re.sub(_repl_time, text)


def _normalize_numbers_and_decimals(text: str, applied: list[str]) -> str:
    pct_re = re.compile(r"(?<!\d)(\d+)(?:[,.](\d+))?\s*%")

    def _repl_pct(match: re.Match[str]) -> str:
        applied.append("number_percent")
        if match.group(2) is not None:
            return f"{decimal_to_indonesian(match.group(1), match.group(2))} persen"
        return f"{number_to_indonesian(int(match.group(1)))} persen"

    text = pct_re.sub(_repl_pct, text)

    grouped_re = re.compile(r"(?<!\d)(\d{1,3}(?:\.\d{3})+)(?!\d)")

    def _repl_grouped(match: re.Match[str]) -> str:
        val = int(match.group(1).replace(".", ""))
        applied.append("number_grouped")
        return number_to_indonesian(val)

    text = grouped_re.sub(_repl_grouped, text)

    decimal_re = re.compile(r"(?<!\d)(\d+)[,.](\d+)(?!\d)")

    def _repl_decimal(match: re.Match[str]) -> str:
        applied.append("number_decimal")
        return decimal_to_indonesian(match.group(1), match.group(2))

    text = decimal_re.sub(_repl_decimal, text)

    int_re = re.compile(r"(?<!\d)(\d{1,9})(?!\d)")

    def _repl_int(match: re.Match[str]) -> str:
        applied.append("number_integer")
        return number_to_indonesian(int(match.group(1)))

    return int_re.sub(_repl_int, text)


_UNIT_MAP = {
    "km/jam": "kilometer per jam",
    "m/detik": "meter per detik",
    "m²": "meter persegi",
    "m2": "meter persegi",
    "cm²": "sentimeter persegi",
    "km²": "kilometer persegi",
    "kg": "kilogram",
    "gr": "gram",
    "mg": "miligram",
    "km": "kilometer",
    "cm": "sentimeter",
    "mm": "milimeter",
    "ml": "mililiter",
}

_ROMAN_VALUES = {
    "I": 1,
    "V": 5,
    "X": 10,
    "L": 50,
    "C": 100,
    "D": 500,
    "M": 1000,
}


def _roman_to_int(roman: str) -> int | None:
    s = roman.upper()
    if not s or any(ch not in _ROMAN_VALUES for ch in s):
        return None
    total = 0
    prev = 0
    for ch in reversed(s):
        val = _ROMAN_VALUES[ch]
        if val < prev:
            total -= val
        else:
            total += val
        prev = val
    return total if 1 <= total <= 3999 else None


def _normalize_units(text: str, applied: list[str]) -> str:
    temp_re = re.compile(r"(?<!\d)(\d+)(?:[,.](\d+))?\s*°\s*([CF])\b", re.IGNORECASE)

    def _repl_temp(match: re.Match[str]) -> str:
        applied.append("unit_temperature")
        num = (
            decimal_to_indonesian(match.group(1), match.group(2))
            if match.group(2) is not None
            else number_to_indonesian(int(match.group(1)))
        )
        scale = "celsius" if match.group(3).upper() == "C" else "fahrenheit"
        return f"{num} derajat {scale}"

    text = temp_re.sub(_repl_temp, text)

    unit_pattern = "|".join(re.escape(k) for k in sorted(_UNIT_MAP, key=len, reverse=True))
    unit_re = re.compile(rf"(?<!\d)(\d+)(?:[,.](\d+))?\s*({unit_pattern})(?!\w)", re.IGNORECASE)

    def _repl_unit(match: re.Match[str]) -> str:
        applied.append("unit_measurement")
        num = (
            decimal_to_indonesian(match.group(1), match.group(2))
            if match.group(2) is not None
            else number_to_indonesian(int(match.group(1)))
        )
        unit_word = _UNIT_MAP.get(match.group(3).lower(), match.group(3))
        return f"{num} {unit_word}"

    return unit_re.sub(_repl_unit, text)


def _normalize_roman_numerals(text: str, applied: list[str]) -> str:
    roman_re = re.compile(
        r"\b(Bab|Bagian|Abad|Pasal|Kelas|Jilid|Seri|Volume|Tahap)\s+([IVXLCDM]{1,8})\b"
    )

    def _repl_roman(match: re.Match[str]) -> str:
        val = _roman_to_int(match.group(2))
        if val is None:
            return match.group(0)
        applied.append("roman_numeral")
        return f"{match.group(1)} {number_to_indonesian(val)}"

    return roman_re.sub(_repl_roman, text)


def _normalize_ordinals_and_ranges(text: str, applied: list[str]) -> str:
    ord_re = re.compile(r"\bke-(\d{1,4})\b", re.IGNORECASE)

    def _repl_ord(match: re.Match[str]) -> str:
        val = int(match.group(1))
        applied.append("ordinal_number")
        if val == 1:
            return "kesatu"
        return f"ke{number_to_indonesian(val)}"

    text = ord_re.sub(_repl_ord, text)

    dur_re = re.compile(r"(?<!\w)(\d{1,2})j\s*(\d{1,2})m(?!\w)", re.IGNORECASE)

    def _repl_dur(match: re.Match[str]) -> str:
        applied.append("duration_compact")
        hrs = number_to_indonesian(int(match.group(1)))
        mins = number_to_indonesian(int(match.group(2)))
        return f"{hrs} jam {mins} menit"

    text = dur_re.sub(_repl_dur, text)

    range_re = re.compile(r"(?<!\d)(\d{1,6})\s*-\s*(\d{1,6})(?!\d)")

    def _repl_range(match: re.Match[str]) -> str:
        applied.append("numeric_range")
        start = number_to_indonesian(int(match.group(1)))
        end = number_to_indonesian(int(match.group(2)))
        return f"{start} sampai {end}"

    return range_re.sub(_repl_range, text)


def _normalize_fractions_and_math(text: str, applied: list[str]) -> str:
    frac_re = re.compile(r"(?<!\d)(\d{1,4})\s*/\s*(\d{1,4})(?!\d)")

    def _repl_frac(match: re.Match[str]) -> str:
        num = int(match.group(1))
        den = int(match.group(2))
        if den == 0:
            return match.group(0)
        applied.append("fraction_number")
        return f"{number_to_indonesian(num)} per {number_to_indonesian(den)}"

    text = frac_re.sub(_repl_frac, text)

    math_re = re.compile(r"(?<=\d)\s*([+=×÷])\s*(?=\d)")

    def _repl_math(match: re.Match[str]) -> str:
        applied.append("math_operator")
        op = match.group(1)
        if op == "+":
            return " tambah "
        if op == "=":
            return " sama dengan "
        if op == "×":
            return " kali "
        return " bagi "

    return math_re.sub(_repl_math, text)


def _apply_dictionaries(
    text: str,
    custom_rules: list[dict[str, str]] | None,
    applied: list[str],
) -> str:
    if custom_rules:
        for rule in custom_rules:
            pattern = rule.get("pattern", "")
            replacement = rule.get("replacement", "")
            if not pattern:
                continue
            rule_type = rule.get("rule_type", "custom")
            flags = 0 if rule_type == "acronym" else re.IGNORECASE
            regex = re.compile(rf"(?<!\w){re.escape(pattern)}(?!\w)", flags)
            if regex.search(text):
                text = regex.sub(replacement, text)
                applied.append(f"custom:{pattern}")

    if re.search(r"(?<!\w)Dr\.", text):
        text = re.sub(r"(?<!\w)Dr\.(?!\w)", "Doktor", text)
        applied.append("abbr:Dr.")
    if re.search(r"(?<!\w)dr\.", text):
        text = re.sub(r"(?<!\w)dr\.(?!\w)", "dokter", text)
        applied.append("abbr:dr.")

    for abbr, expansion in DEFAULT_ABBREVIATIONS.items():
        regex = re.compile(rf"(?<!\w){re.escape(abbr)}(?!\w)", re.IGNORECASE)
        if regex.search(text):
            text = regex.sub(expansion, text)
            applied.append(f"abbr:{abbr}")

    for acr, expansion in DEFAULT_ACRONYMS.items():
        regex = re.compile(rf"\b{re.escape(acr)}\b")
        if regex.search(text):
            text = regex.sub(expansion, text)
            applied.append(f"acronym:{acr}")

    for term, phonetic in DEFAULT_FOREIGN_TERMS.items():
        regex = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
        if regex.search(text):
            text = regex.sub(phonetic, text)
            applied.append(f"foreign:{term}")

    return text


def segment_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n+", text.strip()) if p.strip()]


def segment_sentences(text: str) -> list[str]:
    protected = text
    placeholders: dict[str, str] = {}
    for idx, abbr in enumerate(_PROTECTED_ABBR_FOR_SENTENCE_SPLIT):
        regex = re.compile(rf"(?<!\w){re.escape(abbr)}", re.IGNORECASE)

        def _store(match: re.Match[str], _idx: int = idx) -> str:
            token = f"__ABBR_{_idx}_{len(placeholders)}__"
            placeholders[token] = match.group(0)
            return token

        protected = regex.sub(_store, protected)

    protected = re.sub(r"(\d)\.(\d)", r"\1__DOT__\2", protected)

    raw_sentences = re.split(r"(?<=[.!?])\s+", protected.strip())
    sentences: list[str] = []
    for sent in raw_sentences:
        restored = sent.replace("__DOT__", ".")
        for token, orig in placeholders.items():
            restored = restored.replace(token, orig)
        restored = restored.strip()
        if restored:
            sentences.append(restored)
    return sentences


def validate_indonesian_text(text: str) -> tuple[str, list[str]]:
    warnings: list[str] = []
    stripped = text.strip()
    if not stripped:
        return "unknown", ["Input text is empty."]
    if re.search(r"[#@{}[\]|\\]", text):
        warnings.append("Text contains special symbols (#, @, {}, []) that may affect speech.")
    if len(stripped) > 350:
        warnings.append(
            "Teks melebihi 350 karakter; disarankan dibagi ke beberapa segmen "
            "agar prosodi tetap stabil."
        )
    return "id-ID", warnings


def _normalize_emails(text: str, applied: list[str]) -> str:
    email_re = re.compile(r"\b([A-Za-z0-9._%+-]+)@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)\b")

    def _repl_email(match: re.Match[str]) -> str:
        applied.append("email_address")
        user = match.group(1).replace(".", " dot ")
        domain = match.group(2).replace(".", " dot ")
        return f"{user} at {domain}"

    return email_re.sub(_repl_email, text)


def normalize_indonesian_text(
    text: str,
    custom_rules: list[dict[str, str]] | None = None,
) -> NormalizationResult:
    original = text.strip()
    if not original:
        return NormalizationResult(
            original_text=text,
            normalized_text="",
            warnings=["Input text is empty."],
        )

    detected_lang, warnings = validate_indonesian_text(original)
    paragraphs = segment_paragraphs(original)
    sentences = segment_sentences(original)
    applied: list[str] = []

    working = original.replace("—", ", ").replace("–", ", ")
    if re.search(r"\[(?:jedah|pause)\s*=\s*\d+\s*ms\]", working, re.IGNORECASE):
        working = re.sub(
            r"\s*\[(?:jedah|pause)\s*=\s*\d+\s*ms\]\s*", ", ", working, flags=re.IGNORECASE
        )
        applied.append("inline_pause")
    working = re.sub(r"[ \t]+", " ", working)

    working = _normalize_emails(working, applied)
    working = _normalize_phone_numbers(working, applied)
    working = _normalize_id_numbers(working, applied)
    working = _normalize_currency(working, applied)
    working = _normalize_dates(working, applied)
    working = _normalize_time(working, applied)
    working = _normalize_units(working, applied)
    working = _normalize_roman_numerals(working, applied)
    working = _normalize_ordinals_and_ranges(working, applied)
    working = _normalize_fractions_and_math(working, applied)
    working = _normalize_numbers_and_decimals(working, applied)
    working = _apply_dictionaries(working, custom_rules, applied)

    working = re.sub(r"\s+([.,!?;:])", r"\1", working)
    working = re.sub(r"[ \t]+", " ", working).strip()

    return NormalizationResult(
        original_text=original,
        normalized_text=working,
        paragraphs=paragraphs,
        sentences=sentences,
        applied_rules=list(dict.fromkeys(applied)),
        detected_language=detected_lang,
        warnings=warnings,
    )
