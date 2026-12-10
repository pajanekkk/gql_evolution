import strawberry
from src.GraphTypeDefinitions.Domain_Personalities2 import Query_Domain_Personalities2


# Events nejsou v korenovem schematu: ve federaci je poskytuje subgraf office
@strawberry.type(description='Root query')
class Query(Query_Domain_Personalities2):
    pass
