from __future__ import annotations

import argparse
import asyncio

from app.db.session import SessionLocal, init_db
from app.repositories.search_job_repository import SearchJobRepository
from app.schemas.search_job import SearchJobCreate
from app.scraper.jobs.search_job_runner import SearchJobRunner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run interactive Yandex Maps scraping job")
    parser.add_argument("--keyword", default="стоматология")
    parser.add_argument("--category", default="стоматологии")
    parser.add_argument("--region", default="Свердловская область")
    parser.add_argument("--city", default="Екатеринбург")
    parser.add_argument("--max-results", type=int, default=20)
    parser.add_argument("--max-scrolls", type=int, default=20)
    return parser


async def main() -> None:
    args = build_parser().parse_args()
    init_db()

    db = SessionLocal()
    try:
        repo = SearchJobRepository(db)
        payload = SearchJobCreate(
            keywords=[args.keyword],
            categories=[args.category],
            region=args.region,
            city=args.city,
            max_results=args.max_results,
            max_scrolls=args.max_scrolls,
            open_each_card=False,
            save_raw_html=False,
            headless=False,
            interactive=True,
            delay_min_ms=700,
            delay_max_ms=1500,
        )
        job = repo.create(payload)
        print(f"CREATED_JOB_ID={job.id}", flush=True)
    finally:
        db.close()

    runner = SearchJobRunner()
    await runner.run(job.id)


if __name__ == "__main__":
    asyncio.run(main())
