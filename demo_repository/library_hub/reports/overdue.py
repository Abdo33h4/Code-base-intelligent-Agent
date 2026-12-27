from datetime import date

from ..loans.fines import calculate_fine


def overdue_loans(loans, today=None):
    today = today or date.today()
    return [l for l in loans.all() if not l.returned and l.due < today]


def overdue_report(loans, members, today=None):
    today = today or date.today()
    return [(members.require(l.member_id).name, l.isbn, calculate_fine(l.due, today))
            for l in overdue_loans(loans, today)]
