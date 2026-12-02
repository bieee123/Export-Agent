from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.config.settings import get_settings
from app.core.audit.models import AuditLog  # noqa: F401
from app.core.db.base import Base
from app.modules.ai_ops.repo.models import BudgetLimit, LlmRun  # noqa: F401
from app.modules.demo.repo.models import DemoRequest  # noqa: F401
from app.modules.identity.repo.models import (  # noqa: F401
    Organization,
    SellerVerification,
    User,
)
from app.modules.markets.repo.models import (  # noqa: F401
    Country,
    CountryLogisticsProfile,
    CountryTradeBarrier,
    HsCode,
    MarketScore,
    MarketScoreRun,
    ScoringVersion,
    TradeStat,
)
from app.modules.messaging.repo.eval_models import (  # noqa: F401
    EvalResult,
    EvalRun,
    EvalTestCase,
    PromptVersion,
)
from app.modules.products.repo.models import (  # noqa: F401
    FactFieldDefinition,
    FactSheetSnapshot,
    Product,
    ProductFactField,
    ProductSource,
)

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.admin_database_url)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=settings.admin_database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
