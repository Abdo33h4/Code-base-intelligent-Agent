class ReservationQueue:
    def __init__(self):
        self.queues = {}

    def reserve(self, isbn, member_id):
        queue = self.queues.setdefault(isbn, [])
        if member_id not in queue:
            queue.append(member_id)

    def next_member(self, isbn):
        queue = self.queues.get(isbn)
        return queue[0] if queue else None
