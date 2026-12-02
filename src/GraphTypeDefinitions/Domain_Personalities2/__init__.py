import strawberry

from .ContactTypeGQLModel import ContactTypeGQLModel, ContactTypeInputFilter, ContactTypeMutation, ContactTypeQuery
from .ContactGQLModel import ContactGQLModel, ContactInputFilter, ContactMutation, ContactQuery
from .EmploymentTypeGQLModel import EmploymentTypeGQLModel, EmploymentTypeInputFilter, EmploymentTypeMutation, EmploymentTypeQuery
from .EmploymentGQLModel import EmploymentGQLModel, EmploymentInputFilter, EmploymentMutation, EmploymentQuery


@strawberry.interface(description='Personalities2 domain queries (contacts, employments and their type catalogs)')
class Query_Domain_Personalities2(ContactTypeQuery, ContactQuery, EmploymentTypeQuery, EmploymentQuery):
    pass


@strawberry.interface(description='Personalities2 domain mutations (contacts, employments and their type catalogs)')
class Mutation_Domain_Personalities2(ContactTypeMutation, ContactMutation, EmploymentTypeMutation, EmploymentMutation):
    pass


__all__ = [
    'ContactTypeGQLModel', 'ContactTypeInputFilter',
    'ContactGQLModel', 'ContactInputFilter',
    'EmploymentTypeGQLModel', 'EmploymentTypeInputFilter',
    'EmploymentGQLModel', 'EmploymentInputFilter',
    'Query_Domain_Personalities2', 'Mutation_Domain_Personalities2',
]
