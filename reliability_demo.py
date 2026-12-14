
import asyncio
import random
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

# Simulate a slow service to test timeout handling
async def unreliable_service():
    await asyncio.sleep(5)
    return "Request successful!"


# Retry with exponential backoff and jitter
async def call_with_retry(max_retries=4):
    for attempt in range(max_retries):
        try:
            result = await asyncio.wait_for(
                unreliable_service(),
                timeout=3
            )

            logging.info(result)
            return

        except asyncio.TimeoutError:
            logging.warning(
                f"Attempt {attempt + 1} failed: Request timed out"
            )

        except Exception as error:
            logging.warning(
                f"Attempt {attempt + 1} failed: {error}"
            )

        if attempt == max_retries - 1:
            logging.error("All retries exhausted.")
            return

        delay = 2 ** attempt + random.uniform(0, 1)

        logging.info(
            f"Retrying in {delay:.2f} seconds..."
        )

        await asyncio.sleep(delay)


if __name__ == "__main__":
    asyncio.run(call_with_retry())
