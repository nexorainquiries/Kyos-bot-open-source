import time
from collections import defaultdict, deque

class BurstCooldown:
    def __init__(self, limit: int = 3, per: float = 6.0):
        self.limit = limit
        self.per = per
        self.usage = defaultdict(lambda: deque())

    def is_limited(self, user_id: int) -> float:
        now = time.time()
        bucket = self.usage[user_id]

        # Remove timestamps older than the cooldown window
        while bucket and now - bucket[0] > self.per:
            bucket.popleft()

        if len(bucket) >= self.limit:
            retry_after = self.per - (now - bucket[0])
            return retry_after

        bucket.append(now)
        return 0.0
