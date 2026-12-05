"""Nullgrense og heltallsavrunding (AD-5). Eneste avrunding av P-verdier."""

import numpy as np
import numpy.typing as npt

from prognos.domene.feil import KjoringFeil


def rund_ikke_negativ(x: npt.ArrayLike) -> npt.NDArray[np.int64]:
    """Sett verdiene til minst 0 og rund halvt opp til heltall (`int64`).

    NaN eller inf gir `KjoringFeil` i stedet for et meningsløst heltall
    (presisering av AD-5, beslutningsloggen 2026-12-05). Formelen for endelige
    verdier er uendret.
    """
    verdier = np.asarray(x, dtype=np.float64)
    if not np.isfinite(verdier).all():
        raise KjoringFeil("rund_ikke_negativ: NaN eller inf i verdiene")
    return np.floor(np.maximum(verdier, 0) + 0.5).astype(np.int64)
