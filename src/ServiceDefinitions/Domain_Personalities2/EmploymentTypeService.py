from uoishelpers.dataloaders.IDLoader import IDLoader

from src.DBDefinitions import EmploymentTypeModel
from src.ServiceDefinitions.Domain_Personalities2.TypeTreeService import TypeTreeService
from src.ServiceDefinitions.ServiceContext import ServiceContext


class EmploymentTypeService(TypeTreeService[IDLoader[EmploymentTypeModel]]):
    @classmethod
    async def getLoader(cls, ctx: ServiceContext) -> IDLoader[EmploymentTypeModel]:
        return ctx.loaders.EmploymentTypeModel
