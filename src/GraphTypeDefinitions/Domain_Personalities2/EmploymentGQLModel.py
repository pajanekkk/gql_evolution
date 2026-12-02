import datetime
import typing

import strawberry
from uoishelpers.gqlpermissions import OnlyForAuthentized
from uoishelpers.gqlpermissions.LoadDataExtension import LoadDataExtension
from uoishelpers.gqlpermissions.RbacInsertProviderExtension import RbacInsertProviderExtension
from uoishelpers.gqlpermissions.RbacProviderExtension import RbacProviderExtension
from uoishelpers.gqlpermissions.UserAccessControlExtension import UserAccessControlExtension
from uoishelpers.gqlpermissions.UserRoleProviderExtension import UserRoleProviderExtension
from uoishelpers.resolvers import (
    DeleteError,
    InsertError,
    InputModelMixin,
    PageResolver,
    ScalarResolver,
    UpdateError,
    createInputs2,
)

from src.GraphTypeDefinitions.ApplicationInfo import ApplicationInfo
from src.GraphTypeDefinitions.BaseGQLModel import BaseGQLModel, IDType, Relation

from .roles import PERSONAL_DATA_EDIT_ROLES

EmploymentTypeGQLModel = typing.Annotated['EmploymentTypeGQLModel', strawberry.lazy('.EmploymentTypeGQLModel')]
UserGQLModel = typing.Annotated['UserGQLModel', strawberry.lazy('src.GraphTypeDefinitions.Domain_UG.UserGQLModel')]


@createInputs2
class EmploymentInputFilter:
    id: IDType
    user_id: IDType
    employment_type_id: IDType
    employer_name: str
    position: str
    department: str
    started: datetime.datetime
    finished: datetime.datetime


@strawberry.federation.type(keys=['id'], description='Employment or significant work experience of a user; a user can have more employments')
class EmploymentGQLModel(BaseGQLModel):
    LoaderName = 'EmploymentModel'

    user_id: typing.Optional[IDType] = strawberry.field(default=None, description='Id of the user the employment belongs to', permission_classes=[OnlyForAuthentized], directives=[Relation(to='UserGQLModel')])
    employment_type_id: typing.Optional[IDType] = strawberry.field(default=None, description='Id of the employment type (a leaf of the employment type catalog)', permission_classes=[OnlyForAuthentized], directives=[Relation(to='EmploymentTypeGQLModel')])
    employer_name: typing.Optional[str] = strawberry.field(default=None, description='Employer name', permission_classes=[OnlyForAuthentized])
    position: typing.Optional[str] = strawberry.field(default=None, description='Job position', permission_classes=[OnlyForAuthentized])
    department: typing.Optional[str] = strawberry.field(default=None, description='Organizational unit of the employer', permission_classes=[OnlyForAuthentized])
    started: typing.Optional[datetime.datetime] = strawberry.field(default=None, description='Start of the employment', permission_classes=[OnlyForAuthentized])
    finished: typing.Optional[datetime.datetime] = strawberry.field(default=None, description='End of the employment, null while it lasts', permission_classes=[OnlyForAuthentized])
    description: typing.Optional[str] = strawberry.field(default=None, description='Description of the work', permission_classes=[OnlyForAuthentized])

    user: typing.Optional[UserGQLModel] = strawberry.field(description='User the employment belongs to', permission_classes=[OnlyForAuthentized], resolver=ScalarResolver[UserGQLModel](fkey_field_name='user_id'))
    employment_type: typing.Optional[EmploymentTypeGQLModel] = strawberry.field(description='Type of the employment', permission_classes=[OnlyForAuthentized], resolver=ScalarResolver[EmploymentTypeGQLModel](fkey_field_name='employment_type_id'))


@strawberry.interface(description='Employment queries')
class EmploymentQuery:
    employment_by_id: typing.Optional[EmploymentGQLModel] = strawberry.field(description='Get an employment by id', permission_classes=[OnlyForAuthentized], resolver=EmploymentGQLModel.load_with_loader)
    employment_page: typing.List[EmploymentGQLModel] = strawberry.field(description='Get a page of employments', permission_classes=[OnlyForAuthentized], resolver=PageResolver[EmploymentGQLModel](whereType=EmploymentInputFilter))


@strawberry.input(description="Insert an employment of a user (insert without context: the user is in another subgraph, so the employment's RBAC object is the user)")
class EmploymentInsertGQLModel(InputModelMixin):
    getLoader = EmploymentGQLModel.getLoader

    user_id: IDType = strawberry.field(description='Id of the user the employment belongs to', directives=[Relation(to='UserGQLModel')])
    employment_type_id: typing.Optional[IDType] = strawberry.field(description='Id of the employment type', default=None, directives=[Relation(to='EmploymentTypeGQLModel')])
    employer_name: typing.Optional[str] = strawberry.field(description='Employer name', default=None)
    position: typing.Optional[str] = strawberry.field(description='Job position', default=None)
    department: typing.Optional[str] = strawberry.field(description='Organizational unit of the employer', default=None)
    started: typing.Optional[datetime.datetime] = strawberry.field(description='Start of the employment', default=None)
    finished: typing.Optional[datetime.datetime] = strawberry.field(description='End of the employment, null while it lasts', default=None)
    description: typing.Optional[str] = strawberry.field(description='Description of the work', default=None)
    id: typing.Optional[IDType] = strawberry.field(description='Client generated id', default=None)
    createdby_id: strawberry.Private[IDType] = None
    rbacobject_id: strawberry.Private[IDType] = None


