from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity import public as identity


async def list_sellers(session: AsyncSession) -> list[dict]:
    organizations = await identity.list_orgs(session)
    rows: list[dict] = []
    for organization in organizations:
        verifications = await identity.list_verifications(session, organization.id)
        rows.append(
            {
                "id": organization.id,
                "name": organization.name,
                "country_code": organization.country_code,
                "status": organization.status,
                "stage": organization.stage,
                "user_count": await identity.count_users(session, organization.id),
                "verifications": [
                    {
                        "id": check.id,
                        "check_type": check.check_type,
                        "status": check.status,
                        "notes": check.notes,
                        "checked_at": check.checked_at,
                    }
                    for check in verifications
                ],
            }
        )
    return rows
