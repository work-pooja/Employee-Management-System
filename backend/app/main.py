from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401 - registers tables on Base.metadata
from app.api.v1 import router as v1_router
from app.core.config import Settings
from app.core.config import settings as default_settings
from app.core.database import Base, make_engine, make_session_factory
from app.core.errors import register_error_handlers
from app.seed import ensure_admin, seed_if_empty


def create_app(settings: Settings = default_settings) -> FastAPI:
    engine = make_engine(settings.database_url)
    session_factory = make_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        Base.metadata.create_all(engine)
        with session_factory() as session:
            if settings.seed_data:
                seed_if_empty(session)
            ensure_admin(session, settings)
        yield
        engine.dispose()

    app = FastAPI(title="Employee Management API", version="1.0.0", lifespan=lifespan)
    app.state.session_factory = session_factory
    app.state.settings = settings
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    app.include_router(v1_router)
    return app


app = create_app()
