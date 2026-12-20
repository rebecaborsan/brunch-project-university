from calendar import monthrange
from datetime import time


class Programare:
    def __init__(self, interval):
        if interval < 1:
            raise ValueError("Intervalul trebuie să fie pozitiv.")
        self.interval = interval
        self.unitate = "minute"
        self.ora = time.min
        self.zi = None

    @property
    def minute(self):
        return self

    @property
    def zilnic(self):
        self.unitate = "zilnic"
        return self

    @property
    def ultima_zi(self):
        self.unitate = "lunar"
        self.zi = 0
        return self

    @property
    def penultima_zi(self):
        self.unitate = "lunar"
        self.zi = 1
        return self

    def saptamanal(self, zi):
        self.unitate = "saptamanal"
        self.zi = zi
        return self

    def la(self, ora):
        self.ora = time.fromisoformat(ora)
        return self

    def fereastra(self, acum):
        if self.unitate == "minute":
            return str(int(acum.timestamp() // (self.interval * 60)))
        if acum.time() < self.ora:
            return None
        if self.unitate == "saptamanal" and acum.weekday() != self.zi:
            return None
        if self.unitate == "lunar":
            luna = acum.year * 12 + acum.month - 1
            ultima = monthrange(acum.year, acum.month)[1]
            if luna % self.interval != 0 or acum.day != ultima - self.zi:
                return None
        return acum.date().isoformat()


def every(interval=1):
    return Programare(interval)
