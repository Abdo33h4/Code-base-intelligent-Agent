from datetime import date, timedelta

from ..config import LOAN_DAYS
from ..errors import LoanError
from ..storage.base import Repository
from .fines import calculate_fine
from .models import Loan


class LoanRepository(Repository):
    def active_for(self, member_id):
        return [l for l in self.all() if l.member_id == member_id and not l.returned]


class LoanService:
    def __init__(self, loans, catalog, members, reservations, notifier):
        self.loans = loans
        self.catalog = catalog
        self.members = members
        self.reservations = reservations
        self.notifier = notifier

    def borrow(self, member_id, isbn, today=None):
        today = today or date.today()
        if len(self.loans.active_for(member_id)) >= self.members.loan_limit(member_id):
            raise LoanError("loan limit reached")
        if not self.catalog.take_copy(isbn):
            self.reservations.reserve(isbn, member_id)
            raise LoanError("no copy available, reservation added")
        loan = Loan(len(self.loans.all()) + 1, member_id, isbn, today + timedelta(days=LOAN_DAYS))
        return self.loans.save(loan)

    def return_book(self, loan_id, today=None):
        loan = self.loans.require(loan_id)
        loan.returned = True
        self.catalog.put_back(loan.isbn)
        fine = calculate_fine(loan.due, today or date.today())
        self.members.add_fine(loan.member_id, fine)
        waiting = self.reservations.next_member(loan.isbn)
        if waiting is not None:
            self.notifier.notify(waiting, f"{loan.isbn} is available")
        return fine
