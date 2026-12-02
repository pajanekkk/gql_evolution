import strawberry
from src.GraphTypeDefinitions.Domain_Events import Query_Domain_Events
from src.GraphTypeDefinitions.Domain_Personalities2 import Query_Domain_Personalities2


@strawberry.type(description='Root query')
class Query(Query_Domain_Events, Query_Domain_Personalities2):
    pass
