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

ContactTypeGQLModel = typing.Annotated['ContactTypeGQLModel', strawberry.lazy('.ContactTypeGQLModel')]
UserGQLModel = typing.Annotated['UserGQLModel', strawberry.lazy('src.GraphTypeDefinitions.Domain_UG.UserGQLModel')]


@createInputs2
class ContactInputFilter:
    id: IDType
    user_id: IDType
    contact_type_id: IDType
    value: str
    preferred: bool


@strawberry.federation.type(keys=['id'], description='Contact of a user (e-mail, phone, emergency contact); a user can have more contacts')
class ContactGQLModel(BaseGQLModel):
    LoaderName = 'ContactModel'

    user_id: typing.Optional[IDType] = strawberry.field(default=None, description='Id of the user the contact belongs to', permission_classes=[OnlyForAuthentized], directives=[Relation(to='UserGQLModel')])
    contact_type_id: typing.Optional[IDType] = strawberry.field(default=None, description='Id of the contact type (a leaf of the contact type catalog)', permission_classes=[OnlyForAuthentized], directives=[Relation(to='ContactTypeGQLModel')])
    value: typing.Optional[str] = strawberry.field(default=None, description='Contact value, e.g. e-mail address or phone number', permission_classes=[OnlyForAuthentized])
    preferred: typing.Optional[bool] = strawberry.field(default=None, description='True for the preferred contact of the user', permission_classes=[OnlyForAuthentized])

    user: typing.Optional[UserGQLModel] = strawberry.field(description='User the contact belongs to', permission_classes=[OnlyForAuthentized], resolver=ScalarResolver[UserGQLModel](fkey_field_name='user_id'))
    contact_type: typing.Optional[ContactTypeGQLModel] = strawberry.field(description='Type of the contact', permission_classes=[OnlyForAuthentized], resolver=ScalarResolver[ContactTypeGQLModel](fkey_field_name='contact_type_id'))


@strawberry.interface(description='Contact queries')
class ContactQuery:
    contact_by_id: typing.Optional[ContactGQLModel] = strawberry.field(description='Get a contact by id', permission_classes=[OnlyForAuthentized], resolver=ContactGQLModel.load_with_loader)
    contact_page: typing.List[ContactGQLModel] = strawberry.field(description='Get a page of contacts', permission_classes=[OnlyForAuthentized], resolver=PageResolver[ContactGQLModel](whereType=ContactInputFilter))


@strawberry.input(description="Insert a contact of a user (insert without context: the user is in another subgraph, so the contact's RBAC object is the user)")
class ContactInsertGQLModel(InputModelMixin):
    getLoader = ContactGQLModel.getLoader

    user_id: IDType = strawberry.field(description='Id of the user the contact belongs to', directives=[Relation(to='UserGQLModel')])
    contact_type_id: typing.Optional[IDType] = strawberry.field(description='Id of the contact type', default=None, directives=[Relation(to='ContactTypeGQLModel')])
    value: typing.Optional[str] = strawberry.field(description='Contact value', default=None)
    preferred: typing.Optional[bool] = strawberry.field(description='True for the preferred contact', default=False)
    id: typing.Optional[IDType] = strawberry.field(description='Client generated id', default=None)
    createdby_id: strawberry.Private[IDType] = None
    rbacobject_id: strawberry.Private[IDType] = None


@strawberry.input(description='Update a contact; omitted fields stay unchanged, the owner cannot be changed')
class ContactUpdateGQLModel:
    id: IDType = strawberry.field(description='Contact id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp of the last change, used for optimistic locking')
    contact_type_id: typing.Optional[IDType] = strawberry.field(description='Id of the contact type', default=strawberry.UNSET, directives=[Relation(to='ContactTypeGQLModel')])
    value: typing.Optional[str] = strawberry.field(description='Contact value', default=strawberry.UNSET)
    preferred: typing.Optional[bool] = strawberry.field(description='True for the preferred contact', default=strawberry.UNSET)
    changedby_id: strawberry.Private[IDType] = None


@strawberry.input(description='Delete a contact')
class ContactDeleteGQLModel:
    id: IDType = strawberry.field(description='Contact id')
    lastchange: datetime.datetime = strawberry.field(description='Timestamp of the last change, used for optimistic locking')


@strawberry.interface(description='Contact mutations')
class ContactMutation:
    @strawberry.mutation(
        description='Insert a contact of a user',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[InsertError, ContactGQLModel](roles=PERSONAL_DATA_EDIT_ROLES),
            UserRoleProviderExtension[InsertError, ContactGQLModel](),
            RbacInsertProviderExtension[InsertError, ContactGQLModel](rbac_key_name='user_id'),
        ],
    )
    async def contact_insert(self, info: ApplicationInfo, contact: ContactInsertGQLModel, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[ContactGQLModel, InsertError[ContactGQLModel]]:
        contact.rbacobject_id = rbacobject_id
        service = info.ServiceCtx.Services.ContactService
        return await service.ExecuteServiceMethod(
            service.Create(ctx=info.ServiceCtx, entity=contact),
            Error=service.CreateErrorCallback(ErrorClass=InsertError[ContactGQLModel], code='e3785ddd-5239-4f2a-94b1-524f58f0ef1f', location='contact_insert', _input=contact),
            OK=ContactGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Update a contact',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[UpdateError, ContactGQLModel](roles=PERSONAL_DATA_EDIT_ROLES),
            UserRoleProviderExtension[UpdateError, ContactGQLModel](),
            RbacProviderExtension[UpdateError, ContactGQLModel](),
            LoadDataExtension[UpdateError, ContactGQLModel](),
        ],
    )
    async def contact_update(self, info: ApplicationInfo, contact: ContactUpdateGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Union[ContactGQLModel, UpdateError[ContactGQLModel]]:
        service = info.ServiceCtx.Services.ContactService
        return await service.ExecuteServiceMethod(
            service.Update(ctx=info.ServiceCtx, entity=contact),
            Error=service.CreateErrorCallback(ErrorClass=UpdateError[ContactGQLModel], code='6509493a-83ff-4032-85b3-80abb180d89c', location='contact_update', _input=contact, _entity=ContactGQLModel.from_dataclass(db_row)),
            OK=ContactGQLModel.from_dataclass,
        )

    @strawberry.mutation(
        description='Delete a contact',
        permission_classes=[OnlyForAuthentized],
        extensions=[
            UserAccessControlExtension[DeleteError, ContactGQLModel](roles=PERSONAL_DATA_EDIT_ROLES),
            UserRoleProviderExtension[DeleteError, ContactGQLModel](),
            RbacProviderExtension[DeleteError, ContactGQLModel](),
            LoadDataExtension[DeleteError, ContactGQLModel](),
        ],
    )
    async def contact_delete(self, info: ApplicationInfo, contact: ContactDeleteGQLModel, db_row: typing.Any, rbacobject_id: IDType, user_roles: typing.List[dict]) -> typing.Optional[DeleteError[ContactGQLModel]]:
        service = info.ServiceCtx.Services.ContactService
        return await service.ExecuteServiceMethod(
            service.Delete(ctx=info.ServiceCtx, entity=contact),
            Error=service.CreateErrorCallback(ErrorClass=DeleteError[ContactGQLModel], code='6baf2e9b-3372-42c9-85d0-0909cbb00346', location='contact_delete', _input=contact, _entity=ContactGQLModel.from_dataclass(db_row)),
            OK=lambda result: None,
        )