@strawberry.input(description='Update an employment; omitted fields stay unchanged, the owner cannot be changed')
class EmploymentUpdateGQLModel:
    id: IDType = strawberry.field(description='Employment id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp of the last change, used for optimistic locking')
    employment_type_id: typing.Optional[IDType] = strawberry.field(description='Id of the employment type', default=strawberry.UNSET, directives=[Relation(to='EmploymentTypeGQLModel')])
    employer_name: typing.Optional[str] = strawberry.field(description='Employer name', default=strawberry.UNSET)
    position: typing.Optional[str] = strawberry.field(description='Job position', default=strawberry.UNSET)
    department: typing.Optional[str] = strawberry.field(description='Organizational unit of the employer', default=strawberry.UNSET)
    started: typing.Optional[datetime.datetime] = strawberry.field(description='Start of the employment', default=strawberry.UNSET)
    finished: typing.Optional[datetime.datetime] = strawberry.field(description='End of the employment, null while it lasts', default=strawberry.UNSET)
    description: typing.Optional[str] = strawberry.field(description='Description of the work', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Delete an employment')
class EmploymentDeleteGQLModel:
    id: IDType = strawberry.field(description='Employment id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp of the last change, used for optimistic locking')


@strawberry.interface(description='Employment mutations')
class EmploymentMutation:
    @strawberry.mutation(
        description='Insert an employment of a user',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[InsertError, EmploymentGQLModel](roles=PERSONAL_DATA_EDIT_ROLES),
            UserRoleProviderExtension[InsertError, EmploymentGQLModel](),
            RbacInsertProviderExtension[InsertError, EmploymentGQLModel](rbac_key_name='user_id'),
        ],
    )
    async def employment_insert(self, info: ApplicationInfo, employment: EmploymentInsertGQLModel, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[EmploymentGQLModel, InsertError[EmploymentGQLModel]]:
        employment.rbacobject_id = rbacobject_id
        service = info.ServiceCtx.Services.EmploymentService
        return await service.ExecuteServiceMethod(
            service.Create(ctx=info.ServiceCtx, entity=employment),
            Error=service.CreateErrorCallback(ErrorClass=InsertError[EmploymentGQLModel], code='f794a93b-a470-4931-84a4-d6164dd55c12', location='employment_insert', _input=employment),
            OK=EmploymentGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Update an employment',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[UpdateError, EmploymentGQLModel](roles=PERSONAL_DATA_EDIT_ROLES),
            UserRoleProviderExtension[UpdateError, EmploymentGQLModel](),
            RbacProviderExtension[UpdateError, EmploymentGQLModel](),
            LoadDataExtension[UpdateError, EmploymentGQLModel](),
        ],
    )
    async def employment_update(self, info: ApplicationInfo, employment: EmploymentUpdateGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[EmploymentGQLModel, UpdateError[EmploymentGQLModel]]:
        service = info.ServiceCtx.Services.EmploymentService
        return await service.ExecuteServiceMethod(
            service.Update(ctx=info.ServiceCtx, entity=employment),
            Error=service.CreateErrorCallback(ErrorClass=UpdateError[EmploymentGQLModel], code='d1deefa2-8553-4537-a752-cf7d1a46a270', location='employment_update', _input=employment, _entity=EmploymentGQLModel.from_dataclass(db_row)),
            OK=EmploymentGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Delete an employment',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[DeleteError, EmploymentGQLModel](roles=PERSONAL_DATA_EDIT_ROLES),
            UserRoleProviderExtension[DeleteError, EmploymentGQLModel](),
            RbacProviderExtension[DeleteError, EmploymentGQLModel](),
            LoadDataExtension[DeleteError, EmploymentGQLModel](),
        ],
    )
    async def employment_delete(self, info: ApplicationInfo, employment: EmploymentDeleteGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Optional[DeleteError[EmploymentGQLModel]]:
        service = info.ServiceCtx.Services.EmploymentService
        return await service.ExecuteServiceMethod(
            service.Delete(ctx=info.ServiceCtx, entity=employment),
            Error=service.CreateErrorCallback(ErrorClass=DeleteError[EmploymentGQLModel], code='9f14f24b-1988-47f5-98ab-9f1fb49745e0', location='employment_delete', _input=employment, _entity=EmploymentGQLModel.from_dataclass(db_row)),
            OK=lambda result: None,
        )
