from .catalog.service import BookRepository, CatalogService
from .loans.reservations import ReservationQueue
from .loans.service import LoanRepository, LoanService
from .members.service import MemberRepository, MemberService
from .notifications.notifier import Notifier
from .notifications.senders import Sender


def build_library():
    members = MemberRepository()
    catalog = CatalogService(BookRepository())
    loans = LoanRepository()
    sender = Sender()
    member_service = MemberService(members)
    loan_service = LoanService(loans, catalog, member_service, ReservationQueue(),
                               Notifier(members, sender))
    return {"catalog": catalog, "members": member_service, "loans": loan_service, "sender": sender}


def main():
    library = build_library()
    library["catalog"].add_book("978-1", "Clean Code", copies=2)
    ali = library["members"].register("Ali")
    loan = library["loans"].borrow(ali.id, "978-1")
    print("fine:", library["loans"].return_book(loan.id, loan.due))


if __name__ == "__main__":
    main()
