from fastapi import APIRouter
from app.api.v1 import auth, address, upload, admin, batch_query

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(address.router)
router.include_router(upload.router)
router.include_router(admin.router)
router.include_router(batch_query.router)
