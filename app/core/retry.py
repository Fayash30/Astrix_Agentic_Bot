import logging
import random
import time

from google.genai.errors import APIError

logger = logging.getLogger(__name__)

TRANSIENT_STATUS_CODES = {500, 502, 503, 504}


def invoke_with_retry(
    runnable,
    payload,
    *,
    max_attempts: int = 3,
    base_delay: float = 2.0,
):
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    for attempt in range(1, max_attempts + 1):
        try:
            return runnable.invoke(payload)

        except APIError as exc:
            retryable = exc.code in TRANSIENT_STATUS_CODES

            if not retryable or attempt == max_attempts:
                raise

            delay = (
                base_delay * (2 ** (attempt - 1))
                + random.uniform(0, 1)
            )

            logger.warning(
                "Provider error %s. Attempt %s/%s. "
                "Retrying in %.2f seconds.",
                exc.code,
                attempt,
                max_attempts,
                delay,
            )

            time.sleep(delay)