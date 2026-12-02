from uoishelpers.dataloaders.IDLoader import IDLoader

from src.DBDefinitions import ContactTypeModel
from src.ServiceDefinitions.Domain_Personalities2.TypeTreeService import TypeTreeService
from src.ServiceDefinitions.ServiceContext import ServiceContext


class ContactTypeService(TypeTreeService[IDLoader[ContactTypeModel]]):
    @classmethod
    async def getLoader(cls, ctx: ServiceContext) -> IDLoader[ContactTypeModel]:
        return ctx.loaders.ContactTypeModel
