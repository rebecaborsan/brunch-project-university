import logging


class NivelExact(logging.Filter):
    def __init__(self, nivel):
        super().__init__()
        self.nivel = getattr(logging, nivel)

    def filter(self, record):
        return record.levelno == self.nivel
