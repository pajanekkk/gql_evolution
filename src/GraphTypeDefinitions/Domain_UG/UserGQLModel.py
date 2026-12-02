import typing
import uuid
import strawberry

from uoishelpers.gqlpermissions import OnlyForAuthentized
from uoishelpers.resolvers import VectorResolver

IDType = uuid.UUID

ContactGQLModel = typing.Annotated['ContactGQLModel', strawberry.lazy('src.GraphTypeDefinitions.Domain_Personalities2.ContactGQLModel')]
ContactInputFilter = typing.Annotated['ContactInputFilter', strawberry.lazy('src.GraphTypeDefinitions.Domain_Personalities2.ContactGQLModel')]
EmploymentGQLModel = typing.Annotated['EmploymentGQLModel', strawberry.lazy('src.GraphTypeDefinitions.Domain_Personalities2.EmploymentGQLModel')]
EmploymentInputFilter = typing.Annotated['EmploymentInputFilter', strawberry.lazy('src.GraphTypeDefinitions.Domain_Personalities2.EmploymentGQLModel')]


@strawberry.federation.type(
    extend=True,
    keys=['id'],
    # description='External user entity from UG subgraph'
)
class UserGQLModel:
    id: IDType = strawberry.federation.field(external=True)

    @classmethod
    async def resolve_reference(cls, info: strawberry.Info = None, id: IDType = None, **kwargs):
        # uživatel žije v UG subgrafu, lokálně známe jen jeho id (ScalarResolver na tom volá await)
        if id is None:
            return None
        return cls(id=IDType(id) if isinstance(id, str) else id)

    # vazba 1:N do lokálních dat; uživatel sám žije v UG subgrafu
    contacts: typing.List[ContactGQLModel] = strawberry.field(description='Contacts of the user', permission_classes=[OnlyForAuthentized], resolver=VectorResolver[ContactGQLModel](fkey_field_name='user_id', whereType=ContactInputFilter))
    employments: typing.List[EmploymentGQLModel] = strawberry.field(description='Employments of the user', permission_classes=[OnlyForAuthentized], resolver=VectorResolver[EmploymentGQLModel](fkey_field_name='user_id', whereType=EmploymentInputFilter))
