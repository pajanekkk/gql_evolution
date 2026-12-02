import typing

from uoishelpers.dataloaders.IDLoader import IDLoader

from src.ServiceDefinitions.BaseService import BaseService, ServiceExceptionWithCode
from src.ServiceDefinitions.ServiceContext import ServiceContext

T = typing.TypeVar('T', bound=IDLoader)


class TypeTreeService(BaseService[T]):
    """Společná služba pro stromové číselníky (typy typů).

    Při vložení dopočítá materializovanou cestu `path` z rodiče, aby šlo
    jedním dotazem `path LIKE '<cesta>/%'` načíst celý podstrom.
    Přesun uzlu pod jiného rodiče se nepodporuje (update `parent_id` nemění).
    """

    @classmethod
    async def Create(cls, ctx: ServiceContext, entity, extraAttributes=None) -> typing.Any:
        entity = cls.EnsureId(ctx, entity)
        path = str(entity.id)
        parent_id = getattr(entity, 'parent_id', None)
        if parent_id is not None:
            loader = await cls.getLoader(ctx)
            parent = await loader.load(parent_id)
            if parent is None:
                raise ServiceExceptionWithCode('Parent type not found', code='bb7b17e2-df54-49f9-a089-5ad40e86ac15', location='TypeTreeService.Create')
            path = f"{parent.path or parent.id}/{entity.id}"
        return await super().Create(ctx=ctx, entity=entity, extraAttributes={**(extraAttributes or {}), 'path': path})
