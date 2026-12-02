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
    VectorResolver,
    createInputs2,
)

from src.GraphTypeDefinitions.ApplicationInfo import ApplicationInfo
from src.GraphTypeDefinitions.BaseGQLModel import BaseGQLModel, IDType, Relation

from .roles import CATALOG_EDIT_ROLES

EmploymentGQLModel = typing.Annotated['EmploymentGQLModel', strawberry.lazy('.EmploymentGQLModel')]
EmploymentInputFilter = typing.Annotated['EmploymentInputFilter', strawberry.lazy('.EmploymentGQLModel')]


@createInputs2
class EmploymentTypeInputFilter:
    id: IDType
    name: str
    name_en: str
    parent_id: IDType
    path: str


@strawberry.federation.type(
    keys=['id'],
    description="Employment type, a node of the employment type catalog tree ('types of types'), e.g. Employment > Agreements > Agreement to complete a job (DPP)",
)
class EmploymentTypeGQLModel(BaseGQLModel):
    LoaderName = 'EmploymentTypeModel'

    name: typing.Optional[str] = strawberry.field(default=None, description='Employment type name, e.g. Full-time', permission_classes=[OnlyForAuthentized])
    name_en: typing.Optional[str] = strawberry.field(default=None, description='Employment type English name', permission_classes=[OnlyForAuthentized])
    path: typing.Optional[str] = strawberry.field(default=None, description="Materialized path of ids from the catalog root to this node, separated by '/'", permission_classes=[OnlyForAuthentized])
    parent_id: typing.Optional[IDType] = strawberry.field(default=None, description='Parent employment type id, null for a catalog root', permission_classes=[OnlyForAuthentized], directives=[Relation(to='EmploymentTypeGQLModel')])

    parent: typing.Optional['EmploymentTypeGQLModel'] = strawberry.field(description='Parent employment type, null for a catalog root', permission_classes=[OnlyForAuthentized], resolver=ScalarResolver['EmploymentTypeGQLModel'](fkey_field_name='parent_id'))
    children: typing.List['EmploymentTypeGQLModel'] = strawberry.field(description='Direct subtypes of this employment type', permission_classes=[OnlyForAuthentized], resolver=VectorResolver['EmploymentTypeGQLModel'](fkey_field_name='parent_id', whereType=EmploymentTypeInputFilter))
    employments: typing.List[EmploymentGQLModel] = strawberry.field(description='Employments of exactly this type', permission_classes=[OnlyForAuthentized], resolver=VectorResolver[EmploymentGQLModel](fkey_field_name='employment_type_id', whereType=EmploymentInputFilter))


@strawberry.interface(description='Employment type queries')
class EmploymentTypeQuery:
    employment_type_by_id: typing.Optional[EmploymentTypeGQLModel] = strawberry.field(description='Get an employment type by id', permission_classes=[OnlyForAuthentized], resolver=EmploymentTypeGQLModel.load_with_loader)
    employment_type_page: typing.List[EmploymentTypeGQLModel] = strawberry.field(description='Get a page of employment types', permission_classes=[OnlyForAuthentized], resolver=PageResolver[EmploymentTypeGQLModel](whereType=EmploymentTypeInputFilter))


@strawberry.input(description='Insert an employment type under an existing parent type (insert with context: the new node inherits the RBAC object of the parent)')
class EmploymentTypeInsertGQLModel(InputModelMixin):
    getLoader = EmploymentTypeGQLModel.getLoader

    parent_id: IDType = strawberry.field(description='Parent employment type id', directives=[Relation(to='EmploymentTypeGQLModel')])
    name: typing.Optional[str] = strawberry.field(description='Employment type name', default=None)
    name_en: typing.Optional[str] = strawberry.field(description='Employment type English name', default=None)
    id: typing.Optional[IDType] = strawberry.field(description='Client generated id', default=None)
    createdby_id: strawberry.Private[IDType] = None
    rbacobject_id: strawberry.Private[IDType] = None


@strawberry.input(description='Insert a new root of the employment type catalog (insert without context: the RBAC object is given explicitly)')
class EmploymentTypeRootInsertGQLModel(InputModelMixin):
    getLoader = EmploymentTypeGQLModel.getLoader

    rbacobject_id: IDType = strawberry.field(description='RBAC object (group) that owns the new catalog root')
    name: typing.Optional[str] = strawberry.field(description='Employment type name', default=None)
    name_en: typing.Optional[str] = strawberry.field(description='Employment type English name', default=None)
    id: typing.Optional[IDType] = strawberry.field(description='Client generated id', default=None)
    createdby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Update an employment type; omitted fields stay unchanged, the parent cannot be changed')
