import asyncio
import logging
from app.services.orthanc_sync import sync_loop
# Assuming thumbnail_generator also has a loop or is triggered

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    logger.info("Starting PACS Background Workers...")
    
    # Run multiple workers concurrently
    await asyncio.gather(
        sync_loop(),
        # Add other workers here if they are async loops
    )

if __name__ == "__main__":
    asyncio.run(main())
