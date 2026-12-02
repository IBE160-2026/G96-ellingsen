"""Domenefeil."""

from prognos.domene.typer import Feil


class DomeneFeil(Exception):
    """Felles base for feil fra domenekjernen."""


class FilAvvist(DomeneFeil):
    """Fila avvises. `feil` har alle feilene i rekkefølgen fra AD-15."""

    def __init__(self, feil: tuple[Feil, ...]) -> None:
        super().__init__("; ".join(f.melding for f in feil))
        self.feil = feil
