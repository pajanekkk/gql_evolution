"""
GraphQL testy domény Personalities2 přes skutečné schéma.

Používají falešné WhoAmI a oprávnění z tests/support a vlastní SQLite
v paměti, takže nepotřebují Docker a nezapisují do sdílené databáze.
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from graphql import parse

from src.GraphTypeDefinitions.GraphQLContext import GraphQLContext
from tests.services.test_personalities2_services import session_maker  # noqa: F401 (fixture)
from tests.support.explicit_fixtures import explicit_permission_response, explicit_user

CATALOG_GROUP = "558077c0-64b1-4015-8f44-8e8618c14a2b"

CONTACT_FIELDS = "id lastchange userId contactTypeId value preferred rbacobjectId"
ERROR_FIELDS = "msg code"


@pytest_asyncio.fixture
async def gql(ExplicitSchema, RolePermissionSchemaExtensionOverride, session_maker):
    async def execute(query: str, variables: dict | None = None, role: str = "administrátor") -> dict:
        RolePermissionSchemaExtensionOverride.set_response(explicit_permission_response(role))
        context = GraphQLContext(session_maker_factory=lambda: session_maker)
        context["user"] = explicit_user()
        result = await ExplicitSchema.execute(query, variable_values=variables or {}, context_value=context)
        assert result.errors is None, result.errors
        return result.data

    return execute


async def insert_root_type(gql, prefix: str = "contactType", name: str = "Kořen") -> dict:
    model = prefix[0].upper() + prefix[1:]
    data = await gql(
        f"""mutation($t: {model}RootInsertGQLModel!) {{
          result: {prefix}RootInsert({prefix}: $t) {{
            __typename ... on {model}GQLModel {{ id path rbacobjectId lastchange }} ... on {model}GQLModelInsertError {{ {ERROR_FIELDS} }}
          }}
        }}""",
        {"t": {"name": name, "rbacobjectId": CATALOG_GROUP}},
    )
    return data["result"]


async def insert_child_type(gql, parent_id: str, prefix: str = "contactType", name: str = "Podtyp") -> dict:
    model = prefix[0].upper() + prefix[1:]
    data = await gql(
        f"""mutation($t: {model}InsertGQLModel!) {{
          result: {prefix}Insert({prefix}: $t) {{
            __typename ... on {model}GQLModel {{ id path parentId rbacobjectId }} ... on {model}GQLModelInsertError {{ {ERROR_FIELDS} }}
          }}
        }}""",
        {"t": {"name": name, "parentId": parent_id}},
    )
    return data["result"]


async def insert_contact(gql, user_id: str, role: str = "administrátor", **fields) -> dict:
    data = await gql(
        f"""mutation($c: ContactInsertGQLModel!) {{
          result: contactInsert(contact: $c) {{
            __typename ... on ContactGQLModel {{ {CONTACT_FIELDS} }} ... on ContactGQLModelInsertError {{ {ERROR_FIELDS} }}
          }}
        }}""",
        {"c": {"userId": user_id, **fields}},
        role=role,
    )
    return data["result"]


@pytest.mark.asyncio
@pytest.mark.parametrize("prefix", ["contactType", "employmentType"])
async def test_catalog_insert_without_and_with_context(gql, prefix):
    root = await insert_root_type(gql, prefix)
    assert root["__typename"].endswith("GQLModel"), root
    assert root["rbacobjectId"] == CATALOG_GROUP
    assert root["path"] == root["id"]

    child = await insert_child_type(gql, root["id"], prefix)
    assert child["__typename"].endswith("GQLModel"), child
    assert child["parentId"] == root["id"]
    assert child["path"] == f"{root['id']}/{child['id']}"
    # insert s kontextem: RBAC objekt se dědí z rodiče
    assert child["rbacobjectId"] == CATALOG_GROUP

    data = await gql(
        f"""query($id: UUID!) {{
          root: {prefix}ById(id: $id) {{ parent {{ id }} children {{ id parent {{ id }} }} }}
        }}""",
        {"id": root["id"]},
    )
    assert data["root"]["parent"] is None
    assert data["root"]["children"] == [{"id": child["id"], "parent": {"id": root["id"]}}]


@pytest.mark.asyncio
@pytest.mark.parametrize("prefix", ["contactType", "employmentType"])
async def test_catalog_update_and_delete(gql, prefix):
    model = prefix[0].upper() + prefix[1:]
    root = await insert_root_type(gql, prefix, name="Původní")

    data = await gql(
        f"""mutation($t: {model}UpdateGQLModel!) {{
          result: {prefix}Update({prefix}: $t) {{
            __typename ... on {model}GQLModel {{ name nameEn path lastchange }} ... on {model}GQLModelUpdateError {{ {ERROR_FIELDS} }}
          }}
        }}""",
        {"t": {"id": root["id"], "lastchange": root["lastchange"], "nameEn": "Renamed"}},
    )
    updated = data["result"]
    assert updated["__typename"] == f"{model}GQLModel", updated
    assert (updated["name"], updated["nameEn"], updated["path"]) == ("Původní", "Renamed", root["path"])

    data = await gql(
        f"""mutation($t: {model}DeleteGQLModel!) {{ result: {prefix}Delete({prefix}: $t) {{ __typename {ERROR_FIELDS} }} }}""",
        {"t": {"id": root["id"], "lastchange": updated["lastchange"]}},
    )
    assert data["result"] is None


@pytest.mark.asyncio
async def test_catalog_insert_with_context_needs_existing_parent(gql):
    child = await insert_child_type(gql, str(uuid.uuid4()))

    assert child["__typename"] == "ContactTypeGQLModelInsertError"
    assert child["code"] == "a8c2c427-681b-4d46-8d9f-4b833f0c0051"


@pytest.mark.asyncio
async def test_catalog_root_insert_requires_catalog_role(gql):
    data = await gql(
        """mutation($t: ContactTypeRootInsertGQLModel!) {
          result: contactTypeRootInsert(contactType: $t) { __typename ... on ContactTypeGQLModelInsertError { msg code } }
        }""",
        {"t": {"name": "Neopravneny", "rbacobjectId": CATALOG_GROUP}},
        role="já",
    )
    assert data["result"]["__typename"] == "ContactTypeGQLModelInsertError"
    assert data["result"]["code"] == "468e8391-06a7-468e-a659-3d07bb83c977"


@pytest.mark.asyncio
async def test_contact_crud_with_optimistic_locking(gql):
    user_id = str(uuid.uuid4())
    contact_type = await insert_root_type(gql, name="E-mail")
    created = await insert_contact(gql, user_id, contactTypeId=contact_type["id"], value="puvodni@example.com")

    assert created["__typename"] == "ContactGQLModel", created
    assert created["rbacobjectId"] == user_id
    assert created["preferred"] is False

    update = """mutation($c: ContactUpdateGQLModel!) {
      result: contactUpdate(contact: $c) {
        __typename ... on ContactGQLModel { %s } ... on ContactGQLModelUpdateError { %s }
      }
    }""" % (CONTACT_FIELDS, ERROR_FIELDS)
    updated = (await gql(update, {"c": {"id": created["id"], "lastchange": created["lastchange"], "preferred": True}}))["result"]
    assert updated["__typename"] == "ContactGQLModel", updated
    assert updated["preferred"] is True
    assert updated["value"] == "puvodni@example.com"
    assert updated["contactTypeId"] == contact_type["id"]

    stale = (await gql(update, {"c": {"id": created["id"], "lastchange": created["lastchange"], "value": "zastarale"}}))["result"]
    assert stale["__typename"] == "ContactGQLModelUpdateError"
    # kód chyby služby (optimistický zámek) má přednost před kódem resolveru
    assert stale["code"] == "cb30622e-9cfb-48b9-bda9-3099eb458311"

    delete = """mutation($c: ContactDeleteGQLModel!) {
      result: contactDelete(contact: $c) { __typename msg code }
    }"""
    stale_delete = (await gql(delete, {"c": {"id": created["id"], "lastchange": created["lastchange"]}}))["result"]
    assert stale_delete["code"] == "2d42b4fb-302f-4280-8e75-cc08eddfe9a2"

    deleted = (await gql(delete, {"c": {"id": created["id"], "lastchange": updated["lastchange"]}}))["result"]
    assert deleted is None

    read = await gql("query($id: UUID!) { contactById(id: $id) { id lastchange } }", {"id": created["id"]})
    # load_with_loader vrací pro neexistující id stub jen s id
    assert read["contactById"]["lastchange"] is None


@pytest.mark.asyncio
async def test_contact_insert_is_rolled_back_when_result_resolver_fails(ExplicitSchema, RolePermissionSchemaExtensionOverride, session_maker, monkeypatch):
    from src.DBDefinitions import ContactModel
    from src.GraphTypeDefinitions.Domain_UG.UserGQLModel import UserGQLModel

    async def failing_resolve_reference(cls, info=None, id=None, **kwargs):
        raise RuntimeError("chyba až po zápisu kontaktu")

    monkeypatch.setattr(UserGQLModel, "resolve_reference", classmethod(failing_resolve_reference))
    RolePermissionSchemaExtensionOverride.set_response(explicit_permission_response("administrátor"))
    contact_id = str(uuid.uuid4())
    context = GraphQLContext(session_maker_factory=lambda: session_maker)
    context["user"] = explicit_user()

    result = await ExplicitSchema.execute(
        """mutation($c: ContactInsertGQLModel!) {
          contactInsert(contact: $c) { __typename ... on ContactGQLModel { id user { id } } }
        }""",
        variable_values={"c": {"id": contact_id, "userId": str(uuid.uuid4()), "value": "nesmi zustat"}},
        context_value=context,
    )

    assert result.errors, "resolver pole user měl spadnout"
    async with session_maker() as session:
        assert await session.get(ContactModel, uuid.UUID(contact_id)) is None


@pytest.mark.asyncio
async def test_contact_insert_requires_role(gql):
    user_id = str(uuid.uuid4())
    result = await insert_contact(gql, user_id, value="x@example.com", role="cvičící")

    assert result["__typename"] == "ContactGQLModelInsertError"
    assert result["code"] == "468e8391-06a7-468e-a659-3d07bb83c977"

    page = await gql(
        "query($w: ContactInputFilter) { contactPage(where: $w) { id } }",
        {"w": {"user_id": {"_eq": user_id}}},
    )
    assert page["contactPage"] == []


@pytest.mark.asyncio
async def test_contact_type_resolves_from_contact(gql):
    user_id = str(uuid.uuid4())
    contact_type = await insert_root_type(gql, name="Telefon")
    created = await insert_contact(gql, user_id, contactTypeId=contact_type["id"], value="+420 111 222 333")

    data = await gql(
        "query($id: UUID!) { contactById(id: $id) { contactType { id contacts { id } } user { id } } }",
        {"id": created["id"]},
    )
    assert data["contactById"]["contactType"]["id"] == contact_type["id"]
    assert data["contactById"]["contactType"]["contacts"] == [{"id": created["id"]}]
    assert data["contactById"]["user"] == {"id": user_id}


@pytest.mark.asyncio
async def test_employment_insert_update_and_page_filter(gql):
    user_id = str(uuid.uuid4())
    employer = f"Firma {uuid.uuid4()}"
    data = await gql(
        """mutation($e: EmploymentInsertGQLModel!) {
          result: employmentInsert(employment: $e) {
            __typename ... on EmploymentGQLModel { id lastchange rbacobjectId employerName started finished }
            ... on EmploymentGQLModelInsertError { msg code }
          }
        }""",
        {"e": {"userId": user_id, "employerName": employer, "position": "Tester", "started": "2024-01-01T00:00:00"}},
    )
    created = data["result"]
    assert created["__typename"] == "EmploymentGQLModel", created
    assert created["rbacobjectId"] == user_id
    assert created["finished"] is None

    data = await gql(
        """mutation($e: EmploymentUpdateGQLModel!) {
          result: employmentUpdate(employment: $e) {
            __typename ... on EmploymentGQLModel { employerName position finished }
            ... on EmploymentGQLModelUpdateError { msg code }
          }
        }""",
        {"e": {"id": created["id"], "lastchange": created["lastchange"], "finished": "2025-06-30T00:00:00"}},
    )
    assert data["result"] == {
        "__typename": "EmploymentGQLModel",
        "employerName": employer,
        "position": "Tester",
        "finished": "2025-06-30T00:00:00",
    }

    page = await gql(
        "query($w: EmploymentInputFilter) { employmentPage(where: $w) { id lastchange } }",
        {"w": {"employer_name": {"_eq": employer}}},
    )
    assert [row["id"] for row in page["employmentPage"]] == [created["id"]]

    data = await gql(
        "mutation($e: EmploymentDeleteGQLModel!) { result: employmentDelete(employment: $e) { __typename msg code } }",
        {"e": {"id": created["id"], "lastchange": page["employmentPage"][0]["lastchange"]}},
    )
    assert data["result"] is None


@pytest.mark.asyncio
async def test_user_entity_exposes_contacts_and_employments(gql):
    user_id = str(uuid.uuid4())
    contact = await insert_contact(gql, user_id, value="federace@example.com")

    data = await gql(
        """query($r: [_Any!]!) {
          _entities(representations: $r) { ... on UserGQLModel { id contacts { id value } employments { id } } }
        }""",
        {"r": [{"__typename": "UserGQLModel", "id": user_id}]},
    )
    assert data["_entities"] == [
        {"id": user_id, "contacts": [{"id": contact["id"], "value": "federace@example.com"}], "employments": []}
    ]


def test_personalities2_foreign_keys_have_relation_directive_and_descriptions(ExplicitSchema):
    document = parse(ExplicitSchema.as_str())
    domain_types = {
        "ContactTypeGQLModel", "ContactGQLModel", "EmploymentTypeGQLModel", "EmploymentGQLModel",
        "ContactTypeInsertGQLModel", "ContactInsertGQLModel", "EmploymentTypeInsertGQLModel", "EmploymentInsertGQLModel",
        "ContactUpdateGQLModel", "EmploymentUpdateGQLModel",
    }
    foreign_keys = {"userId", "parentId", "contactTypeId", "employmentTypeId"}
    checked = 0

    for definition in document.definitions:
        name = getattr(getattr(definition, "name", None), "value", None)
        if name not in domain_types:
            continue
        assert definition.description is not None, name
        for field in definition.fields:
            assert field.description is not None, f"{name}.{field.name.value}"
            if field.name.value in foreign_keys:
                directives = {d.name.value for d in field.directives}
                assert "relation" in directives, f"{name}.{field.name.value}"
                checked += 1

    assert checked == 14


def test_production_root_has_no_events():
    # Event typy ve federaci poskytuje subgraf office; duplicita rozbije kompozici v Apollu
    from src.GraphTypeDefinitions.schema_factory import create_schema

    sdl = create_schema(extensions=[]).as_str()
    assert "EventGQLModel" not in sdl
    assert "contactById" in sdl
