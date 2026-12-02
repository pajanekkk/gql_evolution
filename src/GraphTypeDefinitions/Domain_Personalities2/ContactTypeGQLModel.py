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

ContactGQLModel = typing.Annotated['ContactGQLModel', strawberry.lazy('.ContactGQLModel')]
ContactInputFilter = typing.Annotated['ContactInputFilter', strawberry.lazy('.ContactGQLModel')]


@createInputs2
class ContactTypeInputFilter:
    id: IDType
    name: str
    name_en: str
    parent_id: IDType
    path: str


@strawberry.federation.type(
    keys=['id'],
    description="Contact type, a node of the contact type catalog tree ('types of types'), e.g. Contact > E-mail > Private e-mail",
)
class ContactTypeGQLModel(BaseGQLModel):
    LoaderName = 'ContactTypeModel'

    name: typing.Optional[str] = strawberry.field(default=None, description='Contact type name, e.g. Private e-mail', permission_classes=[OnlyForAuthentized])
    name_en: typing.Optional[str] = strawberry.field(default=None, description='Contact type English name', permission_classes=[OnlyForAuthentized])
    path: typing.Optional[str] = strawberry.field(default=None, description="Materialized path of ids from the catalog root to this node, separated by '/'", permission_classes=[OnlyForAuthentized])
    parent_id: typing.Optional[IDType] = strawberry.field(default=None, description='Parent contact type id, null for a catalog root', permission_classes=[OnlyForAuthentized], directives=[Relation(to='ContactTypeGQLModel')])

    parent: typing.Optional['ContactTypeGQLModel'] = strawberry.field(description='Parent contact type, null for a catalog root', permission_classes=[OnlyForAuthentized], resolver=ScalarResolver['ContactTypeGQLModel'](fkey_field_name='parent_id'))
    children: typing.List['ContactTypeGQLModel'] = strawberry.field(description='Direct subtypes of this contact type', permission_classes=[OnlyForAuthentized], resolver=VectorResolver['ContactTypeGQLModel'](fkey_field_name='parent_id', whereType=ContactTypeInputFilter))
    contacts: typing.List[ContactGQLModel] = strawberry.field(description='Contacts of exactly this type', permission_classes=[OnlyForAuthentized], resolver=VectorResolver[ContactGQLModel](fkey_field_name='contact_type_id', whereType=ContactInputFilter))


@strawberry.interface(description='Contact type queries')
class ContactTypeQuery:
    contact_type_by_id: typing.Optional[ContactTypeGQLModel] = strawberry.field(description='Get a contact type by id', permission_classes=[OnlyForAuthentized], resolver=ContactTypeGQLModel.load_with_loader)
    contact_type_page: typing.List[ContactTypeGQLModel] = strawberry.field(description='Get a page of contact types', permission_classes=[OnlyForAuthentized], resolver=PageResolver[ContactTypeGQLModel](whereType=ContactTypeInputFilter))


@strawberry.input(description='Insert a contact type under an existing parent type (insert with context: the new node inherits the RBAC object of the parent)')
class ContactTypeInsertGQLModel(InputModelMixin):
    getLoader = ContactTypeGQLModel.getLoader

    parent_id: IDType = strawberry.field(description='Parent contact type id', directives=[Relation(to='ContactTypeGQLModel')])
    name: typing.Optional[str] = strawberry.field(description='Contact type name', default=None)
    name_en: typing.Optional[str] = strawberry.field(description='Contact type English name', default=None)
    id: typing.Optional[IDType] = strawberry.field(description='Client generated id', default=None)
    createdby_id: strawberry.Private[IDType] = None
    rbacobject_id: strawberry.Private[IDType] = None


@strawberry.input(description='Insert a new root of the contact type catalog (insert without context: the RBAC object is given explicitly)')
class ContactTypeRootInsertGQLModel(InputModelMixin):
    getLoader = ContactTypeGQLModel.getLoader

    rbacobject_id: IDType = strawberry.field(description='RBAC object (group) that owns the new catalog root')
    name: typing.Optional[str] = strawberry.field(description='Contact type name', default=None)
    name_en: typing.Optional[str] = strawberry.field(description='Contact type English name', default=None)
    id: typing.Optional[IDType] = strawberry.field(description='Client generated id', default=None)
    createdby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Update a contact type; omitted fields stay unchanged, the parent cannot be changed')
