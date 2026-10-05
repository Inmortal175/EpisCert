"""Excepciones de dominio (puras, sin dependencias de framework)."""


class DomainError(Exception):
    """Error de regla de negocio con código estable.

    El `code` es un identificador en inglés, estable y apto para lógica
    condicional en clientes y tests. Nunca expone stack traces.
    """

    def __init__(self, code: str, message: str | None = None) -> None:
        self.code = code
        self.message = message or code
        super().__init__(self.message)

    def __str__(self) -> str:
        return self.message
