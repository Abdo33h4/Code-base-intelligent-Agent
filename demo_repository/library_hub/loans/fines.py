from ..config import FINE_PER_DAY, MAX_FINE


def days_late(due, returned_on):
    return (returned_on - due).days


def calculate_fine(due, returned_on):
    return min(days_late(due, returned_on) * FINE_PER_DAY, MAX_FINE)
