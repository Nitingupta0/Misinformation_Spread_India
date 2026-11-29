"""
Single entry point to launch the India Fake News Detection Platform.

Usage:
  python run.py                  # API only (demo mode)
  python run.py --with-pipeline  # API + background pipeline polling
  python run.py --seed-demo      # Pre-seed demo stories then start API

The API starts in degraded mode if Postgres/Redis are unavailable —
in-memory store + no cache, but fully functional for live demos.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

DEMO_STORIES = [
    {
        "title": "BREAKING!!! PM Modi announces FREE LAPTOPS for ALL students!!!",
        "content": "URGENT: A viral WhatsApp forward claims PM Modi announced a scheme to distribute free laptops to all college students!! SHARE THIS NOW before government deletes it!!!",
        "language": "en",
        "source_key": "unverified_twitter",
        "source_name": "WhatsApp Forward",
        "source_credibility": 0.15,
        "source_tier": 3,
        "label": "fake",
    },
    {
        "title": "Supreme Court upholds electoral bonds judgment",
        "content": "The Supreme Court of India has upheld its earlier judgment striking down the electoral bonds scheme as unconstitutional. The Hindu and NDTV confirmed the ruling.",
        "language": "en",
        "source_key": "the_hindu",
        "source_name": "The Hindu",
        "source_credibility": 0.92,
        "source_tier": 1,
        "label": "real",
    },
    {
        "title": "चुनाव में EVM हैक होने का वीडियो वायरल — AltNews ने किया फैक्ट चेक",
        "content": "सोशल मीडिया पर एक वीडियो वायरल हो रहा है जिसमें दावा किया जा रहा है कि EVM मशीनों को हैक किया जा सकता है। AltNews ने जांच कर इस दावे को पूरी तरह गलत और फर्जी बताया है।",
        "language": "hi",
        "source_key": "altnews_en",
        "source_name": "AltNews",
        "source_credibility": 0.97,
        "source_tier": 0,
        "label": "fake",
    },
    {
        "title": "வெள்ளத்தில் சிக்கிய மக்கள் மீட்பு - சென்னை",
        "content": "சென்னையில் கனமழை காரணமாக வெள்ளம் ஏற்பட்டுள்ளது. பல பகுதிகளில் மக்கள் சிக்கியுள்ளனர். இந்த செய்தி உறுதிப்படுத்தப்படவில்லை.",
        "language": "ta",
        "source_key": "thinanthi",
        "source_name": "Thinanthi",
        "source_credibility": 0.60,
        "source_tier": 2,
        "label": None,
    },
    {
        "title": "Vaccine contains 5G microchip — BOOM Live debunks viral hoax",
        "content": "A widely shared message on WhatsApp falsely claims COVID-19 vaccines contain 5G microchips that track citizens. BOOM Live has investigated and debunked this as completely fabricated misinformation.",
        "language": "en",
        "source_key": "boom_en",
        "source_name": "BOOM Live",
        "source_credibility": 0.96,
        "source_tier": 0,
        "label": "fake",
    },
    {
        "title": "বাংলাদেশ সীমান্তে উত্তেজনা বৃদ্ধি — সত্যতা যাচাই হয়নি",
        "content": "বাংলাদেশ সীমান্তে উত্তেজনা বাড়ছে বলে সোশ্যাল মিডিয়ায় দাবি করা হচ্ছে। তবে কোনো বিশ্বাসযোগ্য সংবাদ সংস্থা এই খবর নিশ্চিত করেনি।",
        "language": "bn",
        "source_key": "unknown_fb_page",
        "source_name": "Unknown FB Page",
        "source_credibility": 0.20,
        "source_tier": 3,
        "label": None,
    },
    {
        "title": "RBI announces demonetisation of 2000 rupee notes — FALSE",
        "content": "Vishvas News investigation: A viral claim says RBI announced immediate demonetisation of 2000 rupee notes. This is false — RBI only announced withdrawal from circulation, not demonetisation. Notes remain legal tender.",
        "language": "en",
        "source_key": "vishvas_en",
        "source_name": "Vishvas News",
        "source_credibility": 0.93,
        "source_tier": 0,
        "label": "fake",
    },
    {
        "title": "ISRO successfully launches Chandrayaan-4 mission",
        "content": "The Indian Space Research Organisation successfully launched the Chandrayaan-4 lunar mission from Sriharikota. NDTV and ANI confirmed the launch was nominal.",
        "language": "en",
        "source_key": "ndtv",
        "source_name": "NDTV",
        "source_credibility": 0.82,
        "source_tier": 1,
        "label": "real",
    },
]


async def seed_demo_stories():
    """Pre-seed in-memory store with representative demo stories."""
    from pipeline import process_item
    from sources.fetcher import NewsItem
    import hashlib

    logger.info("Seeding %d demo stories...", len(DEMO_STORIES))
    for i, story in enumerate(DEMO_STORIES):
        item_id = hashlib.sha256(f"demo:{story['title']}".encode()).hexdigest()[:16]
        item = NewsItem(
            id=item_id,
            title=story["title"],
            content=story["content"],
            url=f"https://demo.example.com/{item_id}",
            source_key=story["source_key"],
            source_name=story["source_name"],
            source_credibility=story["source_credibility"],
            source_tier=story["source_tier"],
            published_at=datetime.now(timezone.utc),
            language=story["language"],
            label=story.get("label"),
        )
        try:
            result = await process_item(item)
            logger.info(
                "  [%d/%d] %s → %s (%.2f)",
                i + 1, len(DEMO_STORIES), story["title"][:50], result.label, result.final_score,
            )
        except Exception as exc:
            logger.warning("  [%d/%d] Failed: %s", i + 1, len(DEMO_STORIES), exc)

    logger.info("Demo seeding complete.")


def main():
    parser = argparse.ArgumentParser(description="India Fake News Detection Platform")
    parser.add_argument("--host", default="0.0.0.0", help="API host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="API port (default: 8000)")
    parser.add_argument("--with-pipeline", action="store_true", help="Run background pipeline polling")
    parser.add_argument("--seed-demo", action="store_true", help="Pre-seed demo stories at startup")
    args = parser.parse_args()

    if not os.getenv("API_MASTER_KEY"):
        os.environ["API_MASTER_KEY"] = "demo-key-2026"
        logger.warning("API_MASTER_KEY not set — using default 'demo-key-2026'")

    import uvicorn
    from api.main import app

    original_lifespan = app.router.lifespan_context

    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def extended_lifespan(app_instance):
        async with original_lifespan(app_instance):
            if args.seed_demo:
                await seed_demo_stories()

            pipeline_task = None
            if args.with_pipeline:
                from pipeline import run_pipeline
                pipeline_task = asyncio.create_task(run_pipeline())
                logger.info("Background pipeline started")

            try:
                yield
            finally:
                if pipeline_task is not None:
                    pipeline_task.cancel()

    app.router.lifespan_context = extended_lifespan

    print("\n  NetSentry - India Fake News Detection Platform")
    print(f"  Web app:    http://localhost:{args.port}/")
    print(f"  Monitoring: http://localhost:{args.port}/monitoring")
    print(f"  API docs:   http://localhost:{args.port}/docs")
    print()

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
