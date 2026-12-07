import uuid
import strawberry

IDType = uuid.UUID


@strawberry.federation.type(
    extend=True,
    keys=['id'],
    # description='External state entity from UG subgraph'
)
class StateGQLModel:
    id: IDType = strawberry.federation.field(external=True)
