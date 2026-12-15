from fastapi import APIRouter, Depends

from app.api.deps import current_user
from app.api.v1 import auth, employees

router = APIRouter(prefix="/api/v1")
# Public: register and login (/auth/me checks the token itself).
router.include_router(auth.router)
# Deny by default: everything else needs a signed-in user.
router.include_router(employees.router, dependencies=[Depends(current_user)])
