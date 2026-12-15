"""Backend de Django para D1, sobre el de SQLite (ADR-029).

`transaction.atomic()` se usa igual: las escrituras viajan juntas al confirmar. El esquema
no se migra con este motor; se genera con el de SQLite y se carga en D1.
"""
from django.db.backends.sqlite3 import base, features, operations

from .connection import D1Connection
from .sql import MAX_PARAMETERS, literal
from .transport import HttpTransport, SqliteTransport

# Tablas de librerías: se escriben al momento, aun dentro de una transacción. Usan IDs
# autonuméricos y ninguna regla de negocio depende de que se deshagan.
LIBRARY_TABLES = frozenset(
    {
        "auth_user",
        "axes_accessattempt",
        "axes_accessfailurelog",
        "axes_accesslog",
        "django_cache",
        "django_session",
        "token_blacklist_blacklistedtoken",
        "token_blacklist_outstandingtoken",
    }
)


class DatabaseFeatures(features.DatabaseFeatures):
    max_query_params = MAX_PARAMETERS
    can_return_columns_from_insert = False
    can_return_rows_from_bulk_insert = False


class DatabaseOperations(operations.DatabaseOperations):
    def last_executed_query(self, cursor, sql, params):
        # El de SQLite consulta la base para entrecomillar: aquí sería otra llamada a D1.
        if not params:
            return sql
        return sql % tuple(literal(value) for value in params)


class DatabaseWrapper(base.DatabaseWrapper):
    display_name = "Cloudflare D1"
    features_class = DatabaseFeatures
    ops_class = DatabaseOperations

    def get_connection_params(self):
        return {}

    def get_new_connection(self, conn_params):
        options = self.settings_dict["OPTIONS"]
        if options.get("gateway_url"):
            transport = HttpTransport(options["gateway_url"])
        else:
            transport = SqliteTransport(str(self.settings_dict["NAME"]))
        return D1Connection(
            transport,
            immediate_tables=LIBRARY_TABLES | frozenset(options.get("immediate_tables", ())),
            lease_ttl=options.get("lease_ttl", 60),
            lease_wait=options.get("lease_wait", 10),
        )

    def init_connection_state(self):
        """Nada que preparar: D1 no admite PRAGMA de sesión."""

    def create_cursor(self, name=None):
        return self.connection.cursor()

    def close(self):
        base.BaseDatabaseWrapper.close(self)

    def _set_autocommit(self, autocommit):
        self.connection.in_transaction = not autocommit

    def _start_transaction_under_autocommit(self):
        self.connection.in_transaction = True

    def _savepoint(self, sid):
        self.connection.savepoint(sid)

    def _savepoint_commit(self, sid):
        self.connection.savepoint_commit(sid)

    def _savepoint_rollback(self, sid):
        self.connection.savepoint_rollback(sid)

    supports_leases = True
    defers_writes = True

    def acquire_lease(self, key: str) -> None:
        self.ensure_connection()
        with self.wrap_database_errors:
            self.connection.acquire(key)
