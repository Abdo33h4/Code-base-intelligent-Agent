from datetime import timedelta

from ..app import build_library


def test_borrow_and_return_on_time():
    lib = build_library()
    lib["catalog"].add_book("1", "A")
    member = lib["members"].register("Sara")
    loan = lib["loans"].borrow(member.id, "1")
    assert lib["loans"].return_book(loan.id, loan.due) == 0


def test_late_fine_is_capped():
    lib = build_library()
    lib["catalog"].add_book("1", "A")
    member = lib["members"].register("Sara")
    loan = lib["loans"].borrow(member.id, "1")
    assert lib["loans"].return_book(loan.id, loan.due + timedelta(days=100)) == 200
