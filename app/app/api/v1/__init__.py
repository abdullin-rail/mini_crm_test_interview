from fastapi import APIRouter

from . import (
    activities,
    analytics,
    auth,
    contacts,
    deals,
    organizations,
    tasks,
)


router = APIRouter()
router.include_router(auth.router)
router.include_router(organizations.router)
router.include_router(contacts.router)
router.include_router(deals.router)
router.include_router(tasks.router)
router.include_router(activities.router)
router.include_router(analytics.router)


