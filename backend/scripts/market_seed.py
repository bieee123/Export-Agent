from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.markets.repo.models import (
    Country,
    CountryLogisticsProfile,
    CountryTradeBarrier,
    HsCode,
    ScoringVersion,
    TradeStat,
)

COUNTRIES = [
    ("DE", "DEU", "Germany", "Europe", "de", 0.0, 30),
    ("US", "USA", "United States", "Americas", "en", 0.0, 35),
    ("GB", "GBR", "United Kingdom", "Europe", "en", 0.0, 30),
    ("JP", "JPN", "Japan", "Asia", "ja", 0.0, 14),
    ("KR", "KOR", "South Korea", "Asia", "ko", 8.0, 12),
    ("AE", "ARE", "United Arab Emirates", "Middle East", "en", 5.0, 18),
    ("SA", "SAU", "Saudi Arabia", "Middle East", "ar", 5.0, 25),
    ("AU", "AUS", "Australia", "Oceania", "en", 0.0, 12),
    ("NL", "NLD", "Netherlands", "Europe", "nl", 0.0, 30),
    ("IT", "ITA", "Italy", "Europe", "it", 0.0, 32),
]
EXPORTER_COUNTRIES = [
    ("ID", "IDN", "Indonesia", "Asia", "id"),
    ("VN", "VNM", "Vietnam", "Asia", "vi"),
    ("MY", "MYS", "Malaysia", "Asia", "ms"),
]
VALUES = {  # sample import value USD, years 2022-2024
    "DE": (180_000_000, 195_000_000, 210_000_000),
    "US": (260_000_000, 275_000_000, 300_000_000),
    "GB": (95_000_000, 98_000_000, 102_000_000),
    "JP": (120_000_000, 118_000_000, 125_000_000),
    "KR": (80_000_000, 84_000_000, 88_000_000),
    "AE": (55_000_000, 60_000_000, 66_000_000),
    "SA": (40_000_000, 43_000_000, 47_000_000),
    "AU": (35_000_000, 37_000_000, 41_000_000),
    "NL": (70_000_000, 72_000_000, 76_000_000),
    "IT": (48_000_000, 50_000_000, 54_000_000),
}
SHARES = {"ID": 0.42, "VN": 0.24, "MY": 0.19}


def _country(session: Session, row) -> Country:
    iso2, iso3, name, region, language, tariff, transit = row
    country = session.get(Country, iso2)
    if country is None:
        country = Country(
            iso2=iso2,
            iso3=iso3,
            name=name,
            region=region,
            default_language=language,
            is_active_for_outreach=False,
        )
        session.add(country)
        session.flush()
    return country, tariff, transit


def _seed_trade(
    session: Session, hs: HsCode, country: Country, values: tuple[int, int, int]
) -> None:
    if session.scalar(
        select(func.count())
        .select_from(TradeStat)
        .where(TradeStat.importer_country == country.iso2)
    ):
        return
    for index, year in enumerate((2022, 2023, 2024)):
        total = values[index]
        session.add(
            TradeStat(
                hs_code_id=hs.id,
                importer_country=country.iso2,
                exporter_country=None,
                year=year,
                value_usd=Decimal(total),
                quantity=Decimal(total / 2.5),
                quantity_unit="kg",
                source="manual_upload",
                source_ref="seed-sample",
            )
        )
        for exporter, share in SHARES.items():
            session.add(
                TradeStat(
                    hs_code_id=hs.id,
                    importer_country=country.iso2,
                    exporter_country=exporter,
                    year=year,
                    value_usd=Decimal(total * share),
                    quantity=Decimal((total * share) / 2.5),
                    quantity_unit="kg",
                    source="manual_upload",
                    source_ref="seed-sample",
                )
            )


def seed_market(session: Session) -> None:
    hs = session.scalar(select(HsCode).where(HsCode.code == "4402.90"))
    if hs is None:
        hs = HsCode(
            code="4402.90",
            description="Wood charcoal, incl. shell or nut charcoal, whether or not agglomerated",
            level=6,
            hs_revision="HS2022",
        )
        session.add(hs)
        session.flush()
    version = session.scalar(select(ScoringVersion).where(ScoringVersion.version == "v0.1"))
    if version is None:
        session.add(
            ScoringVersion(
                version="v0.1",
                weights={
                    "volume": 0.30,
                    "growth": 0.20,
                    "unit_value": 0.15,
                    "access": 0.15,
                    "competition": 0.10,
                    "logistics": 0.10,
                    "buyer_density": 0.0,
                },
                normalization={"method": "minmax", "logistics": "inverted"},
                description="Seed hypothesis weights",
                is_active=True,
            )
        )
    for row in EXPORTER_COUNTRIES:
        iso2, iso3, name, region, language = row
        if session.get(Country, iso2) is None:
            session.add(
                Country(
                    iso2=iso2,
                    iso3=iso3,
                    name=name,
                    region=region,
                    default_language=language,
                    is_active_for_outreach=False,
                )
            )
    session.flush()
    for row in COUNTRIES:
        country, tariff, transit = _country(session, row)
        _seed_trade(session, hs, country, VALUES[country.iso2])
        if not session.scalar(
            select(func.count())
            .select_from(CountryTradeBarrier)
            .where(CountryTradeBarrier.country_code == country.iso2)
        ):
            session.add(
                CountryTradeBarrier(
                    country_code=country.iso2,
                    hs_code_id=hs.id,
                    barrier_type="tariff",
                    tariff_rate_pct=Decimal(str(tariff)),
                    source_url="https://example.com/seed-tariff",
                )
            )
        if not session.scalar(
            select(func.count())
            .select_from(CountryLogisticsProfile)
            .where(CountryLogisticsProfile.destination_country == country.iso2)
        ):
            session.add(
                CountryLogisticsProfile(
                    origin_country="ID",
                    destination_country=country.iso2,
                    typical_transit_days=transit,
                    source_note="seed-sample",
                )
            )