class EmploymentTypeUpdateGQLModel:
    id: IDType = strawberry.field(description='Employment type id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp of the last change, used for optimistic locking')
    name: typing.Optional[str] = strawberry.field(description='Employment type name', default=strawberry.UNSET)
    name_en: typing.Optional[str] = strawberry.field(description='Employment type English name', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Delete an employment type; a type with subtypes or employments cannot be deleted')
class EmploymentTypeDeleteGQLModel:
    id: IDType = strawberry.field(description='Employment type id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp of the last change, used for optimistic locking')


@strawberry.interface(description='Employment type mutations')
class EmploymentTypeMutation:
    @strawberry.mutation(
        description='Insert an employment type under an existing parent (insert with context)',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[InsertError, EmploymentTypeGQLModel](roles=CATALOG_EDIT_ROLES),
            UserRoleProviderExtension[InsertError, EmploymentTypeGQLModel](),
            RbacProviderExtension[InsertError, EmploymentTypeGQLModel](),
            LoadDataExtension[InsertError, EmploymentTypeGQLModel](getLoader=EmploymentTypeGQLModel.getLoader, primary_key_name='parent_id'),
        ],
    )
    async def employment_type_insert(self, info: ApplicationInfo, employment_type: EmploymentTypeInsertGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[EmploymentTypeGQLModel, InsertError[EmploymentTypeGQLModel]]:
        employment_type.rbacobject_id = rbacobject_id
        service = info.ServiceCtx.Services.EmploymentTypeService
        return await service.ExecuteServiceMethod(
            service.Create(ctx=info.ServiceCtx, entity=employment_type),
            Error=service.CreateErrorCallback(ErrorClass=InsertError[EmploymentTypeGQLModel], code='060ff44e-3118-400e-aa89-8a5fe6340b0b', location='employment_type_insert', _input=employment_type),
            OK=EmploymentTypeGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Insert a new root of the employment type catalog (insert without context)',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[InsertError, EmploymentTypeGQLModel](roles=CATALOG_EDIT_ROLES),
            UserRoleProviderExtension[InsertError, EmploymentTypeGQLModel](),
            RbacInsertProviderExtension[InsertError, EmploymentTypeGQLModel](),
        ],
    )
    async def employment_type_root_insert(self, info: ApplicationInfo, employment_type: EmploymentTypeRootInsertGQLModel, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[EmploymentTypeGQLModel, InsertError[EmploymentTypeGQLModel]]:
        service = info.ServiceCtx.Services.EmploymentTypeService
        return await service.ExecuteServiceMethod(
            service.Create(ctx=info.ServiceCtx, entity=employment_type),
            Error=service.CreateErrorCallback(ErrorClass=InsertError[EmploymentTypeGQLModel], code='85049f56-d6a8-4209-b1ec-d684f3292bf0', location='employment_type_root_insert', _input=employment_type),
            OK=EmploymentTypeGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Update an employment type',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[UpdateError, EmploymentTypeGQLModel](roles=CATALOG_EDIT_ROLES),
            UserRoleProviderExtension[UpdateError, EmploymentTypeGQLModel](),
            RbacProviderExtension[UpdateError, EmploymentTypeGQLModel](),
            LoadDataExtension[UpdateError, EmploymentTypeGQLModel](),
        ],
    )
    async def employment_type_update(self, info: ApplicationInfo, employment_type: EmploymentTypeUpdateGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[EmploymentTypeGQLModel, UpdateError[EmploymentTypeGQLModel]]:
        service = info.ServiceCtx.Services.EmploymentTypeService
        return await service.ExecuteServiceMethod(
            service.Update(ctx=info.ServiceCtx, entity=employment_type),
            Error=service.CreateErrorCallback(ErrorClass=UpdateError[EmploymentTypeGQLModel], code='bce5ee01-4af3-4305-92d3-b28dc7e6e06b', location='employment_type_update', _input=employment_type, _entity=EmploymentTypeGQLModel.from_dataclass(db_row)),
            OK=EmploymentTypeGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Delete an employment type',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[DeleteError, EmploymentTypeGQLModel](roles=CATALOG_EDIT_ROLES),
            UserRoleProviderExtension[DeleteError, EmploymentTypeGQLModel](),
            RbacProviderExtension[DeleteError, EmploymentTypeGQLModel](),
            LoadDataExtension[DeleteError, EmploymentTypeGQLModel](),
        ],
    )
    async def employment_type_delete(self, info: ApplicationInfo, employment_type: EmploymentTypeDeleteGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Optional[DeleteError[EmploymentTypeGQLModel]]:
        service = info.ServiceCtx.Services.EmploymentTypeService
        return await service.ExecuteServiceMethod(
            service.Delete(ctx=info.ServiceCtx, entity=employment_type),
            Error=service.CreateErrorCallback(ErrorClass=DeleteError[EmploymentTypeGQLModel], code='bf188993-e6a2-4b56-bb2b-dbeb28d5be5a', location='employment_type_delete', _input=employment_type, _entity=EmploymentTypeGQLModel.from_dataclass(db_row)),
            OK=lambda result: None,
        )
