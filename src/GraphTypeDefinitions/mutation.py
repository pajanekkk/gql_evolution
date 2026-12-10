import strawberry
from src.GraphTypeDefinitions.Domain_Personalities2 import Mutation_Domain_Personalities2


# Events nejsou v korenovem schematu: ve federaci je poskytuje subgraf office
@strawberry.type(description='Root mutation')
class Mutation(Mutation_Domain_Personalities2):
    pass
