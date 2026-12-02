"""Profil form per kategori perangkat (kriteria, judul, nomor dokumen)."""
import config


def get_profile(kategori: str | None) -> dict:
    return config.FORM_PROFILES.get(kategori or "", config.DEFAULT_PROFILE)


def get_kriteria(kategori: str | None) -> list[tuple[str, str]]:
    return get_profile(kategori)["kriteria"]
