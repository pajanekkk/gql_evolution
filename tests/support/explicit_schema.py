from __future__ import annotations

import strawberry

from src.GraphTypeDefinitions.Domain_Events import Mutation_Domain_Events, Query_Domain_Events
from src.GraphTypeDefinitions.mutation import Mutation
from src.GraphTypeDefinitions.query import Query
from src.GraphTypeDefinitions.SessionCommitExtension import SessionCommitExtension
from src.GraphTypeDefinitions.schema_factory import create_schema
from tests.support.fake_permissions_extension import FakeRolePermissionSchemaExtension
from tests.support.fake_whoami_extension import FakeWhoAmIExtension


# Produkcni koren Events nema (ve federaci je poskytuje subgraf office),
# testy si je pridavaji, aby domena Events zustala otestovana.
@strawberry.type(name="Query", description="Root query (tests)")
class QueryWithEvents(Query_Domain_Events, Query):
    pass


@strawberry.type(name="Mutation", description="Root mutation (tests)")
class MutationWithEvents(Mutation_Domain_Events, Mutation):
    pass


def create_explicit_test_schema():
    """Create schema for explicit GraphQL tests.

    The schema keeps the real Query/Mutation definitions and real
    SessionCommitExtension, but replaces external WhoAmI and permissions loading
    with local fakes.
    """

    return create_schema(
        extensions=[
            SessionCommitExtension,
            FakeWhoAmIExtension,
            FakeRolePermissionSchemaExtension,
        ],
        include_cache_extensions=True,
        query=QueryWithEvents,
        mutation=MutationWithEvents,
    )


explicit_test_schema = create_explicit_test_schema()
