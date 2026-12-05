from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class NLPConfig:
    language: str = "id-ID"
    max_recommended_segment_chars: int = 350
    enable_email_normalization: bool = True
    enable_version_normalization: bool = True
    enable_unit_normalization: bool = True
    enable_roman_normalization: bool = True
    custom_rules: list[dict[str, str]] = field(default_factory=list)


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
    "drs.": "dokterandus",
    "ir.": "insinyur",
    "yth.": "yang terhormat",
    "hal.": "halaman",
    "yg": "yang",
    "dgn": "dengan",
    "utk": "untuk",
    "tsb.": "tersebut",
    "a.n.": "atas nama",
    "s.d.": "sampai dengan",
    "bpk.": "bapak",
    "pkl.": "pukul",
}

DEFAULT_TITLES: dict[str, str] = {
    "Dr.": "Doktor",
    "dr.": "dokter",
    "H.": "Haji",
    "Hj.": "Hajjah",
    "KH.": "Kiai Haji",
    "S.H.": "Sarjana Hukum",
    "S.Kom.": "Sarjana Komputer",
    "M.Kom.": "Magister Komputer",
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
    "KPK": "ka pe ka",
    "BMKG": "be em ka ge",
    "TVRI": "te ve er i",
    "BPS": "be pe es",
    "OVE": "o ve e",
    "NASA": "na sa",
}

DEFAULT_FOREIGN_TERMS: dict[str, str] = {
    "software": "sofwer",
    "hardware": "hardwer",
    "streaming": "striming",
    "server": "server",
    "download": "daunlod",
    "upload": "aplod",
}

PROTECTED_ABBR_FOR_SENTENCE_SPLIT: tuple[str, ...] = (
    "dr.",
    "drg.",
    "drs.",
    "prof.",
    "ir.",
    "yth.",
    "hal.",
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
    "bpk.",
    "pkl.",
)
