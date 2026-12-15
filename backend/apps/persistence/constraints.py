"""Expresiones para restricciones `CHECK` portables (RNF-47, ADR-029)."""

from django.db import models


class CharsetLength(models.Func):
    """El texto tiene entre `min_length` y `max_length` caracteres de la clase `chars`.

    Equivale a `^[chars]{min,max}$`. Cloudflare D1 no tiene `REGEXP`, así que en SQLite
    se expresa con `LENGTH` y `NOT GLOB`.
    """

    arity = 1
    output_field = models.BooleanField()

    def __init__(self, expression, *, chars, min_length, max_length=None, **extra):
        self.chars = chars
        self.min_length = min_length
        self.max_length = min_length if max_length is None else max_length
        super().__init__(expression, **extra)

    def as_postgresql(self, compiler, connection):
        column, params = compiler.compile(self.source_expressions[0])
        pattern = f"^[{self.chars}]{{{self.min_length},{self.max_length}}}$"
        return f"{column}::text ~ %s", (*params, pattern)

    def as_sqlite(self, compiler, connection):
        column, params = compiler.compile(self.source_expressions[0])
        sql = f"(LENGTH({column}) BETWEEN %s AND %s AND {column} NOT GLOB %s)"
        return sql, (
            *params,
            self.min_length,
            self.max_length,
            *params,
            f"*[^{self.chars}]*",
        )
