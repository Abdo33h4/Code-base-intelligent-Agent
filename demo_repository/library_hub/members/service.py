from ..config import LOAN_LIMITS
from ..storage.base import Repository
from .models import Member


class MemberRepository(Repository):
    pass


class MemberService:
    def __init__(self, members):
        self.members = members

    def register(self, name, role="student", channel="email"):
        member = Member(len(self.members.all()) + 1, name, role, channel)
        return self.members.save(member)

    def loan_limit(self, member_id):
        return LOAN_LIMITS[self.members.require(member_id).role]

    def add_fine(self, member_id, amount):
        member = self.members.require(member_id)
        member.unpaid_fines += amount
        return member.unpaid_fines

    def pay_fines(self, member_id):
        self.members.require(member_id).unpaid_fines = 0
