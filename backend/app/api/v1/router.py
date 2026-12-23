from fastapi import APIRouter

from app.api.v1 import (
    accounting,
    admin,
    auth,
    crm,
    dashboard,
    hr,
    inventory,
    projects,
    purchasing,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(admin.router)
api_router.include_router(crm.router)
api_router.include_router(inventory.router)
api_router.include_router(purchasing.router)
api_router.include_router(accounting.router)
api_router.include_router(hr.router)
api_router.include_router(projects.router)