class ContactTypeUpdateGQLModel:
    id: IDType = strawberry.field(description='Contact type id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp of the last change, used for optimistic locking')
    name: typing.Optional[str] = strawberry.field(description='Contact type name', default=strawberry.UNSET)
    name_en: typing.Optional[str] = strawberry.field(description='Contact type English name', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Delete a contact type; a type with subtypes or contacts cannot be deleted')
class ContactTypeDeleteGQLModel:
    id: IDType = strawberry.field(description='Contact type id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp of the last change, used for optimistic locking')


@strawberry.interface(description='Contact type mutations')
class ContactTypeMutation:
    @strawberry.mutation(
        description='Insert a contact type under an existing parent (insert with context)',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[InsertError, ContactTypeGQLModel](roles=CATALOG_EDIT_ROLES),
            UserRoleProviderExtension[InsertError, ContactTypeGQLModel](),
            RbacProviderExtension[InsertError, ContactTypeGQLModel](),
            LoadDataExtension[InsertError, ContactTypeGQLModel](getLoader=ContactTypeGQLModel.getLoader, primary_key_name='parent_id'),
        ],
    )
    async def contact_type_insert(self, info: ApplicationInfo, contact_type: ContactTypeInsertGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[ContactTypeGQLModel, InsertError[ContactTypeGQLModel]]:
        contact_type.rbacobject_id = rbacobject_id
        service = info.ServiceCtx.Services.ContactTypeService
        return await service.ExecuteServiceMethod(
            service.Create(ctx=info.ServiceCtx, entity=contact_type),
            Error=service.CreateErrorCallback(ErrorClass=InsertError[ContactTypeGQLModel], code='f43492be-f74e-4a8a-b586-62ecaeea6395', location='contact_type_insert', _input=contact_type),
            OK=ContactTypeGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Insert a new root of the contact type catalog (insert without context)',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[InsertError, ContactTypeGQLModel](roles=CATALOG_EDIT_ROLES),
            UserRoleProviderExtension[InsertError, ContactTypeGQLModel](),
            RbacInsertProviderExtension[InsertError, ContactTypeGQLModel](),
        ],
    )
    async def contact_type_root_insert(self, info: ApplicationInfo, contact_type: ContactTypeRootInsertGQLModel, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[ContactTypeGQLModel, InsertError[ContactTypeGQLModel]]:
        service = info.ServiceCtx.Services.ContactTypeService
        return await service.ExecuteServiceMethod(
            service.Create(ctx=info.ServiceCtx, entity=contact_type),
            Error=service.CreateErrorCallback(ErrorClass=InsertError[ContactTypeGQLModel], code='c45dc404-0480-423e-b327-94e4cd6eba26', location='contact_type_root_insert', _input=contact_type),
            OK=ContactTypeGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Update a contact type',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[UpdateError, ContactTypeGQLModel](roles=CATALOG_EDIT_ROLES),
            UserRoleProviderExtension[UpdateError, ContactTypeGQLModel](),
            RbacProviderExtension[UpdateError, ContactTypeGQLModel](),
            LoadDataExtension[UpdateError, ContactTypeGQLModel](),
        ],
    )
    async def contact_type_update(self, info: ApplicationInfo, contact_type: ContactTypeUpdateGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[ContactTypeGQLModel, UpdateError[ContactTypeGQLModel]]:
        service = info.ServiceCtx.Services.ContactTypeService
        return await service.ExecuteServiceMethod(
            service.Update(ctx=info.ServiceCtx, entity=contact_type),
            Error=service.CreateErrorCallback(ErrorClass=UpdateError[ContactTypeGQLModel], code='8506352d-0628-4357-9208-1834837043c8', location='contact_type_update', _input=contact_type, _entity=ContactTypeGQLModel.from_dataclass(db_row)),
            OK=ContactTypeGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Delete a contact type',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[DeleteError, ContactTypeGQLModel](roles=CATALOG_EDIT_ROLES),
            UserRoleProviderExtension[DeleteError, ContactTypeGQLModel](),
            RbacProviderExtension[DeleteError, ContactTypeGQLModel](),
            LoadDataExtension[DeleteError, ContactTypeGQLModel](),
        ],
    )
    async def contact_type_delete(self, info: ApplicationInfo, contact_type: ContactTypeDeleteGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Optional[DeleteError[ContactTypeGQLModel]]:
        service = info.ServiceCtx.Services.ContactTypeService
        return await service.ExecuteServiceMethod(
            service.Delete(ctx=info.ServiceCtx, entity=contact_type),
            Error=service.CreateErrorCallback(ErrorClass=DeleteError[ContactTypeGQLModel], code='bb6f89e0-f8c5-47bb-9d93-e1c52a7e3de4', location='contact_type_delete', _input=contact_type, _entity=ContactTypeGQLModel.from_dataclass(db_row)),
            OK=lambda result: None,
        )
