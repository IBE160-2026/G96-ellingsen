"""Story 3.3: historikklengde og grensene i AD-6 (F5, FR-5, FR-16)."""

import pytest

from prognos.domene.nivaa import historikklengde, klassifiser, kort_historikk


def test_lengde_2024_11_til_2026_10_er_24() -> None:
    assert historikklengde("2024-11", "2026-10") == 24


def test_en_maaned_har_lengde_1_og_nivaa_ingen() -> None:
    assert historikklengde("2026-10", "2026-10") == 1
    assert klassifiser(1) == ("ingen", None, "ingen")


@pytest.mark.parametrize(
    ("lengde", "forventet"),
    [
        (11, ("ingen", None, "ingen")),
        (12, ("sesongnaiv", "sesongnaiv", "ingen")),
        (17, ("sesongnaiv", "sesongnaiv", "ingen")),
        (18, ("sesongnaiv", "sesongnaiv", "sesongnaiv")),
        (23, ("sesongnaiv", "sesongnaiv", "sesongnaiv")),
        (24, ("ets", "ets", "sesongnaiv")),
        (29, ("ets", "ets", "sesongnaiv")),
        (30, ("ets", "ets", "begge")),
    ],
)
def test_grensene(lengde: int, forventet: tuple[str, str | None, str]) -> None:
    assert klassifiser(lengde) == forventet


def test_kort_historikk() -> None:
    assert [kort_historikk(n) for n in ("ingen", "sesongnaiv", "ets")] == [True, True, False]
